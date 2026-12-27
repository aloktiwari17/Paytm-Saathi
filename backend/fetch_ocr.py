"""Explicit offline OCR provisioning. No model fetching in request handlers."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import httpx

ROOT = Path(__file__).resolve().parent / ".ocr"
TESS = "https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/87416418657359cb625c412a48b6e1d6d41c29bd"
PP = "https://www.modelscope.cn/models/RapidAI/RapidOCR/resolve/v3.10.0/onnx/PP-OCRv5"
FILES = {
    "det/ch_PP-OCRv5_det_mobile.onnx": "4d97c44a20d30a81aad087d6a396b08f786c4635742afc391f6621f5c6ae78ae",
    "rec/en_PP-OCRv5_rec_mobile.onnx": "c3461add59bb4323ecba96a492ab75e06dda42467c9e3d0c18db5d1d21924be8",
    "rec/devanagari_PP-OCRv5_rec_mobile.onnx": "d6f0a906580e3fa6b324a318718f1f31f268b6ea8ef985f91c2012a37f52c91e",
    "eng.traineddata": "7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2",
    "hin.traineddata": "4c73ffc59d497c186b19d1e90f5d721d678ea6b2e277b719bee4e2af12271825",
    "mar.traineddata": "0ba3f2d116972e72fe9e176bc84c38e81dfb6670f4ed1f7f6c8e16a27da7cb61",
}


def fetch(name):
    path = ROOT / Path(name).name
    expected = FILES[name]
    if path.is_file() and expected and sha256(path.read_bytes()).hexdigest() == expected:
        return
    url = f"{PP if name.endswith('.onnx') else TESS}/{name}"
    with httpx.Client(follow_redirects=True, timeout=90) as client:
        response = client.get(url)
        response.raise_for_status()
    digest = sha256(response.content).hexdigest()
    if len(response.content) < 100000 or (expected and digest != expected):
        raise ValueError(f"Invalid download for {name}")
    tmp = path.with_suffix(".part")
    tmp.write_bytes(response.content)
    tmp.replace(path)
    print(name, digest, flush=True)


if __name__ == "__main__":
    ROOT.mkdir(exist_ok=True)
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(fetch, FILES))
