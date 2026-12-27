"""Owner-scoped evidence for simulated claims. No filenames, public URLs or provider calls."""
import io
import os
from fastapi import APIRouter, HTTPException, Request, Response
from starlette.concurrency import run_in_threadpool
from . import insurance, store
from .auth import Owner

router = APIRouter(prefix="/claims/{claim_id}/files", tags=["Claim evidence"])
LIMIT = 5 * 1024 * 1024


def cipher():
    from cryptography.fernet import Fernet
    try:
        return Fernet(os.environ["SAATHI_EVIDENCE_KEY"].encode("ascii"))
    except (ValueError, KeyError, UnicodeError):
        raise HTTPException(503, "Evidence storage is not configured") from None


def identify(data):
    from PIL import Image
    from pypdf import PdfReader
    try:
        if data.startswith(b"%PDF-"):
            pdf = PdfReader(io.BytesIO(data), strict=True)
            if pdf.is_encrypted or not 1 <= len(pdf.pages) <= 20:
                raise ValueError
            return "application/pdf"
        with Image.open(io.BytesIO(data), formats=["PNG", "JPEG"]) as image:
            if image.width * image.height > 16_000_000 or getattr(image, "n_frames", 1) != 1:
                raise ValueError
            media = image.get_format_mimetype()
            image.verify()
        with Image.open(io.BytesIO(data), formats=["PNG", "JPEG"]) as image:
            image.load()
        return media
    except Exception:
        raise HTTPException(415, "Unsupported or damaged document") from None


def persist(owner, claim_id, slot, revision, data):
    key = cipher()
    media = identify(data)
    encrypted = key.encrypt(data)

    def apply(doc, conn):
        updated = insurance.attach(doc, slot, revision, upload={"size":len(data), "media":media})
        used = conn.exec_driver_sql(
            "SELECT COALESCE(SUM(size),0) FROM claim_files WHERE owner=? AND NOT(claim_id=? AND slot=?)",
            (owner,claim_id,slot)).scalar_one()
        if used + len(data) > 50 * 1024 * 1024:
            raise HTTPException(413, "Storage quota reached")
        conn.exec_driver_sql(
            "INSERT INTO claim_files(owner,claim_id,slot,media,size,ciphertext) VALUES(?,?,?,?,?,?) "
            "ON CONFLICT(owner,claim_id,slot) DO UPDATE SET media=excluded.media,"
            "size=excluded.size,ciphertext=excluded.ciphertext",
            (owner,claim_id,slot,media,len(data),encrypted))
        return updated

    return {"revision":store.update(owner,"claim",claim_id,apply,with_connection=True)["revision"]}


@router.put("/{slot}")
async def upload(request: Request, owner: Owner, claim_id: str, slot: str, revision: int):
    doc = await run_in_threadpool(store.get,owner,"claim",claim_id)
    insurance._check(doc,revision,"draft","needs_info")
    if slot not in {d["id"] for d in insurance.checklist(doc)}:
        raise HTTPException(422,"Unknown document slot")
    data = bytearray()
    async for chunk in request.stream():
        if len(data)+len(chunk)>LIMIT:
            raise HTTPException(413,"Maximum 5 MiB")
        data.extend(chunk)
    if not data:
        raise HTTPException(422,"Empty file")
    return await run_in_threadpool(persist,owner,claim_id,slot,revision,bytes(data))


@router.get("/{slot}")
def download(owner: Owner, claim_id: str, slot: str):
    from cryptography.fernet import InvalidToken
    with store._transaction() as conn:
        row = conn.exec_driver_sql(
            "SELECT ciphertext,media FROM claim_files WHERE owner=? AND claim_id=? AND slot=?",
            (owner,claim_id,slot)).first()
    if not row:
        raise HTTPException(404,"Document unavailable")
    try:
        data = cipher().decrypt(row.ciphertext)
    except InvalidToken:
        raise HTTPException(503,"Document key unavailable") from None
    ext = {"image/png":"png","image/jpeg":"jpg","application/pdf":"pdf"}[row.media]
    return Response(data,media_type=row.media,headers={"Cache-Control":"private, no-store",
        "X-Content-Type-Options":"nosniff","Content-Disposition":f'attachment; filename="{slot}.{ext}"'})


@router.delete("/{slot}")
def remove(owner: Owner, claim_id: str, slot: str, revision: int):
    def apply(doc,conn):
        insurance._check(doc,revision,"draft","needs_info")
        if slot not in doc.get("uploads",{}):
            raise HTTPException(404,"Document unavailable")
        conn.exec_driver_sql("DELETE FROM claim_files WHERE owner=? AND claim_id=? AND slot=?",
                             (owner,claim_id,slot))
        del doc["uploads"][slot]
        doc["documents"].remove(slot)
        return insurance._record(doc,"document_removed",document=slot)
    return {"revision":store.update(owner,"claim",claim_id,apply,with_connection=True)["revision"]}
