#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
File: /Users/yiching/repo06/wrk_antigravity/DownloadYT/app.py
Description: FastAPI 後端服務，支援 YouTube 下載的即時日誌串流 (SSE) 與閒置 10 分鐘自動關閉功能。
"""

import os
import queue
import shutil
import signal
import subprocess
import sys
from contextlib import asynccontextmanager
import threading
import time
import psutil
from fastapi import FastAPI, Query
from fastapi.responses import StreamingResponse, FileResponse

# FastAPI 實例會在下方定義 lifespan 後初始化

# 閒置關閉機制 (Idle Shutdown Mechanism)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DOWNLOADS_DIR = os.path.join(BASE_DIR, "downloads")
os.makedirs(DOWNLOADS_DIR, exist_ok=True)

last_activity_time = time.time()
active_downloads = 0
lock = threading.RLock()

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

class DownloadTask:
    def __init__(self, url: str, playlist: bool, download_video: bool = False, download_subtitles: bool = False):
        self.url = url
        self.playlist = playlist
        self.download_video = download_video
        self.download_subtitles = download_subtitles
        self.process = None
        self.logs = []
        self.status = "running"  # "running", "success", "failed", "cancelled"
        self.listeners = []      # 儲存活躍的 queue.Queue 實例
        self.lock = threading.RLock()
        self.thread = None

    def start(self) -> None:
        output_template = os.path.join(DOWNLOADS_DIR, "%(title)s.%(ext)s")
        cmd = [
            sys.executable, "-m", "yt_dlp",
            "--newline",
            "--ignore-errors",
            "-o", output_template
        ]

        ffmpeg_exe = get_ffmpeg_path()
        if ffmpeg_exe:
            cmd.extend(["--ffmpeg-location", ffmpeg_exe])

        if not self.playlist:
            cmd.append("--no-playlist")
            
        if self.download_video:
            self.logs.append("data: 🎬 [模式] 正在啟動高畫質完整影片下載 (含視訊與聲音，MP4)...\n\n")
            if ffmpeg_exe:
                cmd.extend(["-f", "bestvideo+bestaudio/best", "--merge-output-format", "mp4"])
            else:
                cmd.extend(["-f", "best"])
        else:
            self.logs.append("data: 🎵 [模式] 正在啟動純音訊下載 (MP3)...\n\n")
            if ffmpeg_exe:
                cmd.extend(["-f", "bestaudio/best", "-x", "--audio-format", "mp3", "--audio-quality", "0"])
            else:
                self.logs.append("data: 💡 [系統提示] 偵測到系統未安裝 ffmpeg，下載後將保留原始音訊格式 (如 .m4a 或 .webm)。\n\n")
                cmd.extend(["-f", "bestaudio/best"])

        if self.download_subtitles:
            self.logs.append("data: 📝 [選項] 已啟用字幕下載 (繁中/英文/自動生成字幕)...\n\n")
            cmd.extend([
                "--write-subs",
                "--write-auto-subs",
                "--sub-langs", "zh-Hant,zh-TW,zh,en,all",
                "--sub-format", "srt/vtt/best"
            ])
            if self.download_video and ffmpeg_exe:
                cmd.append("--embed-subs")
            
        cmd.append(self.url)
        self.logs.append("data: 🚀 正在初始化下載任務...\n\n")
        self.logs.append(f"data: 📁 下載存放目錄: {DOWNLOADS_DIR}\n\n")
        
        env = os.environ.copy()
        env["PYTHONUNBUFFERED"] = "1"
        
        popen_kwargs = {
            "stdout": subprocess.PIPE,
            "stderr": subprocess.STDOUT,
            "text": True,
            "bufsize": 1,
            "env": env,
        }
        # 跨平台進程群組設定 (Windows vs POSIX)
        if sys.platform == "win32":
            popen_kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
        else:
            popen_kwargs["preexec_fn"] = os.setsid
        
        try:
            self.process = subprocess.Popen(cmd, **popen_kwargs)
            self.thread = threading.Thread(target=self._read_output, daemon=True)
            self.thread.start()
        except Exception as e:
            self.status = "failed"
            self.add_log(f"✗ 執行期間發生錯誤: {str(e)}")

    def _read_output(self) -> None:
        # 逐行讀取 stdout
        for line in iter(self.process.stdout.readline, ''):
            clean_line = line.strip("\r\n")
            if clean_line:
                self.add_log(clean_line)
                
        self.process.stdout.close()
        return_code = self.process.wait()
        
        with self.lock:
            if self.status == "running":
                is_playlist_finished = any("Finished downloading playlist" in l for l in self.logs)
                if return_code == 0 or is_playlist_finished:
                    self.status = "success"
                    self.add_log("🎉 下載與轉檔已全數完成！任務結束。")
                else:
                    self.status = "failed"
                    self.add_log(f"✗ 任務執行結束，結束代碼 (Exit Code): {return_code}")
                # 發送明確的結束信號
                self.add_log("[DONE]")
            
            # 發送結束訊號 (None) 給所有聽眾
            for q in list(self.listeners):
                try:
                    q.put(None)
                except Exception:
                    pass

    def add_log(self, raw_line: str) -> None:
        # 格式化為 SSE 格式
        sse_line = f"data: {raw_line}\n\n"
        with self.lock:
            self.logs.append(sse_line)
            # 更新活動時間，防止背景下載時被關閉
            update_activity()
            for q in list(self.listeners):
                try:
                    q.put(sse_line)
                except Exception:
                    pass

    def add_listener(self) -> queue.Queue:
        q = queue.Queue()
        with self.lock:
            # 1. 先把歷史日誌送入新 queue，使其能接續顯示
            for log in self.logs:
                q.put(log)
            # 2. 如果任務已結束，直接發送結束訊號
            if self.status != "running":
                q.put(None)
            else:
                self.listeners.append(q)
        return q

    def remove_listener(self, q: queue.Queue) -> None:
        with self.lock:
            if q in self.listeners:
                self.listeners.remove(q)

    def cancel(self) -> None:
        with self.lock:
            if self.status == "running":
                self.status = "cancelled"
                self.add_log("🛑 使用者手動中止了下載任務。")
                if self.process and self.process.poll() is None:
                    try:
                        pid = self.process.pid
                        print(f"⚠️ [系統提示] 收到取消請求，正在終止下載進程樹 (PID: {pid})...")
                        # 1. 透過 psutil 遞迴終止整顆進程樹 (Process Tree)
                        try:
                            parent = psutil.Process(pid)
                            for child in parent.children(recursive=True):
                                try:
                                    child.kill()
                                except (psutil.NoSuchProcess, psutil.AccessDenied):
                                    pass
                            parent.kill()
                        except (psutil.NoSuchProcess, psutil.AccessDenied):
                            pass

                        # 2. 額外系統層級指令防護 (Windows: taskkill /F /T, POSIX: killpg)
                        if sys.platform == "win32":
                            subprocess.run(
                                ["taskkill", "/F", "/T", "/PID", str(pid)],
                                stdout=subprocess.DEVNULL,
                                stderr=subprocess.DEVNULL
                            )
                        else:
                            try:
                                pgid = os.getpgid(pid)
                                os.killpg(pgid, signal.SIGKILL)
                            except Exception:
                                pass
                        self.process.wait(timeout=2)
                    except Exception as e:
                        print(f"⚠️ [系統提示] 終止進程時發生錯誤: {str(e)}")
                # 廣播結束訊號
                for q in list(self.listeners):
                    try:
                        q.put(None)
                    except Exception:
                        pass

current_task = None
current_task_lock = threading.RLock()

def is_any_task_running() -> bool:
    global current_task
    if current_task and current_task.status == "running":
        return True
    return False

def cleanup_orphan_processes() -> dict:
    """搜尋所有可能是之前啟動或殘留的 yt-dlp / ffmpeg 下載進程，並透過系統層級指令強制清理進程樹"""
    global current_task, active_downloads
    current_pid = os.getpid()
    killed_pids = []

    # 1. 終止當前任務
    with current_task_lock:
        if current_task and current_task.status == "running":
            current_task.cancel()
        current_task = None
    
    with lock:
        active_downloads = 0
        last_activity_time = time.time()

    # 2. 搜索整個系統中的殘留下載與轉檔進程樹 (Process Tree)
    for proc in psutil.process_iter(['pid', 'name']):
        try:
            pid = proc.info['pid']
            if pid == current_pid:
                continue
            name = (proc.info['name'] or '').lower()
            # 快速過濾：只有名稱含關鍵詞的進程才進一步檢查 cmdline
            if not any(k in name for k in ('python', 'yt-dlp', 'ffmpeg')):
                continue

            try:
                cmdline = ' '.join(proc.cmdline() or []).lower()
            except (psutil.AccessDenied, psutil.NoSuchProcess):
                cmdline = ''

            is_match = False
            # 判斷是否為 yt-dlp 相關進程 (包含 python -m yt_dlp 或 yt-dlp.exe)
            if 'yt_dlp' in cmdline or 'yt-dlp' in name:
                is_match = True
            # 判斷是否為 ffmpeg 轉檔進程
            elif 'ffmpeg' in name or 'ffmpeg' in cmdline:
                is_match = True

            if is_match:
                try:
                    p = psutil.Process(pid)
                    # 遞迴強制終止所有子進程樹 (Child Processes)
                    for child in p.children(recursive=True):
                        try:
                            child.kill()
                        except (psutil.NoSuchProcess, psutil.AccessDenied):
                            pass
                    p.kill()

                    # Windows 系統層級指令雙重保險 (taskkill /F /T)
                    if sys.platform == "win32":
                        subprocess.run(
                            ["taskkill", "/F", "/T", "/PID", str(pid)],
                            stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL
                        )
                    killed_pids.append(pid)
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    pass
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            continue

    msg = f"已成功終止 {len(killed_pids)} 個殘留下載與轉檔進程樹！" if killed_pids else "系統目前無任何殘留或卡住的下載進程。"
    return {
        "status": "success",
        "killed_count": len(killed_pids),
        "killed_pids": killed_pids,
        "message": msg
    }

def check_idle_timeout() -> None:
    """背景監控執行緒：若閒置超過 10 分鐘且無活躍連線及背景下載，自動結束伺服器"""
    IDLE_TIMEOUT = 600  # 10 分鐘 (600 秒)
    while True:
        time.sleep(10)
        with lock:
            if active_downloads == 0 and not is_any_task_running():
                elapsed = time.time() - last_activity_time
                if elapsed >= IDLE_TIMEOUT:
                    print(f"\n⏳ [系統提示] 系統已閒置超過 {IDLE_TIMEOUT // 60} 分鐘且無背景下載。正在自動關閉服務...")
                    if sys.platform == "win32":
                        os.kill(os.getpid(), signal.SIGTERM)
                    else:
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

@app.get("/api/active-task")
def get_active_task():
    global current_task
    with current_task_lock:
        if current_task and current_task.status == "running":
            return {
                "active": True,
                "url": current_task.url,
                "playlist": current_task.playlist,
                "download_video": current_task.download_video,
                "download_subtitles": current_task.download_subtitles
            }
        return {"active": False}

@app.post("/api/cancel")
def cancel_task():
    global current_task
    with current_task_lock:
        if current_task and current_task.status == "running":
            current_task.cancel()
            return {"status": "cancelled"}
        return {"status": "no_active_task"}

@app.post("/api/cleanup-orphans")
def api_cleanup_orphans():
    """強制清理系統中殘留的下載任務進程樹"""
    update_activity()
    return cleanup_orphan_processes()

# 即時下載串流端點
@app.get("/api/download")
def download_stream(
    url: str = Query(...),
    download_playlist: bool = Query(False),
    download_video: bool = Query(False),
    download_subtitles: bool = Query(False)
):
    global current_task
    with current_task_lock:
        if current_task and current_task.status == "running":
            # 如果已有運行中的下載，且 URL 不同，拒絕請求並提示
            if current_task.url != url:
                def error_generator():
                    yield f"data: 💡 [系統提示] 目前已有下載任務正在進行中 ({current_task.url})。請先停止該任務或等待其完成。\n\n"
                return StreamingResponse(error_generator(), media_type="text/event-stream")
            task = current_task
        else:
            task = DownloadTask(
                url=url,
                playlist=download_playlist,
                download_video=download_video,
                download_subtitles=download_subtitles
            )
            task.start()
            current_task = task

    def event_generator():
        increment_active()
        q = task.add_listener()
        try:
            while True:
                try:
                    # 使用 1 秒的 timeout 以允許定期檢查連線是否中斷
                    log_line = q.get(timeout=1.0)
                    if log_line is None:
                        break
                    yield log_line
                except queue.Empty:
                    continue
        except Exception:
            # 捕捉前端中斷連線 (例如關閉視窗) 的異常
            pass
        finally:
            task.remove_listener(q)
            decrement_active()

    return StreamingResponse(event_generator(), media_type="text/event-stream")

if __name__ == "__main__":
    import uvicorn
    print("🚀 YouTube MP3 下載器 Web UI 啟動中...")
    print("👉 請使用瀏覽器開啟 http://127.0.0.1:8000")
    print("⏳ 提示: 系統偵測到 10 分鐘無 any 活動時，將會自動關閉並釋放連接埠。")
    # reload=False 以免多重行程影響自動關閉與 Port 釋放
    uvicorn.run(app, host="127.0.0.1", port=8000)
