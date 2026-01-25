# rt_meeting_server.py

import json
import time
from datetime import datetime
from flask import Flask, request, jsonify

app = Flask(__name__)

# In-memory list of all segments
# Each segment: { "speaker": str, "text": str, "ts": float, "time": "YYYY-MM-DD HH:MM:SS" }
segments = []

# Where we auto-export the transcript at the end
SAVE_PATH = "meeting_transcript.txt"
RAW_JSONL_PATH = "meeting_raw.jsonl"


def save_segment(segment: dict):
    """Append segment to in-memory list + JSONL + pretty TXT."""
    segments.append(segment)

    # 1) JSONL: one JSON object per line
    with open(RAW_JSONL_PATH, "a", encoding="utf-8") as f_json:
        f_json.write(json.dumps(segment, ensure_ascii=False) + "\n")

    # 2) Pretty TXT: [time] speaker: text
    line = f"[{segment['time']}] {segment['speaker']}: {segment['text']}\n"
    with open(SAVE_PATH, "a", encoding="utf-8") as f_txt:
        f_txt.write(line)


def save_transcript_on_exit():
    """
    Optional: rewrite the whole transcript file in one go
    (nice if you want a clean file with no duplicates).
    """
    with open(SAVE_PATH, "w", encoding="utf-8") as f:
        for seg in segments:
            f.write(f"[{seg['time']}] {seg['speaker']}: {seg['text']}\n")
    print(f"📄 Transcript saved to {SAVE_PATH}")


# ------------------ API ENDPOINTS ------------------ #

@app.route("/ingest", methods=["POST"])
def ingest():
    """
    Client sends JSON:
      {
        "speaker": "Andrew",
        "text": "Hello everyone",
        "ts": 1700839930.123  # optional
      }
    """
    data = request.get_json(silent=True) or {}
    speaker = (data.get("speaker") or "").strip()
    text = (data.get("text") or "").strip()
    ts = data.get("ts", time.time())

    if not speaker or not text:
        return jsonify({"status": "error", "msg": "missing speaker or text"}), 400

    time_str = datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M:%S")

    segment = {
        "speaker": speaker,
        "text": text,
        "ts": ts,
        "time": time_str,
    }

    save_segment(segment)
    print(f"[INGEST] {time_str}  {speaker}: {text}")

    return jsonify({"status": "ok"})


@app.route("/transcript", methods=["GET"])
def transcript():
    """Return the full transcript as JSON (for debugging / Person B)."""
    return jsonify({"segments": segments})


@app.route("/export", methods=["GET"])
def export_transcript():
    """
    Simple export endpoint.
    Returns the same data structure we keep in memory.
    Frontend or Person B can fetch it and do whatever they want.
    """
    return jsonify({"transcript": segments})


# ------------------ MAIN ------------------ #

def main():
    print("=== Real-time Meeting Server ===")
    print("→ Will write:")
    print(f"   - JSONL log : {RAW_JSONL_PATH}")
    print(f"   - Pretty TXT: {SAVE_PATH}")
    print("→ Clients should POST to: http://YOUR_IP:8000/ingest")
    print("→ Full transcript JSON:  http://YOUR_IP:8000/transcript")
    print("→ Export JSON endpoint:  http://YOUR_IP:8000/export")
    print("-----------------------------------------------------")

    try:
        app.run(host="0.0.0.0", port=8000, debug=False)
    except KeyboardInterrupt:
        print("\n🛑 Server stopping… Saving transcript.")
        save_transcript_on_exit()
        print("✔ Transcript saved. Goodbye.")


if __name__ == "__main__":
    main()