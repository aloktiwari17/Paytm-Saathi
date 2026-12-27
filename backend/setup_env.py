"""Run from any directory. Move only the Sarvam key, without logging it."""
from pathlib import Path
from secrets import token_urlsafe
import re

base = Path(__file__).resolve().parent
private = base / ".env"
public = base.parent / ".env"
pattern = re.compile(r"^\s*(?:export\s+)?SARVAM_API(?:_KEY)?\s*=(.*)$")
lines = public.read_text(encoding="utf-8-sig").splitlines(True) if public.exists() else []
keys = [m[1].strip() for line in lines if (m := pattern.match(line))]
config = private.read_text(encoding="utf-8-sig") if private.exists() else ""
if keys:
    if len(keys) != 1 or re.search(r"(?m)^\s*SARVAM_API(?:_KEY)?\s*=", config):
        raise SystemExit("Conflicting keys. Resolve manually.")
    config += "\nSARVAM_API_KEY=" + keys[0] + "\n"
if not re.search(r"(?m)^JWT_SECRET=.+", config):
    config += "\nJWT_SECRET=" + token_urlsafe(48) + "\n"
private.write_text(config, encoding="utf-8")
if keys:
    public.write_text("".join(line for line in lines if not pattern.match(line)), encoding="utf-8")
print("Backend configuration prepared")
