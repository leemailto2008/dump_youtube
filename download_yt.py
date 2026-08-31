#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
File: /Users/yiching/repo06/wrk_antigravity/DownloadYT/download_yt.py
Description: 整合型 YouTube 音訊下載與轉檔工具，使用 yt-dlp 庫以獲得最佳的穩定性與效能。
"""

import os
import shutil
import sys
import yt_dlp

def get_ffmpeg_path() -> str | None:
    """自動偵測系統中的 ffmpeg，若無則調用 imageio-ffmpeg 內建執行檔"""
    path = shutil.which("ffmpeg")
    if path:
        return path
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None

def main() -> None:
    # 支援從命令列參數傳入網址
    if len(sys.argv) > 1:
        url = sys.argv[1]
    else:
        url = input("請輸入 YouTube 影片或播放清單網址 (URL): ").strip()
        
    if not url:
        print("✗ 網址不得為空。")
        sys.exit(1)
        
    # 建立並指定下載目錄
    base_dir = os.path.dirname(os.path.abspath(__file__))
    downloads_dir = os.path.join(base_dir, "downloads")
    os.makedirs(downloads_dir, exist_ok=True)

    # 設定下載參數
    ydl_opts = {
        'format': 'bestaudio/best',
        # 下載至 downloads 目錄，檔名格式為 "標題.副檔名"
        'outtmpl': os.path.join(downloads_dir, '%(title)s.%(ext)s'),
        # 忽略下載錯誤，繼續下載播放清單中的其他影片
        'ignoreerrors': True,
        # 顯示下載與轉檔的進度
        'quiet': False,
        'no_warnings': False,
    }
    
    ffmpeg_exe = get_ffmpeg_path()
    if ffmpeg_exe:
        ydl_opts['ffmpeg_location'] = ffmpeg_exe

    # 檢查是否同時包含單一影片與播放清單 (例如 watch?v=xxx&list=yyy)
    if "list=" in url and ("v=" in url or "watch" in url):
        print("\n💡 提示: 偵測到網址同時包含單一影片與播放清單 (Playlist)。")
        choice = input("請問要下載「整個播放清單」嗎？(y/N): ").strip().lower()
        if choice != 'y':
            ydl_opts['noplaylist'] = True
            print("➡️ 將只下載單一影片。")
        else:
            print("➡️ 將下載整個播放清單。")
            
    # 檢查 ffmpeg 是否可用
    if ffmpeg_exe:
        ydl_opts['postprocessors'] = [{
            'key': 'FFmpegExtractAudio',
            'preferredcodec': 'mp3',
            'preferredquality': '0',  # 0 代表最佳音質
        }]
    else:
        print("\n💡 [提示] 系統未安裝 ffmpeg，下載後將保留原始音訊格式 (如 .m4a 或 .webm)。")
        
    print("\n⬇️ 開始下載與轉檔...")
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])
        print("\n🎉 處理完成！")
    except Exception as e:
        print(f"\n✗ 處理失敗: {e}")

if __name__ == "__main__":
    main()
