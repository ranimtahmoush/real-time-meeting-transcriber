# 🎙 Real-Time Meeting Transcriber

A real-time speech-to-text system for meetings using **Whisper**, **Flask**, and a **live subtitle overlay UI**.

## 🚀 Features
- Real-time microphone transcription
- Speaker-labeled transcript segments
- Live floating subtitles on screen
- Flask-based streaming backend
- Automatic transcript export (TXT & JSONL)

## 🧠 Tech Stack
- Python
- Whisper (faster-whisper)
- Flask
- Tkinter
- NumPy, SoundDevice

## 🖥 System Architecture
1. Audio is captured from the microphone
2. Whisper transcribes speech in real time
3. Transcripts are sent to a Flask server
4. Subtitle UI polls the server and displays live captions

## ▶ How to Run

### 1️⃣ Start the server
```bash
python rt_meeting_server.py
```
### 2️⃣ Start a transcription client
```bash
python rt_client_transcriber.py
```
### 3️⃣ Start subtitle overlay
```bash
python subtitle_overlay_client.py
```


