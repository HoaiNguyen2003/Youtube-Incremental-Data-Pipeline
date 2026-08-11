import os
import logging
from logging.handlers import RotatingFileHandler

# Define logs directory and file path
LOG_DIR = os.path.join(os.path.dirname(__file__), "logs")
LOG_FILE = os.path.join(LOG_DIR, "app.log")

# Ensure logs directory exists
os.makedirs(LOG_DIR, exist_ok=True)

# Configure logger
logger = logging.getLogger("youtube_info_pipeline")
logger.setLevel(logging.INFO)

# Prevent adding duplicate handlers if logger is already configured
if not logger.handlers:
    # Formatter for log messages
    formatter = logging.Formatter(
        "[%(asctime)s] %(levelname)s [%(filename)s:%(lineno)d]: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )
    
    # Console handler (writes to terminal)
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    # File handler (writes to app.log, rotates at 1MB, keeps 3 backups)
    file_handler = RotatingFileHandler(
        LOG_FILE, maxBytes=1024 * 1024, backupCount=3, encoding="utf-8"
    )
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

def get_logger():
    """Returns the configured pipeline logger."""
    return logger
