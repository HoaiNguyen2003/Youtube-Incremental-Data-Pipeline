import sys
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
import config

def get_youtube_client():
    """Initializes and returns the official YouTube Data API v3 client."""
    is_valid, error_msg = config.validate_config()
    if not is_valid:
        raise ValueError(error_msg)
    
    return build("youtube", "v3", developerKey=config.YOUTUBE_API_KEY)

import json

def verify_api_key():
    """Verifies if the configured YouTube API Key is valid by calling a lightweight channels request (1 unit quota)."""
    try:
        youtube = get_youtube_client()
        # Query lightweight channels list endpoint to verify API key (1 unit vs 100 units for search)
        request = youtube.channels().list(
            part="id",
            id="UC_x5XG1OV2P6uYZ5FHSFzKA",
            maxResults=1
        )
        response = request.execute()
        return True, "API Key is valid. Verification successful."
    except HttpError as e:
        try:
            error_details = json.loads(e.content.decode("utf-8"))
            msg = error_details.get("error", {}).get("message", e.reason)
        except Exception:
            msg = e.reason
        return False, f"HTTP Error from YouTube API: {msg}"
    except ValueError as e:
        return False, str(e)
    except Exception as e:
        return False, f"Unexpected error during verification: {str(e)}"

if __name__ == "__main__":
    print("Testing YouTube API Connection...")
    success, message = verify_api_key()
    if success:
        print(f"[SUCCESS] {message}")
    else:
        print(f"[FAILURE] {message}")
        print("\nTo fix this:")
        print("1. Copy F:\\Project DE\\youtube-infor\\.env.example to F:\\Project DE\\youtube-infor\\.env")
        print("2. Set YOUTUBE_API_KEY to your real Google YouTube Data API v3 Key.")
        sys.exit(1)
