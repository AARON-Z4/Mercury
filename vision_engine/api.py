"""
api.py — FastAPI application.

Endpoints:
  POST /vision/start          — Start camera pipeline
  POST /vision/stop           — Stop camera pipeline
  GET  /analytics/summary     — Current KPI snapshot
  GET  /analytics/zones       — Per-zone dwell rates
  GET  /sessions              — Paginated sessions
  GET  /sessions/{id}         — Session detail
  GET  /ml/clusters           — Cluster archetypes
  GET  /health                — Health check

WebSocket:
  /ws/live                    — Real-time KPI broadcast (1 per second)
"""
import asyncio
import logging
import threading
import uuid
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Query, HTTPException
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware

log = logging.getLogger("api")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")

# ------------------------------------------------------------------
# Global pipeline state — single camera instance only
# ------------------------------------------------------------------
_pipeline_thread: Optional[threading.Thread] = None
_pipeline_stop_event = threading.Event()
_pipeline_lock = threading.Lock()
_latest_frame_jpg: Optional[bytes] = None
_frame_cv = threading.Condition()

# Shared state (injected from pipeline)
from core.analytics import AnalyticsEngine
from core.clustering import ClusteringEngine
from core.db import SupabaseWriter
from settings import settings

analytics = AnalyticsEngine()
clustering = ClusteringEngine(
    n_clusters=settings.KMEANS_CLUSTERS,
    min_sessions=settings.KMEANS_MIN_SESSIONS,
)
db: Optional[SupabaseWriter] = None
_ws_clients: set[WebSocket] = set()
_loop: Optional[asyncio.AbstractEventLoop] = None


# ------------------------------------------------------------------
# App lifecycle
# ------------------------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):
    global db, _loop
    _loop = asyncio.get_running_loop()
    db = SupabaseWriter(
        tenant_id=settings.SUPABASE_URL + ":default",
        batch_size=settings.DB_BATCH_SIZE,
        flush_interval=settings.DB_FLUSH_INTERVAL,
    )
    db.start(_loop)
    log.info("Neptune API started.")
    yield
    if db:
        await db.stop()
    log.info("Neptune API shut down.")


app = FastAPI(title="Neptune Vision Analytics", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS.split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ------------------------------------------------------------------
# Vision pipeline runner (runs in background thread)
# ------------------------------------------------------------------

def _run_pipeline(source, stop_event: threading.Event):
    """
    Background thread: camera → detection → tracking → analytics.
    Fully non-blocking relative to the FastAPI event loop.
    """
    import cv2
    from core.ingestion import CameraIngestion
    from tracker import ByteTracker
    from core.reid import ReIDExtractor, EmbeddingStore
    from core.token_map import TrackIDMap
    from core.zones import ZoneManager
    import datetime

    log.info("Pipeline starting with source: %s", source)

    ingestion = CameraIngestion(source=source, target_fps=settings.TARGET_FPS)
    tracker = ByteTracker(model_name=settings.YOLO_MODEL, conf_threshold=settings.YOLO_CONF)
    reid = ReIDExtractor(model_name=settings.REID_MODEL)
    emb_store = EmbeddingStore()
    token_map = TrackIDMap(ttl_seconds=settings.TOKEN_TTL, reid_threshold=settings.REID_THRESHOLD)

    # Set up zones dynamically from real camera frame size
    zone_mgr = ZoneManager()

    def _setup_zones(cap: cv2.VideoCapture) -> None:
        """Read actual frame dimensions and divide into three equal vertical thirds."""
        w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))  or 640
        h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)) or 480
        third = w // 3
        zone_mgr.load_from_dict([
            {"name": "Left",   "points": [[0,     0], [third,     0], [third,     h], [0,     h]]},
            {"name": "Center", "points": [[third, 0], [third * 2, 0], [third * 2, h], [third, h]]},
            {"name": "Right",  "points": [[third * 2, 0], [w, 0],     [w,         h], [third * 2, h]]},
        ])
        log.info("Zones set from camera: %dx%d → thirds at x=%d, x=%d", w, h, third, third * 2)



    prev_tokens: set = set()
    zones_initialized = False

    try:
        for _frame_idx, frame in ingestion.frames():
            if stop_event.is_set():
                break

            # Initialize zones from real frame size on first frame
            if not zones_initialized:
                _setup_zones(ingestion._cap)
                zones_initialized = True

            tracks = tracker.update(frame)
            current_tokens: set = set()

            for track in tracks:
                bbox = (track.x1, track.y1, track.x2, track.y2)
                embedding = reid.extract(frame, bbox)
                token = token_map.get_or_create(track.track_id, embedding, emb_store)
                if embedding is not None:
                    emb_store.update(token, embedding)

                cx, cy = track.centroid
                zone = zone_mgr.get_zone(cx, cy)
                current_tokens.add(token)
                analytics.on_frame_seen(token)

                sess_state = analytics._sessions.get(token)
                if sess_state and sess_state.current_zone != zone:
                    if zone:
                        analytics.on_zone_enter(token, zone)
                    else:
                        analytics.on_zone_exit(token)

            # People who disappeared this frame
            for lost in prev_tokens - current_tokens:
                analytics.on_person_lost(lost)

            prev_tokens = current_tokens

            # Flush closed sessions to ML + DB
            for sess in analytics.drain_closed_queue():
                result = clustering.predict(sess)
                clustering.add_session(sess)
                if db and _loop and result:
                    asyncio.run_coroutine_threadsafe(
                        db.update_session_cluster(sess.token, result.cluster_label,
                                                  result.centroid_distance, result.confidence_score),
                        _loop,
                    )

            # Generate live debug frame
            frame_disp = frame.copy()
            zone_mgr.draw(frame_disp)
            for track in tracks:
                cv2.rectangle(frame_disp, (int(track.x1), int(track.y1)), (int(track.x2), int(track.y2)), (0, 255, 0), 2)
            
            ret, buffer = cv2.imencode('.jpg', frame_disp)
            if ret:
                global _latest_frame_jpg
                with _frame_cv:
                    _latest_frame_jpg = buffer.tobytes()
                    _frame_cv.notify_all()

    except Exception as exc:
        log.error("Pipeline error: %s", exc, exc_info=True)
    finally:
        ingestion.stop()

        # Flush active sessions to analytics
        for token in list(analytics._sessions.keys()):
            analytics.close_session(token)

        token_map.purge_all()
        log.info("Pipeline stopped cleanly.")


# ------------------------------------------------------------------
# Vision control endpoints
# ------------------------------------------------------------------

@app.post("/vision/start", tags=["Vision"])
async def start_vision(source: str = "0"):
    global _pipeline_thread, _pipeline_stop_event

    with _pipeline_lock:
        if _pipeline_thread and _pipeline_thread.is_alive():
            raise HTTPException(status_code=409, detail="Pipeline already running.")

        _pipeline_stop_event.clear()
        _pipeline_thread = threading.Thread(
            target=_run_pipeline,
            args=(_pipeline_source(source), _pipeline_stop_event),
            daemon=True,
        )
        _pipeline_thread.start()

    return {"status": "started", "source": source}


@app.post("/vision/stop", tags=["Vision"])
async def stop_vision():
    with _pipeline_lock:
        if not (_pipeline_thread and _pipeline_thread.is_alive()):
            return {"status": "not_running"}
        _pipeline_stop_event.set()

    _pipeline_thread.join(timeout=10)
    return {"status": "stopped"}


def _generate_mjpeg():
    while True:
        with _frame_cv:
            _frame_cv.wait()
            jpg = _latest_frame_jpg
        if jpg is None:
            continue
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + jpg + b'\r\n')

@app.get("/vision/feed", tags=["Vision"])
async def vision_feed():
    return StreamingResponse(_generate_mjpeg(), media_type="multipart/x-mixed-replace; boundary=frame")


def _pipeline_source(source: str):
    """Convert string '0' to int 0 for webcam, else return as-is."""
    return int(source) if source.isdigit() else source


# ------------------------------------------------------------------
# Analytics endpoints
# ------------------------------------------------------------------

@app.get("/analytics/summary", tags=["Analytics"])
async def analytics_summary():
    return analytics.kpi_snapshot()


@app.get("/analytics/zones", tags=["Analytics"])
async def analytics_zones():
    snap = analytics.kpi_snapshot()
    return {"zones": snap.get("per_zone", {})}


# ------------------------------------------------------------------
# Session endpoints (Supabase passthrough)
# ------------------------------------------------------------------

@app.get("/sessions", tags=["Sessions"])
async def list_sessions(limit: int = Query(20, le=100), offset: int = Query(0)):
    if not db or not db._client:
        return {"data": [], "count": 0, "message": "No DB connection"}
    try:
        res = (
            db._client.table("sessions")
            .select("*")
            .order("first_seen_at", desc=True)
            .range(offset, offset + limit - 1)
            .execute()
        )
        return {"data": res.data, "count": len(res.data)}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.get("/sessions/{session_id}", tags=["Sessions"])
async def get_session(session_id: str):
    if not db or not db._client:
        raise HTTPException(status_code=503, detail="No DB connection")
    try:
        sess = db._client.table("sessions").select("*").eq("id", session_id).single().execute()
        events = db._client.table("zone_events").select("*").eq("session_id", session_id).execute()
        return {"session": sess.data, "zone_events": events.data}
    except Exception as exc:
        raise HTTPException(status_code=404, detail=str(exc))


# ------------------------------------------------------------------
# ML endpoint
# ------------------------------------------------------------------

@app.get("/ml/clusters", tags=["ML"])
async def get_clusters():
    return {"clusters": clustering.cluster_summary()}


# ------------------------------------------------------------------
# Health check
# ------------------------------------------------------------------

@app.get("/health", tags=["System"])
async def health():
    pipeline_running = bool(_pipeline_thread and _pipeline_thread.is_alive())
    return {
        "status": "ok",
        "pipeline": "running" if pipeline_running else "stopped",
        "db": "connected" if (db and db._client) else "mock",
    }


# ------------------------------------------------------------------
# WebSocket live KPI broadcast
# ------------------------------------------------------------------

@app.websocket("/ws/live")
async def ws_live(websocket: WebSocket):
    await websocket.accept()
    _ws_clients.add(websocket)
    log.info("WS client connected. Total: %d", len(_ws_clients))

    try:
        while True:
            snap = analytics.kpi_snapshot()
            try:
                await websocket.send_json(snap)
            except Exception:
                break
            await asyncio.sleep(1.0)
    except WebSocketDisconnect:
        pass
    finally:
        _ws_clients.discard(websocket)
        log.info("WS client disconnected. Total: %d", len(_ws_clients))
