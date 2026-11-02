"""
FloatTwin 4.0 - Standalone Native Desktop Application Window & Web Server.
Runs the complete Cyber-Physical Simulation & 3D Digital Twin as a native
desktop computer software application while simultaneously serving the website.
Includes automated Preflight Connection Diagnostics across:
- FastAPI Physics Backend (Port 8000)
- Industrial MQTT Broker (Port 1883)
- Node-RED SCADA Engine (Port 1880)
- Digital Twin State Synchronization Engine
"""
import sys
import time
import socket
import subprocess
import threading
import webbrowser
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import uvicorn
import requests
import webview


def check_tcp_port(port: int, host: str = "127.0.0.1", timeout: float = 0.5) -> bool:
    """Verifies if a specific TCP port is listening."""
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except Exception:
        return False


def ensure_mqtt_broker():
    """Checks if the MQTT broker is listening on port 1883; spawns it if needed."""
    if check_tcp_port(1883):
        return True, "Active (Listening on Port 1883)"
    
    broker_script = PROJECT_ROOT / "mqtt" / "broker.js"
    if broker_script.exists():
        try:
            subprocess.Popen(
                ["node", str(broker_script)],
                cwd=str(PROJECT_ROOT),
                creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0,
            )
            for _ in range(12):
                time.sleep(0.4)
                if check_tcp_port(1883):
                    return True, "Started Automatically (Port 1883)"
        except Exception as e:
            return False, f"Failed to spawn broker: {e}"
    return False, "Offline (Run 'node mqtt/broker.js')"


def ensure_nodered_gateway():
    """Checks if Node-RED is running on port 1880; spawns it if needed."""
    if check_tcp_port(1880):
        return True, "Active (Listening on Port 1880)"
    
    # Method 1: Direct node execution (fast & background)
    nodered_script = Path(r"C:\Users\adity\AppData\Roaming\npm\node_modules\node-red\red.js")
    nodered_dir = PROJECT_ROOT / "node_red"
    if nodered_script.exists():
        try:
            subprocess.Popen(
                ["node", str(nodered_script), "--userDir", str(nodered_dir), "--port", "1880"],
                cwd=str(PROJECT_ROOT),
                creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0,
            )
            for _ in range(16):
                time.sleep(0.5)
                if check_tcp_port(1880):
                    return True, "Started Automatically (Port 1880)"
        except Exception:
            pass

    # Method 2: Batch file fallback
    nodered_bat = PROJECT_ROOT / "launch_nodered.bat"
    if nodered_bat.exists():
        try:
            subprocess.Popen(
                ["cmd.exe", "/c", str(nodered_bat)],
                cwd=str(PROJECT_ROOT),
                creationflags=subprocess.CREATE_NEW_CONSOLE if sys.platform == "win32" else 0,
            )
            for _ in range(16):
                time.sleep(0.5)
                if check_tcp_port(1880):
                    return True, "Started Automatically (Port 1880)"
        except Exception:
            pass
    return False, "Offline (Run launch_nodered.bat)"


def start_backend_server():
    """Starts the FastAPI backend on 127.0.0.1:8000 if not already running."""
    if check_tcp_port(8000):
        return
    from digital_twin.api import app
    uvicorn.run(app, host="127.0.0.1", port=8000, log_level="warning")


def wait_for_server(timeout=20):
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


def run_preflight_diagnostics():
    """Runs and logs comprehensive preflight connection checks across all subsystems."""
    print("\n" + "=" * 76)
    print("      FLOATTWIN 4.0 — SYSTEM PREFLIGHT CONNECTION DIAGNOSTICS")
    print("=" * 76)

    # 1. MQTT Broker
    mqtt_ok, mqtt_msg = ensure_mqtt_broker()
    mark_mqtt = "[✓]" if mqtt_ok else "[!]"
    print(f"  {mark_mqtt} Industrial MQTT Broker (Port 1883)     : {mqtt_msg}")

    # 2. Node-RED Gateway
    nr_ok, nr_msg = ensure_nodered_gateway()
    mark_nr = "[✓]" if nr_ok else "[!]"
    print(f"  {mark_nr} Node-RED Industrial SCADA (Port 1880)   : {nr_msg}")

    # 3. FastAPI Backend
    if not check_tcp_port(8000):
        print("  [*] Launching FastAPI Physics Backend (8000)   : Initializing in background...")
        server_thread = threading.Thread(target=start_backend_server, daemon=True)
        server_thread.start()
        server_ready = wait_for_server(timeout=20)
        mark_api = "[✓]" if server_ready else "[X]"
        status_api = "Online & Healthy" if server_ready else "Timeout"
    else:
        mark_api = "[✓]"
        status_api = "Active (Port 8000)"
    print(f"  {mark_api} FastAPI Physics Simulation Backend    : {status_api}")

    # 4. Pipeline Connectivity
    try:
        r = requests.get("http://127.0.0.1:8000/api/system/pipeline-health", timeout=3)
        if r.status_code == 200:
            pdata = r.json()
            pstatus = pdata.get("overall_status", "CONNECTED")
            print(f"  [✓] End-to-End Pipeline Health Sync        : {pstatus} (FastAPI <-> MQTT <-> Node-RED)")
        else:
            print("  [!] End-to-End Pipeline Health Sync        : Status check pending")
    except Exception:
        print("  [!] End-to-End Pipeline Health Sync        : Synchronizing...")

    print("=" * 76)
    print("  Host Application : http://127.0.0.1:8000")
    print("  Node-RED SCADA   : http://127.0.0.1:1880/ui/")
    print("  Opening Web Browser & Native Desktop 3D Software Window...")
    print("=" * 76 + "\n")


def auto_open_browser():
    """Opens the application in the user's default web browser."""
    try:
        time.sleep(1.0)
        webbrowser.open("http://127.0.0.1:8000")
    except Exception as e:
        print(f"[WARN] Could not auto-launch browser: {e}")


def main():
    run_preflight_diagnostics()

    # Automatically open in user's default web browser in background
    threading.Thread(target=auto_open_browser, daemon=True).start()

    # Launch native desktop application window
    window = webview.create_window(
        title="FloatTwin 4.0 — 3D Cyber-Physical Digital Twin Software",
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
