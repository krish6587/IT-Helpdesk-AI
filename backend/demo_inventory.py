from datetime import date
from sqlalchemy import select
from db.workflows import Asset


async def seed_inventory(db, *, only_if_empty=False):
    if only_if_empty and await db.scalar(select(Asset.serial).limit(1)) is not None:
        return
    for i in range(190):
        serial = f"NX-{i+1:04}"
        if not only_if_empty and await db.get(Asset, serial):
            continue
        kind, model = ("Software licence", "Office suite") if i >= 150 else [
            ("Laptop", "ThinkPad E14"), ("Desktop", "OptiPlex"), ("Monitor", "P2422H"),
            ("Keyboard", "K120"), ("Headset", "H390"), ("Mobile", "Galaxy A35")][i % 6]
        db.add(Asset(serial=serial, kind=kind, model=model, expiry=date(2028, 12, 31)))
