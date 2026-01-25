# subtitle_overlay_client.py
#
# UI-only client:
# - Connects to your rt_meeting_server
# - Polls /transcript regularly
# - Shows the last "speaker: text" line in a floating subtitle bar

import tkinter as tk
import requests

POLL_INTERVAL_MS = 500   # how often we ask the server (ms)
FADE_AFTER_MS = 2500     # how long text stays fully visible before fading (ms)


def start_ui(server_url: str):
    root = tk.Tk()

    # ----- Window appearance -----
    root.overrideredirect(True)        # no title bar / borders
    root.attributes("-topmost", True)  # always on top
    root.attributes("-alpha", 0.0)     # start invisible
    root.configure(bg="black")

    # Position: bottom center of the screen
    root.update_idletasks()            # make sure screen size is known
    screen_w = root.winfo_screenwidth()
    screen_h = root.winfo_screenheight()
    BAR_WIDTH = 900
    BAR_HEIGHT = 80
    x = int((screen_w - BAR_WIDTH) / 2)
    y = int(screen_h - BAR_HEIGHT - 60)   # 60 px above bottom
    root.geometry(f"{BAR_WIDTH}x{BAR_HEIGHT}+{x}+{y}")

    # ----- Subtitle label -----
    subtitle_var = tk.StringVar(value="Connecting…")

    label = tk.Label(
        root,
        textvariable=subtitle_var,
        font=("SF Pro Text", 22, "bold"),
        fg="white",
        bg="black",
        padx=30,
        pady=15,
        wraplength=BAR_WIDTH - 80,
        anchor="center",
        justify="center",
    )
    label.pack(expand=True, fill="both")

    # ----- Drag to move bar (optional) -----
    drag_state = {"start": None}

    def start_drag(event):
        drag_state["start"] = (event.x_root, event.y_root)

    def on_drag(event):
        if drag_state["start"] is None:
            return
        dx = event.x_root - drag_state["start"][0]
        dy = event.y_root - drag_state["start"][1]
        drag_state["start"] = (event.x_root, event.y_root)
        new_x = root.winfo_x() + dx
        new_y = root.winfo_y() + dy
        root.geometry(f"+{new_x}+{new_y}")

    label.bind("<ButtonPress-1>", start_drag)
    label.bind("<B1-Motion>", on_drag)

    # ----- Fade-in / fade-out logic -----
    hide_job = {"id": None}  # to cancel pending fades

    def fade_out():
        alpha = root.attributes("-alpha")
        alpha -= 0.1
        if alpha <= 0.0:
            root.attributes("-alpha", 0.0)
            subtitle_var.set("")
        else:
            root.attributes("-alpha", alpha)
            root.after(40, fade_out)

    def show_subtitle(text: str):
        """Show new text and schedule fade-out."""
        text = text.strip()
        if not text:
            return

        subtitle_var.set(text)
        root.attributes("-alpha", 0.92)

        # cancel pending fade if any
        if hide_job["id"] is not None:
            root.after_cancel(hide_job["id"])
        hide_job["id"] = root.after(FADE_AFTER_MS, fade_out)

    # ----- Poll server for newest line -----
    transcript_url = server_url.rstrip("/") + "/transcript"

    last_seen_index = {"n": 0}  # keep track of how many segments we saw

    def poll_server():
        try:
            r = requests.get(transcript_url, timeout=1.0)
            r.raise_for_status()
            data = r.json()
            segs = data.get("segments") or []

            if segs:
                # If there is at least one new segment, show the last one
                if len(segs) != last_seen_index["n"]:
                    last_seen_index["n"] = len(segs)
                    last = segs[-1]
                    speaker = (last.get("speaker") or "").strip()
                    text = (last.get("text") or "").strip()
                    line = f"{speaker}: {text}" if speaker else text
                    if line:
                        show_subtitle(line)
        except Exception:
            # If server is down or network error, just show a message (no fade)
            subtitle_var.set("Connection error…")
            root.attributes("-alpha", 0.9)

        root.after(POLL_INTERVAL_MS, poll_server)

    poll_server()
    root.mainloop()


def main():
    print("=== Subtitle Overlay Client ===")
    default_url = "http://127.0.0.1:8000"
    user_input = input(f"Server URL [default {default_url}] : ").strip()
    server_url = user_input or default_url
    print(f"[client] Using server: {server_url}")

    start_ui(server_url)
    print("Subtitle client closed.")


if __name__ == "__main__":
    main()