import os
import re
import requests

def sanitize_path_component(name):
    """Sanitize directory or filename component, replacing special characters with underscores."""
    # Replace any character that is not alphanumeric (including Chinese/Unicode), dash, or dot with underscore
    cleaned = re.sub(r'[^\w\-\.]', '_', name)
    # Collapse multiple underscores
    cleaned = re.sub(r'_+', '_', cleaned)
    return cleaned.strip('_')

def download_episode_web(url, podcast_title, episode_title, pub_date_str):
    """
    Downloads an episode from the given URL and saves it to:
    ~/podcasts/{podcast_title}/{YYYY-MM}/{YYYY-MM-DD_episode_title}.mp3
    Returns: (status, path) where status is 'completed' or 'skipped'.
    """
    home_podcasts = os.path.expanduser("~/podcasts")
    
    safe_podcast_title = sanitize_path_component(podcast_title)
    if not safe_podcast_title:
        safe_podcast_title = "Unknown_Podcast"
        
    # Extract YYYY-MM
    yyyy_mm = "Unknown-Date"
    if pub_date_str and len(pub_date_str) >= 7 and pub_date_str[4] == '-':
        yyyy_mm = pub_date_str[:7]
        
    target_dir = os.path.join(home_podcasts, safe_podcast_title, yyyy_mm)
    
    # Resolve file extension (default to mp3)
    ext = "mp3"
    try:
        url_path = url.split('?')[0].split('#')[0]
        _, url_ext = os.path.splitext(url_path)
        url_ext = url_ext.lstrip('.').lower()
        if url_ext and len(url_ext) <= 4:
            ext = url_ext
    except Exception:
        pass
        
    safe_episode_title = sanitize_path_component(episode_title)
    if not safe_episode_title:
        safe_episode_title = "Untitled_Episode"
        
    filename = f"{pub_date_str}_{safe_episode_title}.{ext}"
    dest_path = os.path.join(target_dir, filename)
    
    # Check if the file already exists
    if os.path.exists(dest_path):
        return 'skipped', dest_path
        
    # Create target directory
    os.makedirs(target_dir, exist_ok=True)
    
    temp_dest = dest_path + ".tmp"
    try:
        response = requests.get(url, stream=True, timeout=30)
        response.raise_for_status()
        
        # Download stream block-by-block
        with open(temp_dest, 'wb') as f:
            for chunk in response.iter_content(chunk_size=16384):
                if chunk:
                    f.write(chunk)
                    
        os.rename(temp_dest, dest_path)
        return 'completed', dest_path
        
    except Exception as e:
        if os.path.exists(temp_dest):
            try:
                os.remove(temp_dest)
            except Exception:
                pass
        raise e

def check_exists(podcast_title, episode_title, pub_date_str, url):
    """Checks if the episode has already been downloaded to the disk."""
    home_podcasts = os.path.expanduser("~/podcasts")
    
    safe_podcast_title = sanitize_path_component(podcast_title)
    if not safe_podcast_title:
        safe_podcast_title = "Unknown_Podcast"
        
    yyyy_mm = "Unknown-Date"
    if pub_date_str and len(pub_date_str) >= 7 and pub_date_str[4] == '-':
        yyyy_mm = pub_date_str[:7]
        
    target_dir = os.path.join(home_podcasts, safe_podcast_title, yyyy_mm)
    
    ext = "mp3"
    try:
        url_path = url.split('?')[0].split('#')[0]
        _, url_ext = os.path.splitext(url_path)
        url_ext = url_ext.lstrip('.').lower()
        if url_ext and len(url_ext) <= 4:
            ext = url_ext
    except Exception:
        pass
        
    safe_episode_title = sanitize_path_component(episode_title)
    if not safe_episode_title:
        safe_episode_title = "Untitled_Episode"
        
    filename = f"{pub_date_str}_{safe_episode_title}.{ext}"
    dest_path = os.path.join(target_dir, filename)
    
    return os.path.exists(dest_path)
