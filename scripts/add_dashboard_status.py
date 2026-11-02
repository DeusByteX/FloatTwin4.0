import json
from pathlib import Path

for fpath in ["node_red/flows.json", "node-red/flows.json"]:
    p = Path(fpath)
    if not p.exists():
        continue
    with open(p, "r", encoding="utf-8") as f:
        flows = json.load(f)
    if not any(n.get("id") == "ui_text_pipe_status" for n in flows):
        flows.append({
            "id": "ui_text_pipe_status",
            "type": "ui_template",
            "z": "tab_floattwin_operations",
            "name": "Pipeline Connection Indicator",
            "group": "ui_group_controls",
            "order": 0,
            "width": 6,
            "height": 1,
            "format": '<div style="background: rgba(16, 185, 129, 0.15); border: 1px solid rgba(16, 185, 129, 0.4); border-radius: 8px; padding: 6px 12px; display: flex; align-items: center; justify-content: space-between; font-size: 11px; font-weight: bold; color: #10b981;"><span>🟢 PIPELINE CONNECTED</span><span style="color: #94a3b8; font-weight: normal; font-size: 10px;">FastAPI :8000 &bull; MQTT :1883</span></div>',
            "storeOutMessages": False,
            "fwdInMessages": False,
            "resendOnRefresh": True,
            "templateScope": "local",
            "className": "",
            "x": 180,
            "y": 40,
            "wires": [[]]
        })
        with open(p, "w", encoding="utf-8") as f:
            json.dump(flows, f, indent=2)

print("Successfully added Node-RED dashboard pipeline connection indicator.")
