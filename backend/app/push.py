"""Opt-in FCM delivery. Only the topic and fixed localized copy leave the service."""
import asyncio
import logging
import os
import time
from functools import lru_cache
from typing import Literal
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from . import store
from .auth import Owner

router = APIRouter(prefix="/me/push", tags=["Push"])
log = logging.getLogger(__name__)
COPY = {
    "insurance": ("Your claim status changed.", "आपके दावे की स्थिति बदली है।",
                  "तुमच्या दाव्याची स्थिती बदलली आहे.", "Aapke claim ka status badla hai."),
    "fraud": ("Your support ticket was updated.", "आपकी शिकायत की स्थिति बदली है।",
              "तुमच्या तक्रारीची स्थिती बदलली आहे.", "Aapki complaint ka status badla hai."),
    "loan": ("Your loan simulation was updated.", "आपका ऋण अभ्यास अपडेट हुआ है।",
             "तुमचा कर्जाचा सराव अद्ययावत झाला आहे.", "Aapka loan demo update hua hai."),
}
LANGUAGES = ("en", "hi", "mr", "hinglish")


class Device(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    token: str = Field(min_length=20, max_length=4096)


class Subscription(Device):
    language: Literal["en","hi","mr","hinglish"]
    previous: str | None = Field(None, max_length=4096)


@lru_cache(maxsize=1)
def provider():
    import firebase_admin
    from firebase_admin import credentials
    account = credentials.Certificate(os.environ["SAATHI_FCM_CREDENTIALS"])
    return firebase_admin.initialize_app(account, {"httpTimeout":20}, name="saathi-notifications")


@router.put("/devices")
def register(data: Subscription, owner: Owner):
    try:
        provider()
    except Exception:
        raise HTTPException(503,"Push delivery unavailable") from None
    with store._transaction(write=True) as conn:
        if data.previous and data.previous != data.token:
            conn.exec_driver_sql("DELETE FROM push_devices WHERE owner=? AND token=?",(owner,data.previous))
        conn.exec_driver_sql("DELETE FROM push_devices WHERE token=? AND owner<>?",(data.token,owner))
        if conn.exec_driver_sql("SELECT count(*) FROM push_devices WHERE owner=? AND token<>?",
                                (owner,data.token)).scalar_one() >= 8:
            raise HTTPException(409, "Too many devices")
        conn.exec_driver_sql("INSERT INTO push_devices VALUES(?,?,?) ON CONFLICT(token) "
                             "DO UPDATE SET language=excluded.language",(data.token,owner,data.language))
    return {"enabled":True}


@router.post("/unsubscribe")
def unsubscribe(data: Device, owner: Owner):
    with store._transaction(write=True) as conn:
        conn.exec_driver_sql("DELETE FROM push_devices WHERE owner=? AND token=?",(owner,data.token))
    return {"enabled":False}


def deliver_one():
    from firebase_admin import messaging
    now = int(time.time())
    with store._transaction(write=True) as conn:
        conn.exec_driver_sql("DELETE FROM push_queue WHERE created<? OR (attempts>=6 AND due<=?)",(now-86400,now))
        row = conn.exec_driver_sql(
            "SELECT q.*,d.language FROM push_queue q JOIN push_devices d USING(owner,token) "
            "WHERE due<=? ORDER BY due,id LIMIT 1",(now,)).first()
        if not row:
            return False
        conn.exec_driver_sql("UPDATE push_queue SET attempts=attempts+1,due=? WHERE id=?",(now+180,row.id))
    index = LANGUAGES.index(row.language)
    title = "साथी" if index in (1,2) else "Saathi"
    try:
        message = messaging.Message(token=row.token,
            notification=messaging.Notification(title=title,body=COPY[row.topic][index]),
            data={"destination":"history","event":str(row.id)})
        messaging.send(message,app=provider())
    except messaging.UnregisteredError:
        with store._transaction(write=True) as conn:
            conn.exec_driver_sql("DELETE FROM push_devices WHERE owner=? AND token=?",(row.owner,row.token))
        return True
    except Exception:
        log.warning("Notification delivery deferred for queue entry %s",row.id)
        with store._transaction(write=True) as conn:
            conn.exec_driver_sql("UPDATE push_queue SET due=? WHERE id=?",(now+60*2**row.attempts,row.id))
        return False
    with store._transaction(write=True) as conn:
        conn.exec_driver_sql("DELETE FROM push_queue WHERE id=?",(row.id,))
    return True


async def monitor():
    if not os.getenv("SAATHI_FCM_CREDENTIALS"):
        return
    while True:
        try:
            sent = await asyncio.to_thread(deliver_one)
        except Exception:
            log.warning("Push worker unavailable")
            sent = False
        await asyncio.sleep(0.2 if sent else 10)
