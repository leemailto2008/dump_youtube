#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
File: /Users/yiching/repo06/wrk_antigravity/DownloadYT/app.py
Description: FastAPI 後端服務，支援 YouTube 下載的即時日誌串流 (SSE) 與閒置 10 分鐘自動關閉功能。
"""

import os
import shutil
import signal
import subprocess
import sys
from contextlib import asynccontextmanager
import threading
import time
from fastapi import FastAPI, Query
from fastapi.responses import StreamingResponse, FileResponse

# FastAPI 實例會在下方定義 lifespan 後初始化

# 閒置關閉機制 (Idle Shutdown Mechanism)
last_activity_time = time.time()
active_downloads = 0
lock = threading.Lock()

def update_activity() -> None:
    """更新最後活動時間"""
    global last_activity_time
    with lock:
        last_activity_time = time.time()

def increment_active() -> None:
    """增加當前下載中的任務計數"""
    global active_downloads, last_activity_time
    with lock:
        active_downloads += 1
        last_activity_time = time.time()

def decrement_active() -> None:
    """減少當前下載中的任務計數"""
    global active_downloads, last_activity_time
    with lock:
        active_downloads = max(0, active_downloads - 1)
        last_activity_time = time.time()

def check_idle_timeout() -> None:
    """背景監控執行緒：若閒置超過 10 分鐘且無進行中的下載，自動結束伺服器"""
    IDLE_TIMEOUT = 600  # 10 分鐘 (600 秒)
    while True:
        time.sleep(10)
        with lock:
            if active_downloads == 0:
                elapsed = time.time() - last_activity_time
                if elapsed >= IDLE_TIMEOUT:
                    print(f"\n⏳ [系統提示] 系統已閒置超過 {IDLE_TIMEOUT // 60} 分鐘。正在自動關閉服務以釋放 Port 8000...")
                    # 發送 SIGINT 信號給自己，讓 uvicorn 釋放連接埠並優雅結束
                    os.kill(os.getpid(), signal.SIGINT)
                    break

@asynccontextmanager
async def lifespan(app: FastAPI):
    # 啟動背景閒置監控
    threading.Thread(target=check_idle_timeout, daemon=True).start()
    yield

app = FastAPI(title="YouTube MP3 Downloader API", lifespan=lifespan)

# 服務前端網頁
@app.get("/")
def read_index():
    update_activity()
    index_path = os.path.join(os.path.dirname(__file__), "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return {"error": "index.html not found"}

# 即時下載串流端點
@app.get("/api/download")
def download_stream(url: str = Query(...), download_playlist: bool = Query(False)):
    def event_generator():
        increment_active()
        try:
            # 基本的 yt-dlp 指令
            cmd = [
                sys.executable, "-m", "yt_dlp",
                "--newline",             # 讓進度條以新行輸出，便於即時讀取
                "-o", "%(title)s.%(ext)s"  # 儲存格式
            ]
            
            # 處理播放清單選項
            if not download_playlist:
                cmd.append("--no-playlist")
                
            # 檢查是否安裝 ffmpeg 並加入轉檔設定
            has_ffmpeg = bool(shutil.which("ffmpeg"))
            if has_ffmpeg:
                cmd.extend([
                    "-x", 
                    "--audio-format", "mp3", 
                    "--audio-quality", "0"
                ])
            else:
                yield "data: 💡 [系統提示] 偵測到系統未安裝 ffmpeg，下載後將保留原始音訊格式 (如 .m4a 或 .webm)。\n\n"
                
            cmd.append(url)
            
            yield "data: 🚀 正在初始化下載任務...\n\n"
            
            # 設定環境變數以確保 Python 輸出不被緩衝 (Unbuffered)
            env = os.environ.copy()
            env["PYTHONUNBUFFERED"] = "1"
            
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
                env=env
            )
            
            # 讀取子程序的輸出並推送給前端
            for line in iter(process.stdout.readline, ''):
                clean_line = line.strip("\r\n")
                if clean_line:
                    yield f"data: {clean_line}\n\n"
            
            process.stdout.close()
            return_code = process.wait()
            
            if return_code == 0:
                yield "data: 🎉 下載與轉檔完全成功！任務結束。\n\n"
            else:
                yield f"data: ✗ 任務執行失敗，結束代碼 (Exit Code): {return_code}\n\n"
                
        except Exception as e:
            yield f"data: ✗ 執行期間發生錯誤: {str(e)}\n\n"
        finally:
            # 無論下載成功、失敗或使用者中斷連線，皆減少計數
            decrement_active()
            
    return StreamingResponse(event_generator(), media_type="text/event-stream")

if __name__ == "__main__":
    import uvicorn
    print("🚀 YouTube MP3 下載器 Web UI 啟動中...")
    print("👉 請使用瀏覽器開啟 http://127.0.0.1:8000")
    print("⏳ 提示: 系統偵測到 10 分鐘無任何活動時，將會自動關閉並釋放連接埠。")
    # reload=False 以免多重行程影響自動關閉與 Port 釋放
    uvicorn.run(app, host="127.0.0.1", port=8000)
