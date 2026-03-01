"""
core/db.py — Async-safe, batched Supabase writes with retry/backoff.

Design rules:
- Never blocks the FastAPI event loop.
- Batches zone_event inserts (flush every N records or every T seconds).
- Uses exponential backoff on failures.
- Graceful flush on shutdown.
"""
import asyncio
import logging
import time
from typing import List, Optional, Dict, Any
from dotenv import load_dotenv
import os

load_dotenv(os.path.join(os.path.dirname(__file__), "../../.env"))
load_dotenv()

log = logging.getLogger("db")

# ------------------------------------------------------------------
# Retry helper
# ------------------------------------------------------------------

async def _retry_async(coro_fn, max_retries: int = 3, base_delay: float = 0.5):
    """Call async coro_fn with exponential backoff on exception."""
    for attempt in range(max_retries):
        try:
            return await coro_fn()
        except Exception as exc:
            if attempt == max_retries - 1:
                log.error("DB write failed after %d retries: %s", max_retries, exc)
                raise
            delay = base_delay * (2 ** attempt)
            log.warning("DB write attempt %d failed (%s). Retrying in %.1fs …", attempt + 1, exc, delay)
            await asyncio.sleep(delay)


# ------------------------------------------------------------------
# Supabase client factory
# ------------------------------------------------------------------

def _make_client():
    url = os.getenv("SUPABASE_URL", "")
    key = os.getenv("SUPABASE_KEY", "")
    if not url or not key:
        log.warning("SUPABASE_URL / SUPABASE_KEY not set — DB writes will be mocked.")
        return None
    try:
        from supabase import create_client
        return create_client(url, key)
    except Exception as exc:
        log.error("Supabase client creation failed: %s", exc)
        return None


# ------------------------------------------------------------------
# SupabaseWriter — async batched writes
# ------------------------------------------------------------------

class SupabaseWriter:
    """
    Async Supabase writer with batching and retry.
    Call `start()` to begin background flush loop.
    Call `stop()` to flush remaining records and exit.
    """

    def __init__(
        self,
        tenant_id: str,
        batch_size: int = 5,
        flush_interval: float = 5.0,
    ):
        self.tenant_id = tenant_id
        self.batch_size = batch_size
        self.flush_interval = flush_interval

        self._client = _make_client()
        self._zone_event_buffer: List[Dict] = []
        self._session_buffer: List[Dict] = []
        self._lock = asyncio.Lock()
        self._task: Optional[asyncio.Task] = None
        self._stopping = False

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    def start(self, loop: asyncio.AbstractEventLoop) -> None:
        self._task = loop.create_task(self._flush_loop())

    async def stop(self) -> None:
        self._stopping = True
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        await self._flush()  # final flush
        log.info("DB writer stopped and flushed.")

    # ------------------------------------------------------------------
    # Write API (called from pipeline thread via asyncio.run_coroutine_threadsafe)
    # ------------------------------------------------------------------

    async def upsert_session(self, session_id: str, camera_id: str, global_track_id: str) -> None:
        record = {
            "id": session_id,
            "tenant_id": self.tenant_id,
            "camera_id": camera_id,
            "global_track_id": global_track_id,
        }
        async with self._lock:
            self._session_buffer.append(record)
        log.debug("Session queued: %s", session_id[:8])

    async def log_zone_event(
        self,
        session_id: str,
        zone_id: str,
        entered_at: str,
        exited_at: Optional[str],
        dwell_seconds: float,
    ) -> None:
        if dwell_seconds < 0:
            log.warning("Negative dwell for session %s — clamping to 0.", session_id[:8])
            dwell_seconds = 0.0

        record = {
            "tenant_id": self.tenant_id,
            "session_id": session_id,
            "zone_id": zone_id,
            "entered_at": entered_at,
        }
        if exited_at:
            record["exited_at"] = exited_at

        async with self._lock:
            self._zone_event_buffer.append(record)

        if len(self._zone_event_buffer) >= self.batch_size:
            await self._flush()

    async def update_session_cluster(
        self,
        session_id: str,
        cluster_label: int,
        centroid_distance: float,
        confidence_score: float,
    ) -> None:
        if not self._client:
            log.debug("[Mock] Cluster update: %s → %d", session_id[:8], cluster_label)
            return
        await _retry_async(lambda: asyncio.to_thread(
            self._client.table("sessions").update({
                "cluster_label": cluster_label,
                "centroid_distance": round(centroid_distance, 4),
                "confidence_score": round(confidence_score, 4),
            }).eq("id", session_id).execute
        ))

    # ------------------------------------------------------------------
    # Internal flush
    # ------------------------------------------------------------------

    async def _flush_loop(self) -> None:
        while not self._stopping:
            await asyncio.sleep(self.flush_interval)
            await self._flush()

    async def _flush(self) -> None:
        async with self._lock:
            sessions = list(self._session_buffer)
            events = list(self._zone_event_buffer)
            self._session_buffer.clear()
            self._zone_event_buffer.clear()

        if not self._client:
            if sessions:
                log.debug("[Mock] Would flush %d sessions.", len(sessions))
            if events:
                log.debug("[Mock] Would flush %d zone events.", len(events))
            return

        if sessions:
            await _retry_async(lambda: asyncio.to_thread(
                lambda: self._client.table("sessions").upsert(sessions).execute()
            ))
            log.info("Flushed %d sessions.", len(sessions))

        if events:
            await _retry_async(lambda: asyncio.to_thread(
                lambda: self._client.table("zone_events").insert(events).execute()
            ))
            log.info("Flushed %d zone events.", len(events))
