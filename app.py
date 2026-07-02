import os
import uuid
import json
import time
import threading
from flask import Flask, render_template, request, jsonify, Response

import podcast_rss
import downloader

app = Flask(__name__)

HISTORY_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'history.json')

def read_history():
    """Reads download history from local JSON file."""
    if not os.path.exists(HISTORY_FILE):
        return []
    try:
        with open(HISTORY_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return []

def write_history(history_list):
    """Writes download history to local JSON file."""
    try:
        with open(HISTORY_FILE, 'w', encoding='utf-8') as f:
            json.dump(history_list, f, ensure_ascii=False, indent=2)
    except Exception:
        pass

def add_to_history(url, name):
    """Appends/updates a podcast in the history list (keeping recent 20)."""
    history = read_history()
    url_norm = url.strip()
    # Remove if already exists so we can move it to the top/recent
    history = [item for item in history if item.get('url', '').strip() != url_norm]
    history.insert(0, {'url': url_norm, 'name': name})
    history = history[:20]
    write_history(history)

# Global session dictionary to store download status
download_sessions = {}

def download_task(session_id, podcast_title, episodes):
    """Background task to download episodes sequentially."""
    session = download_sessions[session_id]
    session['status'] = 'downloading'
    
    for idx, ep in enumerate(episodes):
        session['current_index'] = idx + 1
        session['current_title'] = ep['title']
        session['progress_percent'] = int((idx / len(episodes)) * 100)
        
        url = ep.get('enclosure_url')
        ep_title = ep.get('title', 'Untitled Episode')
        ep_date = ep.get('pub_date_str', 'Unknown Date')
        
        res = {
            'title': ep_title,
            'pub_date_str': ep_date,
            'status': 'failed',
            'path': '',
            'error': ''
        }
        
        if not url:
            res['error'] = 'No enclosure URL found'
            session['results'].append(res)
            continue
            
        try:
            # Download episode and retrieve outcome and absolute path
            status, path = downloader.download_episode_web(url, podcast_title, ep_title, ep_date)
            res['status'] = status
            res['path'] = path
        except Exception as e:
            res['error'] = str(e)
            
        session['results'].append(res)
        
    # Finalize state
    session['current_index'] = len(episodes)
    session['current_title'] = ''
    session['progress_percent'] = 100
    session['status'] = 'completed'
    session['done'] = True

@app.route('/')
def index():
    """Renders the single page web UI."""
    return render_template('index.html')

@app.route('/api/fetch_podcast', methods=['POST'])
def fetch_podcast():
    """Resolves Apple Podcast URL and reads podcast details."""
    data = request.get_json() or {}
    url = data.get('url', '').strip()
    if not url:
        return jsonify({"error": "URL cannot be empty."}), 400
        
    try:
        feed_url = url
        if "podcasts.apple.com" in url:
            feed_url = podcast_rss.get_rss_from_apple_podcast(url)
            
        podcast_title, episodes = podcast_rss.parse_rss_feed(feed_url)
        
        # Save search to history file
        add_to_history(url, podcast_title)
        
        return jsonify({
            "podcast_name": podcast_title,
            "rss_url": feed_url,
            "total_count": len(episodes)
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/get_history', methods=['GET'])
def get_history():
    """Retrieves list of historically downloaded podcasts."""
    return jsonify({
        "history": read_history()
    })

@app.route('/api/list_episodes', methods=['POST'])
def list_episodes():
    """Parses feed and returns filtered episode list."""
    data = request.get_json() or {}
    rss_url = data.get('rss_url', '').strip()
    start_date = data.get('start_date', '').strip()
    end_date = data.get('end_date', '').strip()
    
    if not rss_url:
        return jsonify({"error": "RSS URL is required."}), 400
        
    try:
        podcast_title, episodes = podcast_rss.parse_rss_feed(rss_url)
        filtered = podcast_rss.filter_episodes(episodes, start_date, end_date)
        
        # Format list to remove non-JSON serializable objects and check if already downloaded
        episodes_list = []
        for ep in filtered:
            is_downloaded = downloader.check_exists(
                podcast_title,
                ep['title'],
                ep['pub_date_str'],
                ep['enclosure_url']
            )
            episodes_list.append({
                'title': ep['title'],
                'pub_date_str': ep['pub_date_str'],
                'enclosure_url': ep['enclosure_url'],
                'duration': ep['duration'],
                'downloaded': is_downloaded
            })
            
        return jsonify({
            "episodes": episodes_list
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/download', methods=['POST'])
def download():
    """Initializes the background download session."""
    data = request.get_json() or {}
    rss_url = data.get('rss_url', '').strip()
    podcast_title = data.get('podcast_title', '').strip()
    episodes = data.get('episodes', [])
    
    if not podcast_title or not episodes:
        return jsonify({"error": "Podcast title and episodes selection are required."}), 400
        
    # Generate unique session ID
    session_id = uuid.uuid4().hex
    
    # Initialize download session status
    download_sessions[session_id] = {
        'total': len(episodes),
        'current_index': 0,
        'current_title': '',
        'progress_percent': 0,
        'status': 'starting',
        'results': [],
        'done': False
    }
    
    # Spawn background thread for downloading
    thread = threading.Thread(target=download_task, args=(session_id, podcast_title, episodes))
    thread.daemon = True
    thread.start()
    
    return jsonify({
        "session_id": session_id
    })

@app.route('/api/download_progress')
def download_progress():
    """SSE endpoint returning real-time progress update stream."""
    session_id = request.args.get('session_id')
    if not session_id or session_id not in download_sessions:
        return jsonify({"error": "Invalid session ID."}), 404
        
    def event_stream():
        while True:
            session = download_sessions.get(session_id)
            if not session:
                break
                
            data = {
                'total': session['total'],
                'current_index': session['current_index'],
                'current_title': session['current_title'],
                'progress_percent': session['progress_percent'],
                'status': session['status'],
                'done': session['done']
            }
            
            if session['done']:
                # Send the final results and break loop
                data['results'] = session['results']
                yield f"data: {json.dumps(data)}\n\n"
                break
                
            yield f"data: {json.dumps(data)}\n\n"
            time.sleep(0.5)
            
    return Response(event_stream(), mimetype="text/event-stream")

if __name__ == "__main__":
    # threaded=True supports concurrent requests for the SSE stream
    app.run(host='0.0.0.0', port=5000, threaded=True, debug=True)
