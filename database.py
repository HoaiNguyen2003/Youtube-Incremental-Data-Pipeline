import duckdb
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), "youtube_data.db")

def get_connection():
    """Returns a connection to the local DuckDB database."""
    return duckdb.connect(DB_PATH)

def init_db():
    """Initializes the database schema if tables do not exist and runs migrations."""
    conn = get_connection()
    try:
        # Create channels table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS channels (
                channel_id VARCHAR PRIMARY KEY,
                title VARCHAR,
                subscribers BIGINT,
                views BIGINT,
                video_count INTEGER,
                updated_at TIMESTAMP
            )
        """)
        
        # Create videos table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS videos (
                video_id VARCHAR PRIMARY KEY,
                channel_id VARCHAR,
                title VARCHAR,
                views BIGINT,
                likes BIGINT,
                dislikes BIGINT,
                duration INTEGER,
                published_at TIMESTAMP,
                transcript TEXT,
                updated_at TIMESTAMP,
                description TEXT,
                comment_count BIGINT,
                tags VARCHAR
            )
        """)
        
        # Check and run database migrations for existing installations
        columns_info = conn.execute("PRAGMA table_info(videos)").fetchall()
        column_names = [col[1] for col in columns_info]
        
        if "description" not in column_names:
            conn.execute("ALTER TABLE videos ADD COLUMN description TEXT")
            
        if "comment_count" not in column_names:
            conn.execute("ALTER TABLE videos ADD COLUMN comment_count BIGINT")
            
        if "tags" not in column_names:
            conn.execute("ALTER TABLE videos ADD COLUMN tags VARCHAR")
            
        conn.commit()
    finally:
        conn.close()

def upsert_channel(channel_id, title, subscribers, views, video_count):
    """Upserts a channel record into the database."""
    conn = get_connection()
    try:
        now = datetime.now()
        conn.execute("""
            INSERT OR REPLACE INTO channels (channel_id, title, subscribers, views, video_count, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (channel_id, title, subscribers, views, video_count, now))
        conn.commit()
    finally:
        conn.close()

def upsert_video(video_id, channel_id, title, views, likes, dislikes, duration, published_at, transcript=None, description=None, comment_count=0, tags=None):
    """Upserts a video record into the database."""
    conn = get_connection()
    try:
        now = datetime.now()
        # Parse published_at string to datetime if it's a string
        if isinstance(published_at, str):
            # YouTube API typically returns ISO format like '2026-07-10T12:00:00Z'
            published_at = published_at.replace("Z", "")
            try:
                published_at = datetime.fromisoformat(published_at)
            except ValueError:
                published_at = now

        conn.execute("""
            INSERT OR REPLACE INTO videos (
                video_id, channel_id, title, views, likes, dislikes, duration, published_at, transcript, updated_at, description, comment_count, tags
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (video_id, channel_id, title, views, likes, dislikes, duration, published_at, transcript, now, description, comment_count, tags))
        conn.commit()
    finally:
        conn.close()

def get_channel(channel_id):
    """Fetches a channel record by its ID."""
    conn = get_connection()
    try:
        res = conn.execute("SELECT * FROM channels WHERE channel_id = ?", (channel_id,)).fetchone()
        if res:
            cols = [desc[0] for desc in conn.description]
            return dict(zip(cols, res))
        return None
    finally:
        conn.close()

def get_channel_videos(channel_id):
    """Fetches all video records for a channel."""
    conn = get_connection()
    try:
        res = conn.execute("SELECT * FROM videos WHERE channel_id = ? ORDER BY published_at DESC", (channel_id,)).fetchall()
        cols = [desc[0] for desc in conn.description]
        return [dict(zip(cols, row)) for row in res]
    finally:
        conn.close()

def get_channel_db_totals(channel_id):
    """Calculates sums of views, likes, and comments for all videos stored for a channel."""
    conn = get_connection()
    try:
        res = conn.execute("""
            SELECT SUM(views), SUM(likes), SUM(comment_count) 
            FROM videos 
            WHERE channel_id = ?
        """, (channel_id,)).fetchone()
        if res:
            return {
                "total_views": res[0] or 0,
                "total_likes": res[1] or 0,
                "total_comments": res[2] or 0
            }
        return {"total_views": 0, "total_likes": 0, "total_comments": 0}
    finally:
        conn.close()

def video_exists(video_id):
    """Checks if a video record exists in the database."""
    conn = get_connection()
    try:
        res = conn.execute("SELECT 1 FROM videos WHERE video_id = ?", (video_id,)).fetchone()
        return res is not None
    finally:
        conn.close()

def check_cache_valid(channel_id, cache_hours=24):
    """Checks if a channel's cached data is still valid (less than cache_hours old)."""
    channel = get_channel(channel_id)
    if not channel:
        return False
    
    updated_at = channel.get("updated_at")
    if not updated_at:
        return False
    
    # Calculate time difference
    diff = datetime.now() - updated_at
    hours_passed = diff.total_seconds() / 3600.0
    return hours_passed < cache_hours

if __name__ == "__main__":
    print("Initializing Database...")
    init_db()
    print("Database initialized successfully at:", DB_PATH)
