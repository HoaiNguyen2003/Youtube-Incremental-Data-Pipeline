import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file relative to this file
env_path = Path(__file__).parent / ".env"
load_dotenv(dotenv_path=env_path)


# Configuration variables
YOUTUBE_API_KEY = os.getenv("YOUTUBE_API_KEY")

def validate_config():
    """Validates that necessary configuration keys are set."""
    if not YOUTUBE_API_KEY or YOUTUBE_API_KEY == "YOUR_API_KEY_HERE":
        return False, "YOUTUBE_API_KEY is not set or is set to placeholder in .env"
    return True, None
