import os
import sys
import unittest
import datetime

# Add parent directory to sys.path to import modules correctly
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import database

class TestDatabase(unittest.TestCase):
    def setUp(self):
        # Use a temporary database for testing
        self.test_db_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "youtube_test.db")
        database.DB_PATH = self.test_db_path
        database.init_db()

    def tearDown(self):
        # Close connection and clean up database file
        if os.path.exists(self.test_db_path):
            try:
                os.remove(self.test_db_path)
            except PermissionError:
                pass # DuckDB might still have file locks

    def test_upsert_channel(self):
        database.upsert_channel(
            channel_id="UC_test",
            title="Test Channel",
            subscribers=1000,
            views=50000,
            video_count=10
        )
        
        channel = database.get_channel("UC_test")
        self.assertIsNotNone(channel)
        self.assertEqual(channel["title"], "Test Channel")
        self.assertEqual(channel["subscribers"], 1000)
        self.assertEqual(channel["views"], 50000)
        self.assertEqual(channel["video_count"], 10)

    def test_upsert_video(self):
        database.upsert_video(
            video_id="vid_test",
            channel_id="UC_test",
            title="Test Video Title",
            views=100,
            likes=10,
            dislikes=2,
            duration=120,
            published_at="2026-07-10T12:00:00Z",
            transcript="Test Transcript"
        )
        
        videos = database.get_channel_videos("UC_test")
        self.assertEqual(len(videos), 1)
        self.assertEqual(videos[0]["video_id"], "vid_test")
        self.assertEqual(videos[0]["title"], "Test Video Title")
        self.assertEqual(videos[0]["views"], 100)
        self.assertEqual(videos[0]["likes"], 10)
        self.assertEqual(videos[0]["dislikes"], 2)
        self.assertEqual(videos[0]["duration"], 120)
        self.assertEqual(videos[0]["transcript"], "Test Transcript")

    def test_video_exists(self):
        # Video should not exist initially
        self.assertFalse(database.video_exists("vid_test_exists"))
        
        # Insert video
        database.upsert_video(
            video_id="vid_test_exists",
            channel_id="UC_test",
            title="Test Video Exists",
            views=100,
            likes=10,
            dislikes=2,
            duration=120,
            published_at="2026-07-10T12:00:00Z"
        )
        
        # Video should now exist
        self.assertTrue(database.video_exists("vid_test_exists"))

    def test_cache_validation(self):
        # Cache should be invalid if channel does not exist
        self.assertFalse(database.check_cache_valid("UC_non_existent"))
        
        # Ingest a channel (sets updated_at to now)
        database.upsert_channel("UC_test", "Test", 10, 100, 1)
        self.assertTrue(database.check_cache_valid("UC_test", cache_hours=24))

if __name__ == "__main__":
    unittest.main()
