import os
from pathlib import Path
from pydantic import BaseModel

# Base directory paths resolved relative to this file
BACKEND_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BACKEND_DIR.parent
DATA_DIR = PROJECT_ROOT / "data"
ROAD_NETWORKS_DIR = DATA_DIR / "road_networks"
EXPERIMENTS_DB_PATH = DATA_DIR / "experiments.db"

# Ensure directories exist
ROAD_NETWORKS_DIR.mkdir(parents=True, exist_ok=True)

class Settings(BaseModel):
    PROJECT_NAME: str = "AI-Powered Intelligent Route Finding & Algorithm Visualization System"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api"
    HOST: str = "127.0.0.1"
    PORT: int = 8000
    CORS_ORIGINS: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "*"
    ]
    
    # Initial Geographic Study Area: Dhanmondi, Dhaka, Bangladesh
    DEFAULT_AREA: str = "Dhanmondi, Dhaka"
    DEFAULT_CENTER_LAT: float = 23.7461
    DEFAULT_CENTER_LON: float = 90.3742

settings = Settings()

