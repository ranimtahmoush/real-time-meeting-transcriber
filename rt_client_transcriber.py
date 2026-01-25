# rt_client_transcriber.py

import queue
import threading
import time

import numpy as np
import sounddevice as sd
import requests
from faster_whisper import WhisperModel

# Audio config
AUDIO_DEVICE = None      # None = default microphone
SAMPLE_RATE = 16000
BLOCK_DURATION = 1.0     # seconds per chunk


def run_client(speaker_name: str, server_url: str):
    """
    Real-time transcriber for one participant.

    - Listens to mic
    - Runs Whisper on small chunks
    - Sends {speaker, text, ts} to server
    """
    audio_queue = queue.Queue()
    last_text = ""

    # Normalize server URL (we send to /ingest)
    ingest_url = server_url.rstrip("/") + "/ingest"

    def audio_callback(indata, frames, time_info, status):
        if status:
            print("[audio status]", status)
        audio_queue.put(indata.copy())

    def transcriber_loop():
        nonlocal last_text

        print("[Client] Loading Whisper model (small)…")
        model = WhisperModel("small", device="cpu", compute_type="int8")
        print("[Client] Model loaded.")

        buffer = b""

        while True:
            data = audio_queue.get()
            buffer += data.tobytes()

            # when we have ~BLOCK_DURATION seconds of audio, transcribe
            if len(buffer) >= int(SAMPLE_RATE * BLOCK_DURATION * 2):  # 16-bit → *2 bytes
                audio = np.frombuffer(buffer, dtype="int16").astype("float32") / 32768.0
                buffer = b""

                # simple energy VAD: skip silence
                energy = np.mean(audio ** 2)
                if energy < 1e-4:
                    continue

                segments, _ = model.transcribe(
                    audio,
                    language="en",
                    vad_filter=True,
                    vad_parameters=dict(min_silence_duration_ms=300),
                )

                text = " ".join(seg.text for seg in segments).strip()
                if text and text != last_text:
                    last_text = text
                    ts = time.time()
                    print(f"[{speaker_name}] {text}")

                    payload = {
                        "speaker": speaker_name,
                        "text": text,
                        "ts": ts,
                    }

                    try:
                        requests.post(ingest_url, json=payload, timeout=1.0)
                    except Exception as e:
                        print(f"[WARN] Failed to send to server: {e}")

    # Start transcriber thread
    threading.Thread(target=transcriber_loop, daemon=True).start()

    # Start microphone stream (blocks)
    with sd.InputStream(
        samplerate=SAMPLE_RATE,
        channels=1,
        dtype="int16",
        callback=audio_callback,
        device=AUDIO_DEVICE,
    ):
        print("🎙  Mic stream running. Press Ctrl+C to stop.")
        while True:
            sd.sleep(1000)


def main():
    print("=== Real-time Client Transcriber ===")
    speaker_name = input("Your name (e.g. Andrew): ").strip() or "Unknown"

    default_server = "http://127.0.0.1:8000"
    server_url = input(f"Server base URL [default {default_server}] : ").strip() or default_server

    print(f"[Client] Speaker: {speaker_name}")
    print(f"[Client] Sending to: {server_url.rstrip('/')}/ingest")
    print("---------------------------------------------------------")

    run_client(speaker_name, server_url)


if __name__ == "__main__":
    main()