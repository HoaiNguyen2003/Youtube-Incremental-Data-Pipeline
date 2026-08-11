from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import database

# Initialize database
database.init_db()

app = FastAPI(
    title="YouTube Channel Metrics REST API",
    description="REST API for serving aggregated channel and video metrics from DuckDB",
    version="1.0.0"
)

# Enable CORS for frontend integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def read_root():
    return {"message": "Welcome to YouTube Channel Metrics API. Go to /docs for Swagger UI documentation."}

@app.get("/api/channel/{channel_id}")
def get_channel_summary(channel_id: str):
    """
    Get channel general summary including subscriber count, total views,
    video count, and custom database calculations.
    """
    channel = database.get_channel(channel_id)
    if not channel:
        raise HTTPException(status_code=404, detail="Channel not found in database. Run pipeline to ingest.")
    
    # Get calculated database totals (views, likes, comments)
    db_totals = database.get_channel_db_totals(channel_id)
    
    return {
        "channel_metadata": channel,
        "database_stats": db_totals
    }

@app.get("/api/channel/{channel_id}/videos")
def get_channel_videos_list(channel_id: str):
    """
    Get a list of all videos stored in the database for a specific channel.
    """
    channel = database.get_channel(channel_id)
    if not channel:
        raise HTTPException(status_code=404, detail="Channel not found in database.")
    
    videos = database.get_channel_videos(channel_id)
    return {
        "channel_id": channel_id,
        "total_videos_in_db": len(videos),
        "videos": videos
    }

@app.get("/api/video/{video_id}")
def get_video_detail(video_id: str):
    """
    Get full metadata details and transcript of a specific video by its ID.
    """
    conn = database.get_connection()
    try:
        res = conn.execute("SELECT * FROM videos WHERE video_id = ?", (video_id,)).fetchone()
        if not res:
            raise HTTPException(status_code=404, detail="Video not found in database.")
        cols = [desc[0] for desc in conn.description]
        video_data = dict(zip(cols, res))
        return video_data
    finally:
        conn.close()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
