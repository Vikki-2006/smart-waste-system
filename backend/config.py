import os
import tempfile

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _load_dotenv():
    env_path = os.path.join(BASE_DIR, ".env")
    if not os.path.exists(env_path):
        return
    with open(env_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, val = line.split("=", 1)
            key = key.strip()
            val = val.strip().strip('"').strip("'")
            os.environ.setdefault(key, val)


_load_dotenv()

IS_VERCEL = bool(os.environ.get("VERCEL") or os.environ.get("VERCEL_ENV"))
SOURCE_DB_PATH = os.path.join(BASE_DIR, "waste_system.db")


def _resolve_db_path():
    custom = os.environ.get("SMART_WASTE_DB")
    if custom:
        return custom
    if IS_VERCEL:
        tmp_dir = "/tmp" if os.name != "nt" else tempfile.gettempdir()
        return os.path.join(tmp_dir, "waste_system.db")
    return SOURCE_DB_PATH


class Config:
    IS_VERCEL = IS_VERCEL
    BASE_DIR = BASE_DIR
    FRONTEND_DIR = os.path.join(BASE_DIR, "frontend")
    SOURCE_DB_PATH = SOURCE_DB_PATH
    SECRET_KEY = os.environ.get("SMART_WASTE_SECRET", "tn-swm-smartcity-secret-2026")
    DB_PATH = _resolve_db_path()
    HOST = os.environ.get("FLASK_HOST", "0.0.0.0")
    PORT = int(os.environ.get("FLASK_PORT", "5000"))
    DEBUG = os.environ.get("FLASK_DEBUG", "true").lower() == "true"
    DIESEL_PRICE_INR = float(os.environ.get("DIESEL_PRICE_INR", "94.50"))
    OSRM_ENABLED = os.environ.get("OSRM_ENABLED", "true").lower() == "true"
    OSRM_BASE_URL = os.environ.get("OSRM_BASE_URL", "https://router.project-osrm.org")
    STATE_NAME = "Tamil Nadu"
