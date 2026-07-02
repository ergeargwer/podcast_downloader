import sys
import os
import time
import threading
import requests

# Set path to include local modules
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from app import app, download_sessions

def run_server():
    """Runs Flask server silently on a custom testing port."""
    import logging
    log = logging.getLogger('werkzeug')
    log.setLevel(logging.ERROR)
    app.run(host='127.0.0.1', port=5001)

def test_api():
    # Start the test server in a background daemon thread
    server_thread = threading.Thread(target=run_server)
    server_thread.daemon = True
    server_thread.start()
    
    # Wait for the flask server to spin up
    time.sleep(2.0)
    
    url = "https://podcasts.apple.com/tw/podcast/id1562034718"
    
    try:
        # 1. Test fetch_podcast
        print("Testing POST /api/fetch_podcast ...")
        res = requests.post("http://127.0.0.1:5001/api/fetch_podcast", json={"url": url}, timeout=15)
        print("Response Code:", res.status_code)
        data = res.json()
        print("Response JSON:", data)
        assert res.status_code == 200
        assert "podcast_name" in data
        assert "rss_url" in data
        assert "total_count" in data
        
        rss_url = data["rss_url"]
        podcast_name = data["podcast_name"]
        
        # 2. Test list_episodes
        print("\nTesting POST /api/list_episodes ...")
        res = requests.post("http://127.0.0.1:5001/api/list_episodes", json={
            "rss_url": rss_url,
            "start_date": "2026-04-01",
            "end_date": "2026-04-30"
        }, timeout=15)
        print("Response Code:", res.status_code)
        ep_data = res.json()
        episodes_found = ep_data.get("episodes", [])
        print(f"Found matching episodes: {len(episodes_found)}")
        assert res.status_code == 200
        assert "episodes" in ep_data
        
        # 3. Test download triggering
        if episodes_found:
            test_ep = episodes_found[0]
            print(f"\nTesting POST /api/download for episode: {test_ep['title']} ...")
            res = requests.post("http://127.0.0.1:5001/api/download", json={
                "rss_url": rss_url,
                "podcast_title": podcast_name,
                "episodes": [test_ep]
            }, timeout=15)
            print("Response Code:", res.status_code)
            dl_data = res.json()
            print("Response JSON:", dl_data)
            assert res.status_code == 200
            assert "session_id" in dl_data
            
            session_id = dl_data["session_id"]
            
            # Wait for download thread to download the episode
            print("Waiting for download to process...")
            time.sleep(5.0)
            
            # Inspect session state directly in server dict
            session = download_sessions.get(session_id)
            print("Session State in Server Dict:", session)
            assert session is not None
            assert len(session.get("results", [])) > 0
            
        print("\nAll Web API tests passed successfully!")
        
    except Exception as e:
        print("\nTest failed with error:", e)
        sys.exit(1)

if __name__ == "__main__":
    test_api()
