"""Generate public worker config from the same public defines used by Flutter web."""
import json
from pathlib import Path

root = Path(__file__).resolve().parent
config = json.loads((root / "firebase.web.json").read_text(encoding="utf-8"))
fields = {"apiKey":"FCM_API_KEY","appId":"FCM_APP_ID",
          "messagingSenderId":"FCM_SENDER_ID","projectId":"FCM_PROJECT_ID"}
if any(not config.get(k) for k in [*fields.values(),"FCM_VAPID"]):
    raise SystemExit("Missing public Firebase configuration")
public = {key:config[name] for key,name in fields.items()}
(root/"web"/"saathi-firebase.js").write_text(
    "self.saathiConfig = "+json.dumps(public)+";\n",encoding="utf-8")
