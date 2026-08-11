import os
import sys
import unittest
from unittest.mock import MagicMock

# Add parent directory to sys.path to import modules correctly
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pipeline

class TestPipeline(unittest.TestCase):
    def test_parse_iso8601_duration(self):
        # Test basic cases
        self.assertEqual(pipeline.parse_iso8601_duration("PT15S"), 15)
        self.assertEqual(pipeline.parse_iso8601_duration("PT2M10S"), 130)
        self.assertEqual(pipeline.parse_iso8601_duration("PT1H2M10S"), 3730)
        # Test empty/invalid
        self.assertEqual(pipeline.parse_iso8601_duration(""), 0)
        self.assertEqual(pipeline.parse_iso8601_duration(None), 0)

    def test_resolve_channel_id_direct(self):
        # Mock YouTube client
        mock_youtube = MagicMock()
        
        # Test resolving channel ID directly (already starts with UC)
        mock_youtube.channels().list().execute.return_value = {
            "items": [{"snippet": {"title": "Test Channel"}}]
        }
        
        cid, title = pipeline.resolve_channel_id(mock_youtube, "UCuAXFkgsw1L7xaCfnd5JJOw")
        self.assertEqual(cid, "UCuAXFkgsw1L7xaCfnd5JJOw")
        self.assertEqual(title, "Test Channel")

    def test_resolve_channel_id_handle(self):
        mock_youtube = MagicMock()
        
        # Test resolving handle using forHandle
        mock_youtube.channels().list().execute.return_value = {
            "items": [{"id": "UC_resolved_handle", "snippet": {"title": "Handle Channel"}}]
        }
        
        cid, title = pipeline.resolve_channel_id(mock_youtube, "@TestHandle")
        self.assertEqual(cid, "UC_resolved_handle")
        self.assertEqual(title, "Handle Channel")

    def test_resolve_channel_id_unicode_handle(self):
        mock_youtube = MagicMock()
        mock_youtube.channels().list().execute.return_value = {
            "items": [{"id": "UC_unicode", "snippet": {"title": "Triet Tam"}}]
        }
        cid, title = pipeline.resolve_channel_id(mock_youtube, "https://www.youtube.com/@TH%C3%8DNHPH%C3%81P%C3%82M")
        self.assertEqual(cid, "UC_unicode")
        self.assertEqual(title, "Triet Tam")
        mock_youtube.channels().list.assert_called_with(part="id,snippet", forHandle="THÍNHPHÁPÂM")

    @unittest.mock.patch('pipeline.youtube_api_client.get_youtube_client')
    @unittest.mock.patch('pipeline.database')
    def test_ingest_channel_incremental(self, mock_db, mock_get_client):
        mock_youtube = MagicMock()
        mock_get_client.return_value = mock_youtube
        
        # Mock resolve_channel_id call & channel metadata call
        mock_youtube.channels().list().execute.side_effect = [
            {"items": [{"snippet": {"title": "Test Channel"}}]},
            {"items": [{
                "statistics": {"subscriberCount": "100", "viewCount": "1000", "videoCount": "5"},
                "contentDetails": {"relatedPlaylists": {"uploads": "UU_test"}}
            }]}
        ]
        
        # Mock playlistItems list
        mock_youtube.playlistItems().list().execute.return_value = {
            "items": [
                {"contentDetails": {"videoId": "vid_new_1"}},
                {"contentDetails": {"videoId": "vid_existing_1"}},
                {"contentDetails": {"videoId": "vid_new_2"}}
            ]
        }
        
        # Mock video stats response (empty is fine for this test flow)
        mock_youtube.videos().list().execute.return_value = {"items": []}
        
        # Mock database functions
        mock_db.video_exists.side_effect = lambda vid: vid == "vid_existing_1"
        mock_db.check_cache_valid.return_value = False
        
        # Run incremental ingestion
        pipeline.ingest_channel("UC_test_inc_123456789012", video_limit=10, incremental=True)
        
        # Assert database.video_exists was called for vid_new_1 and vid_existing_1
        mock_db.video_exists.assert_any_call("vid_new_1")
        mock_db.video_exists.assert_any_call("vid_existing_1")
        
        # Verify it stopped at vid_existing_1 and did not check vid_new_2
        with self.assertRaises(AssertionError):
            mock_db.video_exists.assert_any_call("vid_new_2")

if __name__ == "__main__":
    unittest.main()
