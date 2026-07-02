import os
import sys

# Append downloader directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import podcast_rss
import downloader

def run_test():
    url = "https://m.cdn.firstory.me/track/cmibopzhz01mo01yb7qdgfhem/cmol6bu1g061t01xrc0v28qs8/https%3A%2F%2Ffile.cdn.firstory.me%2FRecord%2Fcmibopzhz01mo01yb7qdgfhem%2Fcmol6bu1g061u01xra1lc7y7i.mp3?v=1780135372613"
    podcast_title = "時事英文 English News"
    ep_title = "N10 精華總結: Oil 無所不在的石油"
    ep_date = "2026-04-30"
    
    print("=== Downloader Verification Test ===")
    success = downloader.download_episode(url, podcast_title, ep_title, ep_date, "[Test] ")
    
    if success:
        print("Test passed successfully.")
    else:
        print("Test failed.")

if __name__ == "__main__":
    run_test()
