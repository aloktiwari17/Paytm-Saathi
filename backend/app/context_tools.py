"""Read-only, purpose-limited tools. Only authenticated handlers supply owner."""
import json
from datetime import date, datetime, timedelta
from typing import Literal
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from . import store
from .auth import Owner, guard
from .insurance import IST

router = APIRouter(tags=["Demo context"])
Language = Literal["en","hi","mr","hinglish"]


class Day(BaseModel):
    model_config = ConfigDict(extra="forbid")
    day: date
    income_paise: int = Field(strict=True, ge=0, le=10**10)
    expenses_paise: int = Field(strict=True, ge=0, le=10**10)


class Profile(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    revision: int = Field(ge=0)
    name: str = Field(min_length=1,max_length=64)
    occupation: str = Field(default="",max_length=60)
    language: Language
    confirmed: Literal[True]
    # Omit to leave history intact. An empty list clears it.
    days: list[Day] | None = Field(None,max_length=180)


def today():
    return datetime.now(IST).date()


def profile(conn, owner):
    row = conn.exec_driver_sql("SELECT body,revision FROM owner_profiles WHERE owner=?", (owner,)).first()
    if not row:
        return dict(revision=0,name="Demo Rider",occupation="",language=None,source="unconfigured")
    return dict(json.loads(row.body),revision=row.revision)


def applicant(conn, owner):
    p = profile(conn,owner)
    return {key:p[key] for key in ("name","occupation","language","revision")}


def replace(conn, owner, data, source):
    old = profile(conn,owner)
    if old["revision"] != data.revision:
        raise HTTPException(409,"Refresh your demo profile")
    guard(data.name)
    guard(data.occupation)
    if data.days is not None:
        dates = {d.day for d in data.days}
        if len(dates)!=len(data.days) or any(d>=today() for d in dates):
            raise HTTPException(422,"Use one record per completed IST day")
        conn.exec_driver_sql("DELETE FROM cash_days WHERE owner=?",(owner,))
        if data.days:
            conn.exec_driver_sql("INSERT INTO cash_days VALUES (?,?,?,?)",
                [(owner,d.day.isoformat(),d.income_paise,d.expenses_paise) for d in data.days])
    values = dict(name=data.name,occupation=data.occupation,language=data.language,
                  source=source if data.days is not None else old["source"])
    conn.exec_driver_sql("INSERT INTO owner_profiles VALUES (?,?,?) ON CONFLICT(owner) DO UPDATE "
                         "SET body=excluded.body,revision=excluded.revision",
                         (owner,json.dumps(values),data.revision+1))
    return profile(conn,owner)


@router.put("/me/context")
def configure(data: Profile, owner: Owner):
    with store._transaction(write=True) as conn:
        return replace(conn,owner,data,"rider_entered_demo")


@router.get("/me/context")
def get_profile(owner: Owner):
    with store._transaction() as conn:
        return profile(conn,owner)


@router.post("/me/context/sample")
def sample(owner: Owner, language: Language="en"):
    with store._transaction(write=True) as conn:
        if profile(conn,owner)["revision"]:
            raise HTTPException(409,"Existing profile preserved")
        days = [Day(day=today()-timedelta(days=i),
                    income_paise=(85000 if i<=7 else 92000)+(i%3-1)*5000,
                    expenses_paise=42000+(i%5)*2500) for i in range(1,91)]
        return replace(conn,owner,Profile(revision=0,name="Demo Rider",occupation="Delivery",
                       language=language,confirmed=True,days=days),"synthetic_sample")


def window(rows, size):
    part = [r for r in rows if r.age<=size]
    result = dict(days=len(part),required=size,complete=len(part)==size)
    if result["complete"]:
        gross = sum(r.income for r in part)
        spend = sum(r.expenses for r in part)
        earning_days=sum(r.income>0 for r in part)
        result.update(earning_days=earning_days,
                      per_earning_day_paise=round(gross/earning_days) if earning_days else None,
                      income_paise=gross,expenses_paise=spend,net_paise=gross-spend,
                      daily_income_paise=round(gross/size),daily_expenses_paise=round(spend/size))
    return result


def finances(conn, owner, due, as_of):
    # A single bounded range scan for all windows, including explicit zero days.
    rows = conn.exec_driver_sql(
        "SELECT CAST(julianday(?)-julianday(day) AS INTEGER) AS age,income,expenses "
        "FROM cash_days WHERE owner=? AND day>=? AND day<?",
        (as_of.isoformat(),owner,(as_of-timedelta(days=90)).isoformat(),as_of.isoformat())).all()
    week,month,quarter = [window(rows,n) for n in (7,30,90)]
    out = dict(last7=week,last30=month,last90=quarter,as_of=as_of.isoformat(),due=due,
               days_until_due=(date.fromisoformat(due)-as_of).days,simulation=True)
    if quarter["complete"]:
        out["avg_30d_expenses_paise"] = round(quarter["expenses_paise"]/3)
    if week["complete"] and month["complete"]:
        out["daily_change_paise"] = week["daily_income_paise"]-month["daily_income_paise"]
        # Income days are a proxy, not proof of working days. Offer suggestions
        # for explicit review instead of assuming work every calendar day.
        rates=[w["per_earning_day_paise"] for w in (week,month) if w["earning_days"]]
        out["suggested_income_per_workday_paise"]=min(rates) if rates else None
        out["suggested_daily_expenses_paise"]=max(week["daily_expenses_paise"],month["daily_expenses_paise"])
    return out


def loan_context(conn,owner,offer,day):
    p=profile(conn,owner)
    return dict(finances(conn,owner,offer["first_due_date"],day),
                profile_revision=p["revision"],source=p["source"])


@router.get("/loans/{session_id}/context")
def get_context(session_id:str,owner:Owner):
    with store._transaction() as conn:
        doc,_=store._read(conn,owner,"loan",session_id)
        if not doc["offer"]["can_simulate"] or doc["state"] not in ("explain","review","scenario"):
            raise HTTPException(409,"Context is available during simulation only")
        return loan_context(conn,owner,doc["offer"],today())


class EmiPlan(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    revision: int = Field(ge=0)
    profile_revision: int = Field(ge=0)
    as_of: str
    offer_id: str
    version: str
    due: str
    emi_paise: int = Field(gt=0)
    # Whole rupees except workdays. These are estimates, never payment instructions.
    balance: int = Field(ge=0, le=10000)
    workdays: int = Field(ge=0, le=365)
    income: int = Field(ge=0, le=3000)
    cost: int = Field(ge=0, le=3000)
    bills: int = Field(ge=0, le=10000)
    confirmed: Literal[True]


def dashboard_snapshot(conn, owner):
    from .loans import active, catalog

    now = today()
    person = profile(conn, owner)
    rows = conn.exec_driver_sql(
        "SELECT day,income,expenses FROM cash_days WHERE owner=? AND day>=? AND day<? ORDER BY day DESC",
        (owner, (now-timedelta(days=30)).isoformat(), now.isoformat()))
    days = []
    for row in rows:
        if row.day != (now-timedelta(days=len(days)+1)).isoformat():
            break
        days.append(dict(day=row.day, income_paise=row.income, expenses_paise=row.expenses))
    offer = None
    for key in catalog():
        try:
            candidate = active(key)
        except HTTPException as exc:
            if exc.status_code in (409, 410):
                continue
            raise
        if candidate["can_simulate"] and candidate["first_due_date"] > now.isoformat():
            offer = candidate
            break
    row = conn.exec_driver_sql("SELECT revision,body FROM emi_plans WHERE owner=?", (owner,)).first()
    snapshot = dict(revision=row.revision if row else 0, profile_revision=person["revision"],
                    as_of=now.isoformat(), offer_id=offer["id"] if offer else None,
                    version=offer["version"] if offer else None,
                    due=offer["first_due_date"] if offer else None,
                    emi_paise=offer["emi_paise"] if offer else None)
    plan = json.loads(row.body) if row else None
    if plan and any(plan.get(k) != v for k,v in snapshot.items()):
        plan = None
    return dict(profile=person, days=days[::-1], snapshot=snapshot, plan=plan)


@router.get("/me/dashboard")
def dashboard(owner: Owner):
    with store._transaction() as conn:
        return dashboard_snapshot(conn, owner)


@router.put("/me/dashboard/plan")
def save_plan(data: EmiPlan, owner: Owner):
    with store._transaction(write=True) as conn:
        snapshot = dashboard_snapshot(conn, owner)["snapshot"]
        body = data.model_dump()
        if any(body[k] != v for k,v in snapshot.items()):
            raise HTTPException(409, "Dashboard changed. Refresh and review again.")
        if data.workdays > (date.fromisoformat(data.due)-date.fromisoformat(data.as_of)).days:
            raise HTTPException(422, "Too many workdays before the instalment")
        body["revision"] += 1
        conn.exec_driver_sql(
            "INSERT INTO emi_plans(owner,revision,body) VALUES (?,?,?) "
            "ON CONFLICT(owner) DO UPDATE SET revision=excluded.revision,body=excluded.body",
            (owner,body["revision"],json.dumps(body)))
        return body
