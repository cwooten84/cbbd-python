"""
Configuration file for Basketball Prediction System.
Handles API keys, settings, and environment variables.
"""

import os
from dotenv import load_dotenv
from pathlib import Path

# Load environment variables from .env file
load_dotenv()

# Project root directory
ROOT_DIR = Path(__file__).parent.parent

# API Keys
CFBD_API_KEY = os.getenv("CFBD_API_KEY", "")
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
GROK_API_KEY = os.getenv("GROK_API_KEY", "")

# Season Configuration
CURRENT_SEASON = 2025
SEASON_START_DATE = "2025-11-04"  # Approximate start of 2025-26 season

# API Endpoints
CFBD_BASE_URL = "https://api.collegebasketballdata.com"
DEEPSEEK_BASE_URL = "https://api.deepseek.com/v1"
GROK_BASE_URL = "https://api.x.ai/v1"

# Model Configuration
DEEPSEEK_MODEL = "deepseek-chat"
GROK_MODEL = "grok-beta"

# Prediction Settings
CONFIDENCE_THRESHOLD_HIGH = 80.0  # High confidence threshold (%)
CONFIDENCE_THRESHOLD_MEDIUM = 65.0  # Medium confidence threshold (%)
PREDICTION_LOOKAHEAD_DAYS = 14  # Number of days to look ahead for predictions

# Statistical Model Parameters
ELO_K_FACTOR = 32  # Elo rating adjustment factor
ELO_INITIAL_RATING = 1500  # Initial Elo rating for new teams
HOME_ADVANTAGE_POINTS = 3.5  # Average home court advantage in points

# Caching Settings
CACHE_DB_PATH = ROOT_DIR / "data" / "cache" / "basketball_cache.db"
CACHE_EXPIRY_HOURS = 24  # Cache expiration time in hours

# UI Settings
FLASK_HOST = "0.0.0.0"
FLASK_PORT = 5000
FLASK_DEBUG = os.getenv("FLASK_DEBUG", "True").lower() == "true"

# Logging
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
LOG_FILE = ROOT_DIR / "data" / "prediction_system.log"

# Division I Basketball specific
DIVISION = "I"
BASKETBALL_CONFERENCES = [
    "ACC", "Big Ten", "Big 12", "SEC", "Pac-12", "Big East",
    "American", "Mountain West", "West Coast", "Atlantic 10"
]

def validate_config():
    """Validate that all required configuration is present."""
    errors = []

    if not CFBD_API_KEY:
        errors.append("CFBD_API_KEY not set in environment variables")

    if not DEEPSEEK_API_KEY:
        errors.append("DEEPSEEK_API_KEY not set in environment variables")

    if not GROK_API_KEY:
        errors.append("GROK_API_KEY not set in environment variables")

    if errors:
        raise ValueError("Configuration errors:\n" + "\n".join(f"  - {e}" for e in errors))

    return True

def get_config_summary():
    """Return a summary of current configuration (without secrets)."""
    return {
        "season": CURRENT_SEASON,
        "season_start": SEASON_START_DATE,
        "lookahead_days": PREDICTION_LOOKAHEAD_DAYS,
        "confidence_thresholds": {
            "high": CONFIDENCE_THRESHOLD_HIGH,
            "medium": CONFIDENCE_THRESHOLD_MEDIUM
        },
        "cache_expiry_hours": CACHE_EXPIRY_HOURS,
        "elo_settings": {
            "k_factor": ELO_K_FACTOR,
            "initial_rating": ELO_INITIAL_RATING,
            "home_advantage": HOME_ADVANTAGE_POINTS
        }
    }
