"""Start JhansaCheck locally. Author: Aviyansh Manchanda."""
import socket
import sys
import threading
import webbrowser


def free_port():
    for port in range(8000, 8010):
        with socket.socket() as s:
            try:
                s.bind(("127.0.0.1", port))
                return port
            except OSError:
                print(f"Port {port} is busy, trying the next one.")
    sys.exit("No free port between 8000 and 8009. Close other servers and try again.")


if __name__ == "__main__":
    try:
        import uvicorn
        from app import app
    except Exception as exc:  # show the reason instead of a silent exit
        sys.exit(f"Could not start: {exc}\nRun: pip install -r requirements.txt")
    port = free_port()
    url = f"http://127.0.0.1:{port}"
    print(f"\nJhansaCheck is starting at {url}\nPress Ctrl+C to stop.\n", flush=True)
    if "--no-browser" not in sys.argv:
        threading.Timer(1.5, webbrowser.open, [url]).start()
    uvicorn.run(app, host="127.0.0.1", port=port, log_level="warning")
