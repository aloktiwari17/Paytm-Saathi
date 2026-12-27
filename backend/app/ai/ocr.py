"""Local OCR for simulated KFS and fraud uploads. Provision weights with fetch_ocr.py."""
import os
from functools import lru_cache
from pathlib import Path
from threading import Lock

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[2] / ".ocr"
_lock = Lock()


class OCRUnavailable(RuntimeError):
    pass


class UnreadableImage(ValueError):
    pass


@lru_cache(maxsize=1)
def _tess():
    from tesserocr import PyTessBaseAPI
    if not all((ROOT / f"{lang}.traineddata").is_file() for lang in ("eng", "hin", "mar")):
        raise OCRUnavailable("Missing Tesseract data")
    return PyTessBaseAPI(path=str(ROOT), lang="eng+hin+mar")


@lru_cache(maxsize=2)
def _paddle(devanagari):
    from rapidocr import LangRec, ModelType, OCRVersion, RapidOCR
    language = LangRec.DEVANAGARI if devanagari else LangRec.EN
    det = ROOT / "ch_PP-OCRv5_det_mobile.onnx"
    rec = ROOT / f"{language.value}_PP-OCRv5_rec_mobile.onnx"
    if not det.is_file() or not rec.is_file():
        raise OCRUnavailable("Missing PP-OCRv5 data")
    return RapidOCR(params={
        "Global.use_cls": False, "Global.log_level": "error",
        "Det.model_path": str(det), "Rec.model_path": str(rec),
        "Det.ocr_version": OCRVersion.PPOCRV5, "Rec.ocr_version": OCRVersion.PPOCRV5,
        "Det.model_type": ModelType.MOBILE, "Rec.model_type": ModelType.MOBILE,
        "Rec.lang_type": language,
        "EngineConfig.onnxruntime.intra_op_num_threads": 2,
        "EngineConfig.onnxruntime.inter_op_num_threads": 1,
    })


def check_size(width, height):
    if min(width, height) < 8 or max(width, height) > 10000 or width * height > 16000000:
        raise UnreadableImage("Unsupported image dimensions")


def recognize(img: Image.Image, language="auto", engine=None):
    check_size(*img.size)
    prepared = ImageOps.autocontrast(ImageOps.exif_transpose(img).convert("L"))
    engine = engine or os.getenv("OCR_ENGINE", "tesseract").lower()
    with _lock:
        try:
            if engine == "tesseract":
                api = _tess()
                try:
                    api.SetImage(prepared)
                    text = api.GetUTF8Text().strip()
                finally:
                    api.Clear()
                label = "tesseract-eng+hin+mar"
            elif engine == "paddle":
                indic = language.lower().split("-")[0] in {"hi", "mr", "hindi", "marathi"}
                result = _paddle(indic)(prepared.convert("RGB"))
                text = "\n".join(result.txts or ()).strip()
                label = "paddle-ppocrv5-" + ("devanagari" if indic else "en")
            else:
                raise OCRUnavailable("Unknown engine")
        except (ImportError, OSError, RuntimeError, ValueError) as exc:
            raise OCRUnavailable("Local OCR unavailable") from exc
    if not text:
        raise UnreadableImage("No text recognized")
    return text, label
