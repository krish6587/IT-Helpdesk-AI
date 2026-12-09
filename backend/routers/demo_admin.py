"""Admin inventory, non-destructive recovery and assisted credential reset."""
import hashlib
import hmac
import time
from datetime import date, datetime
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, EmailStr
from sqlalchemy import Column, Integer, String, JSON, DateTime, select, update
from sqlalchemy.exc import IntegrityError

from config import settings
from db.database import Base, User, get_db
from db.workflows import Asset
from services.workflows import sync_assets
from utils.auth import get_current_admin, get_password_hash

router = APIRouter()


class Snapshot(Base):
    __tablename__ = "inventory_snapshots"
    id = Column(Integer, primary_key=True)
    created = Column(DateTime, default=datetime.utcnow)
    actor = Column(String, nullable=False)
    reason = Column(String, nullable=False)
    items = Column(JSON, nullable=False)


async def capture(db, admin, reason):
    items = [dict(serial=a.serial, kind=a.kind, model=a.model, owner=a.owner,
                  condition=a.condition, expiry=a.expiry.isoformat() if a.expiry else None)
             for a in await db.scalars(select(Asset).order_by(Asset.serial))]
    db.add(Snapshot(items=items, actor=admin.name, reason=reason))


class Item(BaseModel):
    serial: str = Field(pattern=r"^[A-Za-z0-9_-]{1,48}$")
    kind: Literal["Laptop", "Desktop", "Monitor", "Keyboard", "Headset", "Mobile", "Software licence"]
    model: str = Field(min_length=1, max_length=100)
    owner: str | None = None
    condition: Literal["Good", "Maintenance"] = "Good"
    expiry: date | None = None


@router.post("/inventory/{action}")
async def inventory(action: Literal["add", "edit", "delete"], body: Item,
                    db=Depends(get_db), admin=Depends(get_current_admin)):
    asset = await db.get(Asset, body.serial, with_for_update=True)
    if (asset is None) != (action == "add"):
        raise HTTPException(409, "Serial already exists or asset is missing")
    if asset and asset.owner and (action == "delete" or body.kind != asset.kind or
                                  body.owner not in (None, asset.owner)):
        raise HTTPException(409, "Return the assigned asset first")
    if not body.model.strip() or (body.owner and (body.condition != "Good" or not await db.get(User, body.owner))):
        raise HTTPException(422, "Check model, condition and employee")
    await capture(db, admin, action + " " + body.serial)
    try:
        if action == "delete":
            await db.delete(asset)
        else:
            if not asset:
                asset = Asset(serial=body.serial)
                db.add(asset)
            for key, value in body.model_dump().items():
                setattr(asset, key, value)
            if body.owner:
                await sync_assets(db, body.owner, admin)
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(409, "Asset is referenced by a request or serial is already in use")
    return {"saved": True}


@router.get("/backups")
async def history(db=Depends(get_db), admin=Depends(get_current_admin)):
    rows = await db.execute(select(Snapshot.id, Snapshot.created, Snapshot.reason, Snapshot.actor)
                            .order_by(Snapshot.id.desc()).limit(30))
    return [dict(row) for row in rows.mappings()]


@router.post("/backups")
async def backup(db=Depends(get_db), admin=Depends(get_current_admin)):
    await capture(db, admin, "Manual backup")
    await db.commit()
    return {"saved": True}


@router.get("/backups/{number}")
async def preview(number: int, db=Depends(get_db), admin=Depends(get_current_admin)):
    snapshot = await db.get(Snapshot, number)
    if not snapshot:
        raise HTTPException(404, "Backup unavailable")
    current = set(await db.scalars(select(Asset.serial)))
    return {"items": snapshot.items, "missing": [a for a in snapshot.items if a["serial"] not in current]}


@router.post("/backups/{number}")
async def restore(number: int, serials: list[str], db=Depends(get_db), admin=Depends(get_current_admin)):
    missing = (await preview(number, db, admin))["missing"]
    if not missing or sorted(serials) != sorted(a["serial"] for a in missing):
        raise HTTPException(409, "Refresh the backup preview first")
    await capture(db, admin, "Before recovery #" + str(number))
    for row in missing:
        item = Item.model_validate(row)
        db.add(Asset(**item.model_dump(exclude={"owner"}), owner=None))
    await db.commit()
    return {"restored": len(missing)}


def reset_code(user, expires):
    data = f"reset:{user.id}:{user.hashed_password}:{expires}".encode()
    return str(expires) + "-" + hmac.new(settings.SECRET_KEY.encode(), data, hashlib.sha256).hexdigest()[:32]


@router.post("/reset-code/{person}")
async def issue(person: str, db=Depends(get_db), admin=Depends(get_current_admin)):
    target = await db.get(User, person)
    if not target or target.role == "admin":
        raise HTTPException(403, "Only non-admin accounts are eligible")
    return {"code": reset_code(target, int(time.time()) + 900)}


class Reset(BaseModel):
    email: EmailStr
    code: str = Field(max_length=64)
    password: str = Field(max_length=72)


@router.post("/reset-password")
async def reset(body: Reset, db=Depends(get_db)):
    target = await db.scalar(select(User).where(User.email == body.email).with_for_update())
    stamp = body.code.split("-")[0]
    if (not target or target.role == "admin" or not stamp.isascii() or not stamp.isdigit()
            or int(stamp) <= time.time() or not body.code.isascii()
            or not hmac.compare_digest(reset_code(target, int(stamp)), body.code)):
        raise HTTPException(400, "Invalid or expired code")
    if not 8 <= len(body.password.encode()) <= 72:
        raise HTTPException(422, "Use 8 to 72 bytes")
    result = await db.execute(update(User).where(User.id == target.id, User.hashed_password == target.hashed_password)
                              .values(hashed_password=get_password_hash(body.password)))
    if not result.rowcount:
        raise HTTPException(409, "Code already used")
    await db.commit()
    return {"saved": True}
