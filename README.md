# Podcast MP3 下載工具 (Web UI 版)

這是一個專為 Raspberry Pi 5 等 Linux 環境設計的 Podcast MP3 串流下載與管理工具。透過簡潔的單頁 Web 介面 (SPA)，使用者可以輸入 Apple Podcasts 節目網址，篩選日期區間並挑選單集後，自動串流下載 MP3，並按節目名稱與年份月份分類存放至本機。

## 專案目標與特色

- **單頁 Web UI**: 純原生 JavaScript/CSS 實作，介面簡單直覺，無任何外部 CDN 依賴。
- **即時下載進度**: 使用後端 SSE (Server-Sent Events) 技術，即時在網頁端推送下載狀態與進度條百分比。
- **自動分類存檔**: 下載後的檔案會自動按 `~/podcasts/{節目名稱}/{YYYY-MM}/{YYYY-MM-DD_單集標題}.mp3` 路徑存放。
- **安全檔名規則**: 自動移除或替換檔名中的特殊字元（如空白、斜線、問號等）為底線，同時完整保留繁體中文。
- **輕量且高效**: 無需資料庫或複雜的登入系統，直接透過 API 進行輕量化下載管理。

## 執行環境

- 硬體需求：Raspberry Pi 5 (或其他支援 Python 3 的 Linux/macOS 系統)
- 作業系統：Raspberry Pi OS (Linux ARM64) 或通用 Linux
- Python 版本：3.9+

## 檔案結構

- `app.py`: Flask 主程式，包含主要的 Web API 路由設計與 SSE 下載進度推送邏輯。
- `podcast_rss.py`: 解析 Apple Podcasts URL（透過 iTunes Search API 取得 RSS）與利用 feedparser 解析 RSS Feed，支援日期區間過濾。
- `downloader.py`: 處理目錄建立、檔名安全化、以及 MP3 串流下載寫入。
- `templates/index.html`: 前端單頁應用網頁介面。
- `requirements.txt`: 專案依賴庫列表（flask、feedparser、requests）。
- `setup.sh`: 專案環境初始化與自動安裝套件指令稿。

## 安裝與啟動說明

### 1. 執行安裝腳本
使用隨附的 `setup.sh` 來建立所需的本機資料夾結構，並自動安裝 Python 相依套件：
```bash
chmod +x setup.sh
./setup.sh
```

### 2. 啟動 Web 服務
執行 Flask 後端主程式：
```bash
python3 app.py
```

### 3. 開啟網頁介面
開啟您的瀏覽器並前往以下網址開始使用：
```
http://localhost:5000
```

## 下載存放路徑

下載完成後的 MP3 檔案將存放於：
```
/home/sweet/podcasts/{節目名稱}/{YYYY-MM}/{YYYY-MM-DD_單集標題}.mp3
```
- 若下載時檔案已存在，系統會自動跳過並於結果顯示「已存在略過」，避免重複下載佔用空間。
