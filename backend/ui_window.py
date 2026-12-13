import ctypes
import os
import socket
import sys
import threading
import webview

VOICEY_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ICON_PATH = os.path.join(VOICEY_DIR, "public", "voicey-icon.ico")
WEBVIEW_DATA = os.path.join(VOICEY_DIR, ".webview2")
UI_CTRL_PORT = 47834


def _control_server(win, state):
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        srv.bind(("127.0.0.1", UI_CTRL_PORT))
        srv.listen(5)
    except OSError:
        return
    while True:
        try:
            conn, _ = srv.accept()
            cmd = conn.recv(64).decode("utf-8", errors="ignore").strip()
            conn.close()
            if cmd == "show":
                win.show()
                win.restore()
                state["visible"] = True
                try:
                    win.evaluate_js("window.dispatchEvent(new Event('resize'))")
                except Exception:
                    pass
                u = ctypes.windll.user32
                hwnd = u.FindWindowW(None, "Voicey")
                if hwnd:
                    u.SetForegroundWindow(hwnd)
            elif cmd == "toggle":
                if state["visible"]:
                    win.hide()
                    state["visible"] = False
                else:
                    win.show()
                    win.restore()
                    state["visible"] = True
                    u = ctypes.windll.user32
                    hwnd = u.FindWindowW(None, "Voicey")
                    if hwnd:
                        u.SetForegroundWindow(hwnd)
            elif cmd == "hide":
                win.hide()
                state["visible"] = False
            elif cmd == "quit":
                win.destroy()
                break
        except Exception:
            pass


if __name__ == "__main__":
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Voicey.TTS.App")
    except Exception:
        pass

    url = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:47833/"
    bg = sys.argv[2] if len(sys.argv) > 2 else "#111113"
    start_hidden = "--hidden" in sys.argv
    state = {"visible": not start_hidden}

    win = webview.create_window(
        "Voicey",
        url,
        width=940,
        height=700,
        min_size=(760, 560),
        background_color=bg,
    )

    def on_loaded():
        if start_hidden:
            win.hide()
            state["visible"] = False

    def on_closing():
        win.hide()
        state["visible"] = False
        return False

    win.events.loaded += on_loaded
    win.events.closing += on_closing

    threading.Thread(target=_control_server, args=(win, state), daemon=True).start()
    os.makedirs(WEBVIEW_DATA, exist_ok=True)
    webview.start(
        icon=ICON_PATH if os.path.exists(ICON_PATH) else None,
        storage_path=WEBVIEW_DATA,
        private_mode=False,
    )
