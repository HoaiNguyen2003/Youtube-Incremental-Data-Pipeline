import re
import time
import urllib.parse
import requests
import yt_dlp
from datetime import datetime
from googleapiclient.errors import HttpError
import youtube_api_client
import database
from logger import get_logger

logger = get_logger()

def parse_iso8601_duration(duration_str):
    """Parses ISO 8601 duration string (e.g., PT1H2M10S) to total seconds."""
    if not duration_str:
        return 0
    # Match pattern PT[#H][#M][#S]
    pattern = re.compile(r'PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?')
    match = pattern.match(duration_str)
    if not match:
        return 0
    hours = int(match.group(1)) if match.group(1) else 0
    minutes = int(match.group(2)) if match.group(2) else 0
    seconds = int(match.group(3)) if match.group(3) else 0
    return hours * 3600 + minutes * 60 + seconds

def resolve_channel_id(youtube, identifier):
    """
    Resolves a channel ID from a channel URL, handle, or plain ID.
    Returns (channel_id, channel_title) or (None, None) if not found.
    """
    identifier = urllib.parse.unquote(identifier.strip())
    
    # 1. Check if identifier is already a channel ID (starts with UC followed by 22 chars)
    if re.match(r'^UC[a-zA-Z0-9_-]{22}$', identifier):
        try:
            res = youtube.channels().list(part="snippet", id=identifier).execute()
            if res.get("items"):
                title = res["items"][0]["snippet"]["title"]
                return identifier, title
        except Exception as e:
            logger.error(f"Error checking channel ID directly: {e}")
            
    # 2. Extract handle from URL if present (supporting Unicode/Vietnamese handles)
    handle = None
    if "@" in identifier:
        match = re.search(r'(@[^\s/?#]+)', identifier)
        if match:
            handle = match.group(1)
    elif identifier.startswith("@"):
        handle = identifier
        
    if handle:
        logger.info(f"Attempting to resolve handle: {handle}")
        try:
            # Query official API using forHandle (Note: Google API forHandle should NOT include the '@' sign)
            clean_handle = handle.replace("@", "")
            res = youtube.channels().list(part="id,snippet", forHandle=clean_handle).execute()
            if res.get("items"):
                channel_id = res["items"][0]["id"]
                title = res["items"][0]["snippet"]["title"]
                logger.info(f"Resolved handle {handle} to channel ID {channel_id} (Title: {title})")
                return channel_id, title
            
            # Fallback search if forHandle returns empty (handles can sometimes fail depending on API sync)
            logger.warning(f"forHandle failed for {clean_handle}, falling back to search API")
            search_res = youtube.search().list(
                part="snippet", q=handle, type="channel", maxResults=1
            ).execute()
            if search_res.get("items"):
                channel_id = search_res["items"][0]["snippet"]["channelId"]
                title = search_res["items"][0]["snippet"]["channelTitle"]
                logger.info(f"Search API resolved handle {handle} to ID {channel_id} (Title: {title})")
                return channel_id, title
        except Exception as e:
            logger.error(f"Error resolving handle {handle}: {e}")

    # 3. Parse generic channel URL patterns
    # e.g., youtube.com/channel/UC...
    channel_url_match = re.search(r'youtube\.com/channel/(UC[a-zA-Z0-9_-]{22})', identifier)
    if channel_url_match:
        channel_id = channel_url_match.group(1)
        try:
            res = youtube.channels().list(part="snippet", id=channel_id).execute()
            if res.get("items"):
                title = res["items"][0]["snippet"]["title"]
                return channel_id, title
        except Exception as e:
            logger.error(f"Error parsing channel URL: {e}")

    return None, None

def fetch_dislike_count(video_id):
    """Fetches dislike count from returnyoutubedislikeapi.com. (Soft-fail)"""
    try:
        url = f"https://returnyoutubedislikeapi.com/Votes?videoId={video_id}"
        response = requests.get(url, timeout=3)
        if response.status_code == 200:
            data = response.json()
            return data.get("dislikes")
    except Exception as e:
        logger.warning(f"Failed to fetch dislikes for video {video_id}: {e}")
    return None

import json

def parse_json3_subtitle(json_str):
    try:
        data = json.loads(json_str)
        text_parts = []
        for event in data.get("events", []):
            if "segs" in event:
                for seg in event["segs"]:
                    utf8_text = seg.get("utf8", "").strip()
                    if utf8_text:
                        text_parts.append(utf8_text)
        raw_text = " ".join(text_parts)
        return " ".join(raw_text.split())
    except Exception:
        return None

def fetch_video_transcript(video_id):
    """Fetches and extracts clean subtitle/transcript text content. (Soft-fail)"""
    video_url = f"https://www.youtube.com/watch?v={video_id}"
    ydl_opts = {
        'writeautomaticsub': True,
        'skip_download': True,
        'quiet': True,
        'no_warnings': True,
    }
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            # Get metadata
            info = ydl.extract_info(video_url, download=False)
            subtitles = info.get('subtitles', {}) or info.get('automatic_captions', {})
            
            # Prioritize Vietnamese, then English
            lang = 'vi' if 'vi' in subtitles else ('en' if 'en' in subtitles else None)
            if not lang:
                return "No subtitles available"
                
            formats = subtitles[lang]
            # Prioritize json3 format since it's easy and clean to parse
            json3_format = next((fmt for fmt in formats if fmt.get('ext') == 'json3'), None)
            
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept-Language': 'vi,en-US;q=0.9,en;q=0.8',
                'Accept': '*/*'
            }
            
            if json3_format:
                url = json3_format.get('url')
                res = requests.get(url, headers=headers, timeout=5)
                if res.status_code == 200:
                    clean_text = parse_json3_subtitle(res.text)
                    if clean_text:
                        return clean_text[:5000] # Limit to 5000 chars for DB storage
            
            # Fallback to any other subtitle format (like VTT/SRT)
            other_format = formats[0]
            url = other_format.get('url')
            res = requests.get(url, headers=headers, timeout=5)
            if res.status_code == 200:
                text = res.text
                # Remove VTT/SRT tags and timestamps
                text = re.sub(r'<\/?c[^>]*>', '', text)
                text = re.sub(r'\d{2}:\d{2}:\d{2}\.\d{3}\s+-->\s+\d{2}:\d{2}:\d{2}\.\d{3}.*', '', text)
                text = re.sub(r'WEBVTT|Kind:|Language:', '', text)
                clean_lines = [line.strip() for line in text.split('\n') if line.strip() and not line.strip().isdigit()]
                return " ".join(clean_lines)[:5000]
                
            return f"Subtitle available [{lang}] but payload fetch failed (HTTP {res.status_code})"
    except Exception as e:
        logger.debug(f"yt-dlp subtitle fetch failed for {video_id}: {e}")
        return "Subtitle transcript unavailable"

def ingest_channel(channel_url_or_handle, video_limit=100, force_refresh=False, progress_callback=None, incremental=False):
    """
    Ingests channel details and video statistics into DuckDB database.
    Checks cache first unless force_refresh or incremental is True.
    """
    database.init_db()
    youtube = youtube_api_client.get_youtube_client()
    
    logger.info(f"Resolving channel identifier: '{channel_url_or_handle}'")
    channel_id, channel_title = resolve_channel_id(youtube, channel_url_or_handle)
    
    if not channel_id:
        raise ValueError(f"Could not resolve channel ID for input: '{channel_url_or_handle}'")
        
    # Check Cache (only in standard mode, not force_refresh and not incremental)
    if not force_refresh and not incremental:
        if database.check_cache_valid(channel_id, cache_hours=24):
            logger.info(f"Cache is valid for channel {channel_title} ({channel_id}). Skipping Ingestion.")
            return channel_id, channel_title, True
            
    logger.info(f"Starting ingestion for channel: {channel_title} (ID: {channel_id}) (Incremental: {incremental})")
    
    # 1. Fetch Channel stats
    chan_res = youtube.channels().list(part="statistics,contentDetails", id=channel_id).execute()
    if not chan_res.get("items"):
        raise ValueError("Channel not found in YouTube API")
        
    chan_item = chan_res["items"][0]
    stats = chan_item["statistics"]
    uploads_playlist_id = chan_item["contentDetails"]["relatedPlaylists"]["uploads"]
    
    subscribers = int(stats.get("subscriberCount", 0))
    views = int(stats.get("viewCount", 0))
    video_count = int(stats.get("videoCount", 0))
    
    # Save channel metadata
    database.upsert_channel(channel_id, channel_title, subscribers, views, video_count)
    
    # 2. Fetch Video list from uploads playlist
    video_ids = []
    next_page_token = None
    
    # Determine video limit
    limit = 999999 if video_limit == "All" else int(video_limit)
    hit_existing_video = False
    
    logger.info(f"Fetching video list from uploads playlist {uploads_playlist_id} (limit: {limit})")
    while len(video_ids) < limit:
        max_results = min(50, limit - len(video_ids))
        pl_res = youtube.playlistItems().list(
            part="contentDetails",
            playlistId=uploads_playlist_id,
            maxResults=max_results,
            pageToken=next_page_token
        ).execute()
        
        for item in pl_res.get("items", []):
            v_id = item["contentDetails"]["videoId"]
            if incremental and database.video_exists(v_id):
                logger.info(f"Incremental Update: Found existing video {v_id} in database. Stopping playlist scan.")
                hit_existing_video = True
                break
            video_ids.append(v_id)
            
        if hit_existing_video:
            break
            
        next_page_token = pl_res.get("nextPageToken")
        if not next_page_token:
            break
            
    logger.info(f"Found {len(video_ids)} videos to ingest. Fetching details...")
    
    total_videos = len(video_ids)
    processed_count = 0
    
    # 3. Fetch detailed stats for videos in batches of 50
    # Batch API call costs 1 quota unit per 50 videos
    for i in range(0, len(video_ids), 50):
        batch_ids = video_ids[i:i+50]
        batch_str = ",".join(batch_ids)
        
        logger.info(f"Fetching batch details for videos {i+1} to {min(i+50, len(video_ids))}")
        v_res = youtube.videos().list(
            part="snippet,statistics,contentDetails",
            id=batch_str
        ).execute()
        
        for v_item in v_res.get("items", []):
            v_id = v_item["id"]
            snippet = v_item["snippet"]
            v_stats = v_item["statistics"]
            v_details = v_item["contentDetails"]
            
            title = snippet["title"]
            v_views = int(v_stats.get("viewCount", 0))
            likes = int(v_stats.get("likeCount", 0))
            comment_count = int(v_stats.get("commentCount", 0))
            description = snippet.get("description", "")
            duration_raw = v_details.get("duration")
            duration_secs = parse_iso8601_duration(duration_raw)
            published_at = snippet["publishedAt"]
            tags = snippet.get("tags", [])
            tags_str = ",".join(tags) if tags else ""
            
            # Enrichment step (Soft-fail APIs)
            dislikes = fetch_dislike_count(v_id)
            
            # Since transcript scraping with yt-dlp is slow, we only run it for the top 5 videos in the list
            # to prevent high loading times (e.g. 1s per video * 100 videos = 1.6 minutes)
            # This is a key performance/DX trade-off.
            transcript = None
            if i == 0 and len(v_ids_ingested_in_batch := video_ids[i:i+50]) <= 5 or video_ids.index(v_id) < 5:
                logger.info(f"Checking subtitles for top video: '{title[:30]}...'")
                transcript = fetch_video_transcript(v_id)
            else:
                transcript = "Subtitles check skipped (performance limit)"
                
            # Save video to DuckDB
            database.upsert_video(
                video_id=v_id,
                channel_id=channel_id,
                title=title,
                views=v_views,
                likes=likes,
                dislikes=dislikes,
                duration=duration_secs,
                published_at=published_at,
                transcript=transcript,
                description=description,
                comment_count=comment_count,
                tags=tags_str
            )
            
            processed_count += 1
            if progress_callback:
                progress_percent = processed_count / total_videos
                progress_callback(progress_percent, f"Đang xử lý {processed_count}/{total_videos} video: {title[:20]}...")
                
            # Pacing requests dynamically to avoid YouTube timedtext and dislike rate limit (HTTP 429)
            has_fetched_sub = transcript and not transcript.startswith("Subtitles check skipped") and not transcript.startswith("No subtitles") and not "failed" in transcript
            sleep_time = 1.5 if has_fetched_sub else 0.2
            time.sleep(sleep_time)
            
    logger.info(f"Ingestion completed successfully for channel {channel_title}")
    return channel_id, channel_title, False

if __name__ == "__main__":
    # Test ingestion using a small test channel (e.g., Rick Astley channel)
    TEST_CHANNEL = "UCuAXFkgsw1L7xaCfnd5JJOw"
    print("Testing Ingestion Pipeline...")
    try:
        cid, title, cached = ingest_channel(TEST_CHANNEL, video_limit=5, force_refresh=True)
        print(f"[SUCCESS] Ingestion successful: {title} (ID: {cid}), Cached: {cached}")
    except Exception as e:
        print(f"[FAILURE] Ingestion failed: {e}")
