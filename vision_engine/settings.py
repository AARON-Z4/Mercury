"""
settings.py — All configurable parameters loaded from environment variables.
Import this module instead of os.getenv() scattered across the codebase.
"""
import os
from dotenv import load_dotenv

# Load root .env
_env_path = os.path.join(os.path.dirname(__file__), "../.env")
load_dotenv(_env_path)
load_dotenv()  # also load from CWD if different


class Settings:
    # --- Supabase ---
    SUPABASE_URL: str = os.getenv("SUPABASE_URL", "")
    SUPABASE_KEY: str = os.getenv("SUPABASE_KEY", "")

    # --- Vision Pipeline ---
    CAMERA_SOURCE: str = os.getenv("CAMERA_SOURCE", "0")          # "0" = default webcam
    TARGET_FPS: int = int(os.getenv("TARGET_FPS", "10"))
    YOLO_MODEL: str = os.getenv("YOLO_MODEL", "yolov8n.pt")
    YOLO_CONF: float = float(os.getenv("YOLO_CONF", "0.40"))

    # --- ReID ---
    REID_MODEL: str = os.getenv("REID_MODEL", "osnet_x0_25")
    REID_THRESHOLD: float = float(os.getenv("REID_THRESHOLD", "0.35"))

    # --- Token Map ---
    TOKEN_TTL: float = float(os.getenv("TOKEN_TTL", "30.0"))

    # --- Analytics ---
    DB_BATCH_SIZE: int = int(os.getenv("DB_BATCH_SIZE", "5"))
    DB_FLUSH_INTERVAL: float = float(os.getenv("DB_FLUSH_INTERVAL", "5.0"))

    # --- API ---
    API_HOST: str = os.getenv("API_HOST", "0.0.0.0")
    API_PORT: int = int(os.getenv("API_PORT", "8000"))
    ALLOWED_ORIGINS: str = os.getenv("ALLOWED_ORIGINS", "http://localhost:3000")

    # --- ML ---
    KMEANS_CLUSTERS: int = int(os.getenv("KMEANS_CLUSTERS", "3"))
    KMEANS_MIN_SESSIONS: int = int(os.getenv("KMEANS_MIN_SESSIONS", "10"))


settings = Settings()
