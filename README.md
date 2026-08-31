# 🎵 Modern YouTube MP3 Downloader & Converter

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.9%20%7C%203.10%20%7C%203.11-blue?style=for-the-badge&logo=python&logoColor=white" alt="Python Version" />
  <img src="https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI" />
  <img src="https://img.shields.io/badge/yt--dlp-FF0000?style=for-the-badge&logo=youtube&logoColor=white" alt="yt-dlp" />
  <img src="https://img.shields.io/badge/License-MIT-green?style=for-the-badge" alt="License" />
</p>

A sleek, lightweight, and modern YouTube audio downloader and converter. Features a gorgeous **Glassmorphism Web UI** and a **CLI tool**, combining ease-of-use with advanced features like real-time console log streaming and smart idle auto-shutdown.

一個極致現代感、輕量且高效的 YouTube 音訊下載與轉檔工具。同時提供精美的 **毛玻璃網頁介面 (Web UI)** 與 **命令列工具 (CLI)**，支援瀏覽器即時日誌串流與智慧閒置自動釋放機制。

---

## ✨ Features (核心特性)

* 🎨 **Stunning Web UI (極致美學網頁)**: Fully responsive card interface with premium glassmorphism panels, glowing input shadows, and smooth transition animations.
* 🖥️ **Live Terminal Console (即時日誌終端)**: A simulated UNIX console embedded in the browser. Watch `yt-dlp` download speeds, percentage, and `ffmpeg` conversions scroll in real-time using Server-Sent Events (SSE).
* 🛡️ **Robust Download Engine (強健下載引擎)**: Powered by `yt-dlp` to easily bypass YouTube's bot detection, ensuring high reliability and maximum download speeds.
* ⏱️ **Idle Auto-Shutdown (閒置自動關閉)**: Smart resource management. If the web server is idle for **10 minutes** with no active downloads, it automatically shuts down and releases Port `8000`.
* 🎵 **High-Quality MP3 Conversion (自動高品質轉檔)**: Seamlessly extracts audio and converts to `320kbps MP3` using `ffmpeg` (with safe fallback if ffmpeg is missing).
* 📚 **Smart Playlist Handling (播放清單偵測)**: Automatically detects playlist URLs and offers to download the entire playlist or just the single video.

---

## 🛠️ Requirements & Installation (安裝指引)

### 1. Prerequisites (系統依賴)
This project requires **`ffmpeg`** for MP3 conversion. Install it using your package manager:
本工具需要系統安裝 **`ffmpeg`** 進行轉檔。請依您的作業系統安裝：

* **macOS** (via [Homebrew](https://brew.sh)):
  ```bash
  brew install ffmpeg
  ```
* **Ubuntu/Debian**:
  ```bash
  sudo apt update && sudo apt install ffmpeg -y
  ```
* **Windows** (via [Chocolatey](https://chocolatey.org)):
  ```bash
  choco install ffmpeg
  ```

### 2. Setup (專案設定)
Clone the repository and install Python dependencies:
複製專案並安裝 Python 套件：

```bash
git clone https://github.com/leemailto2008/dump_youtube.git
cd dump_youtube
pip install -r requirements.txt
```

---

## 🚀 Quick Start (快速開始)

### Option A: Web UI Mode (網頁介面模式) - Recommended

Launch the FastAPI web server:
啟動 FastAPI 伺服器：

```bash
python app.py
```
Open your browser and navigate to:
開啟瀏覽器並造訪以下網址：
👉 [**http://127.0.0.1:8000**](http://127.0.0.1:8000)

Paste your YouTube URL, hit download, and enjoy the visual log stream!
貼上網址，點選下載，即可即時觀看進度！

> [!NOTE]
> The server will automatically close after 10 minutes of inactivity. Simply run `python app.py` to start it again.
> 伺服器在閒置 10 分鐘後會自動關閉並釋放 Port 8000，下次使用時重新執行 `python app.py` 即可。

---

### Option B: CLI Mode (命令列模式)

Run the script interactively:
以互動方式執行下載：
```bash
python download_yt.py
```
Or pass the URL directly as an argument:
或直接將網址作為參數傳入：
```bash
python download_yt.py "https://www.youtube.com/watch?v=xxxxxxxxxxx"
```

---

## 📁 Project Structure (專案結構)

```text
├── app.py           # FastAPI backend server with SSE & Idle Shutdown
├── index.html       # Web UI frontend (Glassmorphism & animations)
├── download_yt.py   # CLI-based unified downloader script
├── downloads/       # Audio downloads output folder
├── requirements.txt # Python dependencies
└── README.md        # This instruction manual
```

## 📄 License (授權條款)
Distributed under the MIT License. See `LICENSE` for more information.
本專案採用 MIT 授權條款。
