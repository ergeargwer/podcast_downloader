import re
import requests
import feedparser
from datetime import datetime

def get_rss_from_apple_podcast(url):
    """
    Extract Apple Podcast ID from URL and lookup its RSS Feed URL
    via the iTunes Lookup API. Supports country parameter if present.
    """
    match = re.search(r'id(\d+)', url)
    if not match:
        raise ValueError("Cannot find Apple Podcast ID in the URL. Ensure it follows format: .../idXXXXXXXXXX")
    
    podcast_id = match.group(1)
    
    # Try parsing country code if available, e.g., podcasts.apple.com/tw/podcast/...
    country = None
    country_match = re.search(r'podcasts\.apple\.com/([^/]+)/podcast', url)
    if country_match:
        country = country_match.group(1)
        
    lookup_url = f"https://itunes.apple.com/lookup?id={podcast_id}&entity=podcast"
    if country:
        lookup_url += f"&country={country}"
        
    response = requests.get(lookup_url, timeout=15)
    response.raise_for_status()
    data = response.json()
    
    # If no results with country, try without country parameter
    if not data.get("results") and country:
        fallback_url = f"https://itunes.apple.com/lookup?id={podcast_id}&entity=podcast"
        response = requests.get(fallback_url, timeout=15)
        response.raise_for_status()
        data = response.json()
        
    if not data.get("results"):
        raise ValueError(f"No results found for Apple Podcast ID {podcast_id}.")
    
    feed_url = data["results"][0].get("feedUrl")
    if not feed_url:
        raise ValueError(f"No feed URL found for Apple Podcast ID {podcast_id}.")
        
    return feed_url

def format_duration(duration_str):
    """Format duration string into HH:MM:SS or MM:SS if it is a raw number of seconds."""
    if not duration_str:
        return 'Unknown'
    duration_str = duration_str.strip()
    if duration_str.isdigit():
        try:
            total_seconds = int(duration_str)
            hours = total_seconds // 3600
            minutes = (total_seconds % 3600) // 60
            seconds = total_seconds % 60
            if hours > 0:
                return f"{hours:02d}:{minutes:02d}:{seconds:02d}"
            else:
                return f"{minutes:02d}:{seconds:02d}"
        except ValueError:
            pass
    return duration_str

def parse_rss_feed(feed_url):
    """
    Fetch and parse the podcast RSS feed URL.
    Returns (podcast_title, episodes_list).
    """
    response = requests.get(feed_url, timeout=15)
    response.raise_for_status()
    
    feed = feedparser.parse(response.content)
    
    if feed.bozo and not feed.entries:
        raise ValueError(f"Failed to parse RSS XML: {feed.bozo_exception}")
        
    podcast_title = feed.feed.get('title', 'Unknown Podcast')
    
    episodes = []
    for entry in feed.entries:
        title = entry.get('title', 'Untitled Episode')
        
        # Parse date
        pub_date = None
        pub_date_formatted = "Unknown Date"
        if 'published_parsed' in entry and entry.published_parsed:
            t = entry.published_parsed
            pub_date = datetime(t.tm_year, t.tm_mon, t.tm_mday).date()
            pub_date_formatted = pub_date.strftime('%Y-%m-%d')
            
        # Parse enclosure URL
        enclosure_url = ''
        if 'enclosures' in entry and entry.enclosures:
            enclosure_url = entry.enclosures[0].get('url', '')
            
        # Parse duration
        duration_raw = entry.get('itunes_duration', '')
        duration = format_duration(duration_raw)
        
        episodes.append({
            'title': title,
            'pub_date': pub_date,
            'pub_date_str': pub_date_formatted,
            'enclosure_url': enclosure_url,
            'duration': duration
        })
        
    return podcast_title, episodes

def filter_episodes(episodes, start_date_str=None, end_date_str=None):
    """
    Filters episodes list by start_date_str and end_date_str (YYYY-MM-DD).
    """
    filtered = []
    
    start_date = None
    if start_date_str:
        try:
            start_date = datetime.strptime(start_date_str.strip(), "%Y-%m-%d").date()
        except ValueError:
            pass
            
    end_date = None
    if end_date_str:
        try:
            end_date = datetime.strptime(end_date_str.strip(), "%Y-%m-%d").date()
        except ValueError:
            pass
            
    for ep in episodes:
        ep_date = ep['pub_date']
        if ep_date is None:
            if start_date or end_date:
                continue
            filtered.append(ep)
            continue
            
        if start_date and ep_date < start_date:
            continue
        if end_date and ep_date > end_date:
            continue
            
        filtered.append(ep)
        
    return filtered
