"""
core/analytics.py — Thread-safe session state and KPI aggregation.

Design rules:
- Dwell time is NEVER negative (clamped to 0).
- All state mutations protected by threading.Lock.
- No I/O inside this module (pure in-memory).
"""
import time
import threading
import logging
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

log = logging.getLogger("analytics")


@dataclass
class ZoneEntry:
    zone: str
    entered_at: float       # monotonic time
    exited_at: Optional[float] = None

    @property
    def dwell_seconds(self) -> float:
        if self.exited_at is None:
            return max(0.0, time.monotonic() - self.entered_at)
        return max(0.0, self.exited_at - self.entered_at)

    @property
    def is_closed(self) -> bool:
        return self.exited_at is not None


@dataclass
class SessionState:
    token: str
    first_seen: float = field(default_factory=time.monotonic)
    last_seen: float = field(default_factory=time.monotonic)
    current_zone: Optional[str] = None
    zone_events: List[ZoneEntry] = field(default_factory=list)

    def enter_zone(self, zone: str) -> Optional[ZoneEntry]:
        """
        Record entering `zone`.
        Closes any currently open zone event first.
        Returns the closed ZoneEntry (if any) so it can be persisted.
        """
        closed = self.exit_current_zone()
        self.current_zone = zone
        self.zone_events.append(ZoneEntry(zone=zone, entered_at=time.monotonic()))
        self.last_seen = time.monotonic()
        return closed

    def exit_current_zone(self) -> Optional[ZoneEntry]:
        """
        Close the currently open zone event.
        Returns the closed ZoneEntry or None.
        """
        if not self.zone_events:
            return None
        last = self.zone_events[-1]
        if not last.is_closed:
            last.exited_at = time.monotonic()
            self.current_zone = None
            return last
        return None

    def leave_frame(self) -> Optional[ZoneEntry]:
        """Called when person is no longer visible — close open zone."""
        self.last_seen = time.monotonic()
        return self.exit_current_zone()

    @property
    def total_dwell_seconds(self) -> float:
        return sum(e.dwell_seconds for e in self.zone_events)

    @property
    def zones_visited(self) -> List[str]:
        return [e.zone for e in self.zone_events]

    @property
    def duration_seconds(self) -> float:
        return max(0.0, self.last_seen - self.first_seen)


class AnalyticsEngine:
    """
    Maintains session state for all active tokens.
    Exposes a KPI snapshot at any moment.
    Thread-safe.
    """

    def __init__(self):
        self._lock = threading.Lock()
        self._sessions: Dict[str, SessionState] = {}
        self._peak_occupancy: int = 0
        self._total_completed: int = 0

        # Closed sessions awaiting DB flush
        self._closed_queue: List[SessionState] = []

    # ------------------------------------------------------------------
    # Update API (called per-frame from pipeline thread)
    # ------------------------------------------------------------------

    def on_zone_enter(self, token: str, zone: str) -> Optional[ZoneEntry]:
        """Person `token` entered `zone`. Returns closed ZoneEntry if applicable."""
        with self._lock:
            sess = self._get_or_create(token)
            closed = sess.enter_zone(zone)
            self._update_peak()
            return closed

    def on_zone_exit(self, token: str) -> Optional[ZoneEntry]:
        """Person `token` left their current zone (moved to no-zone area)."""
        with self._lock:
            sess = self._sessions.get(token)
            if sess:
                return sess.exit_current_zone()
            return None

    def on_frame_seen(self, token: str) -> None:
        """Refresh last_seen timestamp for token each time they appear."""
        with self._lock:
            sess = self._sessions.get(token)
            if sess:
                sess.last_seen = time.monotonic()

    def on_person_lost(self, token: str) -> Optional[ZoneEntry]:
        """Token disappeared from frame. Close open zone and queue for close."""
        with self._lock:
            sess = self._sessions.get(token)
            if sess is None:
                return None
            closed = sess.leave_frame()
            return closed

    def close_session(self, token: str) -> Optional[SessionState]:
        """
        Fully close a session and move it to the closed queue.
        Called when token TTL expires (pipeline flush on camera stop).
        """
        with self._lock:
            sess = self._sessions.pop(token, None)
            if sess is None:
                return None
            sess.exit_current_zone()
            self._closed_queue.append(sess)
            self._total_completed += 1
            return sess

    def drain_closed_queue(self) -> List[SessionState]:
        """
        Pop and return all closed sessions.
        Called by DB writer to persist them.
        """
        with self._lock:
            batch = list(self._closed_queue)
            self._closed_queue.clear()
            return batch

    # ------------------------------------------------------------------
    # KPI snapshot
    # ------------------------------------------------------------------

    def kpi_snapshot(self) -> Dict:
        with self._lock:
            active_sessions = list(self._sessions.values())
            n_active = len(active_sessions)

            zone_dwell: Dict[str, List[float]] = {}
            for sess in active_sessions:
                for ev in sess.zone_events:
                    zone_dwell.setdefault(ev.zone, []).append(ev.dwell_seconds)

            avg_dwell_all = (
                sum(s.total_dwell_seconds for s in active_sessions) / n_active
                if n_active else 0.0
            )

            # Live headcount per zone — who is in which zone RIGHT NOW
            zone_occupancy: Dict[str, int] = {}
            for sess in active_sessions:
                if sess.current_zone:
                    zone_occupancy[sess.current_zone] = zone_occupancy.get(sess.current_zone, 0) + 1

            return {
                "active_visitors": n_active,
                "total_visitors": self._total_completed + n_active,
                "peak_occupancy": self._peak_occupancy,
                "avg_dwell_seconds": round(avg_dwell_all, 2),
                "per_zone": {
                    zone: round(sum(dwells) / len(dwells), 2)
                    for zone, dwells in zone_dwell.items()
                    if dwells
                },
                "zone_occupancy": zone_occupancy,
            }

    # ------------------------------------------------------------------

    def _get_or_create(self, token: str) -> SessionState:
        if token not in self._sessions:
            self._sessions[token] = SessionState(token=token)
        return self._sessions[token]

    def _update_peak(self) -> None:
        current = len(self._sessions)
        if current > self._peak_occupancy:
            self._peak_occupancy = current
