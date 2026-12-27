"""Download pinned public checkpoints without tokens or remote code."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import hashlib
import httpx
import subprocess

ROOT = Path(__file__).resolve().parent / ".ner"
MODELS = {
    "mr": ("l3cube-pune/marathi-mixed-ner-iob","6fda95bf1d5254ff425ecf4eafa910ac4955470e","pytorch_model.bin"),
    "hindi": ("shreyanks-1/muril-hindi-ner-100k","d140305a0dfdfc412550075bda279048a11caf59","model.safetensors"),
    "mix": ("sagorsarker/codeswitch-hineng-ner-lince","ef493a3baf0e3761f4851b8360797cebce768d6b","model.safetensors"),
}


def fetch(key):
    repo, revision, weights = MODELS[key]
    folder = ROOT / key
    folder.mkdir(exist_ok=True, parents=True)
    response = httpx.get(f"https://huggingface.co/api/models/{repo}/revision/{revision}?blobs=true",timeout=40)
    response.raise_for_status()
    files = {entry["rfilename"]:entry for entry in response.json()["siblings"]}
    for name in ["config.json","vocab.txt","tokenizer_config.json","special_tokens_map.json","tokenizer.json",weights]:
        if name not in files:
            continue
        path = folder / name
        tmp = path.with_suffix(path.suffix+".part")
        if not path.exists():
            print("Downloading",key,name,flush=True)
            subprocess.run(["curl.exe","--silent","--show-error","--fail","--retry","3","-L","-C","-",
                            f"https://huggingface.co/{repo}/resolve/{revision}/{name}","-o",str(tmp)],check=True)
        item = files[name]
        current = path if path.exists() else tmp
        if current.stat().st_size != item["size"]:
            raise ValueError(name)
        if "lfs" in item:
            with current.open("rb") as f:
                if hashlib.file_digest(f,"sha256").hexdigest() != item["lfs"]["sha256"]:
                    raise ValueError("Checksum mismatch: "+name)
        if current == tmp:
            tmp.replace(path)
    print(key,"ready",flush=True)


if __name__=="__main__":
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(fetch,MODELS))
