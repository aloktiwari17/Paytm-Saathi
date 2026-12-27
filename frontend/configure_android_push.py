"""Provision default Firebase resources before Flutter starts on Android."""
import json
from pathlib import Path
from xml.etree import ElementTree as xml

root = Path(__file__).resolve().parent
config = json.loads((root / "firebase.android.json").read_text(encoding="utf-8"))
fields = {"google_api_key":"FCM_API_KEY","google_app_id":"FCM_APP_ID",
          "gcm_defaultSenderId":"FCM_SENDER_ID","project_id":"FCM_PROJECT_ID"}
resources = xml.Element("resources")
for name, key in fields.items():
    if not config.get(key):
        raise SystemExit(f"Missing {key}")
    xml.SubElement(resources, "string", name=name, translatable="false").text = str(config[key])
dest = root / "android/app/src/main/res/values/saathi_firebase.xml"
dest.parent.mkdir(exist_ok=True,parents=True)
xml.ElementTree(resources).write(dest,encoding="utf-8",xml_declaration=True)
