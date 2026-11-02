"""
FloatTwin 4.0 - Standalone Native Desktop Application Window & Web Server.
Runs the complete Cyber-Physical Simulation & 3D Digital Twin as a native
desktop computer software application while simultaneously serving the website.
"""
import sys
import time
import threading
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import uvicorn
import requests
import webview

def start_backend_server():
    """Starts the FastAPI backend on 127.0.0.1:8000."""
    from digital_twin.api import app
    uvicorn.run(app, host="127.0.0.1", port=8000, log_level="warning")

def wait_for_server(timeout=15):
    """Waits until the backend server is responding."""
    start_time = time.time()
    while time.time() - start_time < timeout:
        try:
            r = requests.get("http://127.0.0.1:8000/api/health", timeout=1)
            if r.status_code == 200:
                return True
        except Exception:
            pass
        time.sleep(0.5)
    return False

def main():
    print("=" * 70)
    print("  Starting FloatTwin 4.0 Desktop Computer Software Application...")
    print("  Host: 127.0.0.1:8000  |  Mode: Native Desktop Window + Web Server")
    print("=" * 70)

    # 1. Start server in a background thread
    server_thread = threading.Thread(target=start_backend_server, daemon=True)
    server_thread.start()

    # 2. Wait for server to come online
    server_ready = wait_for_server(timeout=15)
    if not server_ready:
        print("[WARNING] Server took longer than expected, opening window anyway...")

    # 3. Create and launch native desktop window
    window = webview.create_window(
        title="FloatTwin 4.0 — 3D Cyber-Physical Digital Twin Platform",
        url="http://127.0.0.1:8000",
        width=1440,
        height=900,
        min_size=(1024, 680),
        text_select=True,
    )

    webview.start(debug=False)
    print("[INFO] FloatTwin 4.0 desktop software closed cleanly.")

if __name__ == "__main__":
    main()
