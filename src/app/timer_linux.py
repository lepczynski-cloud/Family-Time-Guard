"""Minimal Linux child timer. All settings remain in the administrator web panel."""
from __future__ import annotations

import fcntl
import json
import os
import pwd
import queue
import ssl
import subprocess
import threading
import time
import tkinter as tk
from tkinter import font as tkfont
from urllib import parse, request

URL = "https://127.0.0.1:8443"
SSL_CONTEXT = ssl._create_unverified_context()  # loopback-only self-signed endpoint


def current_user() -> str:
    try:
        return pwd.getpwuid(os.getuid()).pw_name
    except Exception:
        return os.environ.get("USER", "")


def api(path: str, data: dict | None = None) -> dict:
    body = None
    if data is not None:
        body = parse.urlencode(data).encode("utf-8")
    req = request.Request(URL + path, data=body)
    if body is not None:
        req.add_header("Content-Type", "application/x-www-form-urlencoded")
    with request.urlopen(req, context=SSL_CONTEXT, timeout=3) as response:
        return json.loads(response.read(50_000))


def main() -> int:
    lock_path = f"/tmp/family-time-guard-timer-{os.getuid()}.lock"
    lock_file = open(lock_path, "w", encoding="utf-8")
    try:
        fcntl.flock(lock_file, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        return 0

    updates: queue.Queue = queue.Queue()
    stop = threading.Event()
    ui_alive = {"at": time.monotonic()}

    def worker():
        last_heartbeat = 0.0
        while not stop.is_set():
            try:
                status = api("/api/timer/status")
                updates.put(("status", status))
                if time.monotonic() - ui_alive["at"] < 4 and time.monotonic() - last_heartbeat > 4:
                    api("/api/timer/heartbeat", {"pid": os.getpid()})
                    last_heartbeat = time.monotonic()
            except Exception:
                updates.put(("error", None))
            stop.wait(1.0)

    root = tk.Tk()
    root.title("Family Time Guard")
    root.configure(bg="#111c2c")
    root.resizable(False, False)
    root.geometry("355x205")
    root.protocol("WM_DELETE_WINDOW", root.iconify)
    root.update_idletasks()
    x = max(0, root.winfo_screenwidth() - 390)
    y = max(0, root.winfo_screenheight() - 300)
    root.geometry(f"355x205+{x}+{y}")

    standard = tkfont.Font(family="Sans", size=11)
    tk.Label(
        root,
        text="FAMILY TIME GUARD",
        fg="#6ad7eb",
        bg="#111c2c",
        font=("Sans", 10, "bold"),
    ).pack(pady=(17, 7))
    tk.Label(
        root,
        text="Pozostały czas na dziś",
        fg="#b7c7dc",
        bg="#111c2c",
        font=standard,
    ).pack()
    counter = tk.Label(
        root,
        text="--:--:--",
        fg="#f1f7ff",
        bg="#111c2c",
        font=("Sans", 34, "bold"),
    )
    counter.pack(pady=(4, 0))
    message = tk.StringVar(value="Łączenie z usługą...")
    tk.Label(
        root,
        textvariable=message,
        fg="#a7b8d0",
        bg="#111c2c",
        font=("Sans", 9),
    ).pack(pady=(0, 7))
    tk.Button(
        root,
        text="Minimalizuj",
        command=root.iconify,
        bg="#304056",
        fg="white",
        activebackground="#41536e",
        relief="flat",
        borderwidth=0,
        padx=18,
        pady=7,
        font=("Sans", 9, "bold"),
    ).pack()

    latest = None
    last_seen = 0.0
    warnings: set[tuple[str, int]] = set()
    exit_code = {"value": 0}

    def warn(minutes_left: int):
        try:
            root.deiconify()
            popup = tk.Toplevel(root)
            popup.title("Family Time Guard")
            popup.geometry("350x115")
            popup.configure(bg="#493041")
            popup.attributes("-topmost", True)
            popup.protocol("WM_DELETE_WINDOW", popup.destroy)
            tk.Label(
                popup,
                text=f"Pozostało maksymalnie {minutes_left} min!",
                font=("Sans", 15, "bold"),
                bg="#493041",
                fg="white",
            ).pack(pady=(18, 8))
            tk.Label(
                popup,
                text="Zapisz pracę przed końcem czasu.",
                bg="#493041",
                fg="#f4dce1",
            ).pack()
            popup.after(10_000, popup.destroy)
            root.bell()
        except tk.TclError:
            pass

    def tick():
        nonlocal latest, last_seen
        ui_alive["at"] = time.monotonic()
        try:
            while True:
                kind, payload = updates.get_nowait()
                if kind == "status":
                    if current_user().casefold() != str(payload.get("child_user", "")).casefold():
                        exit_code["value"] = 10
                        stop.set()
                        root.destroy()
                        return
                    latest = payload
                    last_seen = time.monotonic()
        except queue.Empty:
            pass

        if latest and time.monotonic() - last_seen < 8:
            remaining = max(0, int(latest.get("remaining_seconds", 0)))
            counter.config(
                text=f"{remaining // 3600:02d}:{(remaining % 3600) // 60:02d}:{remaining % 60:02d}"
            )
            if latest.get("locked_by_policy"):
                counter.config(fg="#ff8799")
                message.set("Czas minął lub administrator włączył blokadę")
                subprocess.run(
                    ["loginctl", "lock-session", "self"],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    check=False,
                )
            else:
                counter.config(fg="#f1f7ff")
                message.set(f"Wykorzystano: {int(latest.get('usage_seconds', 0) // 60)} min")
                day = str(latest.get("day", ""))
                for threshold in (1, 5, 15):
                    key = (day, threshold)
                    if 0 < remaining <= threshold * 60 and key not in warnings:
                        warnings.add(key)
                        warn(threshold)
                        break
        else:
            counter.config(text="--:--:--")
            message.set("Brak połączenia z usługą. Ponawianie...")
        if root.winfo_exists():
            root.after(250, tick)

    threading.Thread(target=worker, daemon=True).start()
    try:
        root.after(250, tick)
        root.mainloop()
    finally:
        stop.set()
        lock_file.close()
    return exit_code["value"]


if __name__ == "__main__":
    raise SystemExit(main())
