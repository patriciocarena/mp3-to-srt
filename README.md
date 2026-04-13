# 🎵 MP3 → SRT

A simple, beautiful local web app that converts audio/video files into `.srt` subtitle files.  
Runs 100% on your Mac — no ffmpeg, no API keys, no internet required.

![Python](https://img.shields.io/badge/Python-3.9+-blue) ![macOS](https://img.shields.io/badge/macOS-native-silver) ![Flask](https://img.shields.io/badge/Flask-lightweight-green)

---

## Features

- 🎧 Supports `.mp3`, `.m4a`, `.aac`, `.wav`, `.mp4`, `.mov`, `.mkv`
- 🖱 Drag & drop interface
- ✏️ Custom output filename
- ⚡ Normal or Maximum subtitle density
- 🌍 Auto language detection
- 🔒 Fully offline — nothing leaves your machine

## Requirements

- macOS (uses native `avconvert` + `afconvert`)
- Python 3.9+
- `faster-whisper` and `flask`

## Installation

```bash
pip3 install flask faster-whisper
```

## Usage

```bash
python3 app.py
```

Then open **http://localhost:5123** in your browser.

## How it works

1. `avconvert` extracts audio from video files (macOS native)
2. `afconvert` converts to 16kHz mono WAV (macOS native)
3. `faster-whisper` (small model) transcribes with word-level timestamps
4. Subtitles are grouped into short natural phrases and exported as `.srt`

## Project structure

```
mp3-to-srt-app/
├── app.py          # Flask backend + transcription pipeline
├── templates/
│   └── index.html  # Frontend UI
└── uploads/        # Temporary file storage (auto-created)
```

---

Built with ❤️ using [faster-whisper](https://github.com/SYSTRAN/faster-whisper)
