import os
import sys
import podcast_rss
import downloader

def parse_selection(selection_str, max_index):
    """
    Parses selections like '1,3,5', '1-5', '1,3-5', or 'all' and returns a sorted list of 0-based indices.
    """
    selection_str = selection_str.strip().lower()
    if selection_str == 'all':
        return list(range(max_index))
        
    indices = set()
    parts = selection_str.split(',')
    for part in parts:
        part = part.strip()
        if not part:
            continue
        if '-' in part:
            sub_parts = part.split('-')
            if len(sub_parts) == 2:
                try:
                    start = int(sub_parts[0].strip())
                    end = int(sub_parts[1].strip())
                    if start > end:
                        start, end = end, start
                    for idx in range(start, end + 1):
                        if 1 <= idx <= max_index:
                            indices.add(idx - 1)
                except ValueError:
                    pass
        else:
            try:
                idx = int(part)
                if 1 <= idx <= max_index:
                    indices.add(idx - 1)
            except ValueError:
                pass
    return sorted(list(indices))

def main():
    print("Podcast MP3 下載工具")
    print("====================")
    
    url = input("請輸入 Apple Podcasts URL:\n> ").strip()
    if not url:
        print("錯誤：URL不能為空。")
        sys.exit(1)
        
    print("\n取得 RSS Feed 中...")
    try:
        feed_url = podcast_rss.get_rss_from_apple_podcast(url)
        podcast_title, episodes = podcast_rss.parse_rss_feed(feed_url)
        print(f"節目名稱：{podcast_title}")
        print(f"共找到 {len(episodes)} 集")
    except Exception as e:
        print(f"錯誤：解析 RSS Feed 失敗: {str(e)}", file=sys.stderr)
        sys.exit(1)
        
    if not episodes:
        print("未找到任何單集。")
        sys.exit(0)
        
    # Date filtering
    print("")
    start_date_str = input("開始日期 (YYYY-MM-DD，留空略過): ").strip()
    end_date_str = input("結束日期 (YYYY-MM-DD，留空略過): ").strip()
    
    filtered_episodes = podcast_rss.filter_episodes(episodes, start_date_str, end_date_str)
    
    if not filtered_episodes:
        print("符合日期篩選條件的單集數量為 0。")
        sys.exit(0)
        
    print(f"\n符合條件的單集（共 {len(filtered_episodes)} 集）：")
    for i, ep in enumerate(filtered_episodes, 1):
        print(f" {i:>2}. {ep['pub_date_str']}  {ep['title']}  [{ep['duration']}]")
        
    # Selection
    while True:
        selection_input = input("\n請選擇單集編號（如 1,3 或 1-3 或 all）:\n> ").strip()
        if not selection_input:
            print("錯誤：選擇不能為空。")
            continue
        selected_indices = parse_selection(selection_input, len(filtered_episodes))
        if not selected_indices:
            print("錯誤：無效的選擇，請重新輸入。")
            continue
        break
        
    total_selected = len(selected_indices)
    success_count = 0
    
    # Process download loop
    for seq_num, idx in enumerate(selected_indices, 1):
        episode = filtered_episodes[idx]
        ep_title = episode['title']
        ep_date = episode['pub_date_str']
        ep_url = episode['enclosure_url']
        
        seq_info = f"[{seq_num}/{total_selected}] "
        
        if not ep_url:
            print(f"{seq_info}跳過：該單集無有效的音訊下載連結。")
            continue
            
        try:
            success = downloader.download_episode(ep_url, podcast_title, ep_title, ep_date, seq_info)
            if success:
                success_count += 1
        except Exception as e:
            print(f"{seq_info}下載失敗：{str(e)}", file=sys.stderr)
            
    print(f"\n全部完成，共下載 {success_count} 集。")

if __name__ == "__main__":
    main()
