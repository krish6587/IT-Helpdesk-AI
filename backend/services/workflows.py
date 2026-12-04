from datetime import date, timedelta
from fastapi import HTTPException
from sqlalchemy import select, update, func
from sqlalchemy.exc import IntegrityError

from db.database import User
from db.workflows import Asset, Membership, Request, Task, Event

CATALOG = ["Laptop allocation", "Laptop replacement", "Software installation",
           "Software licence", "Project access", "Shared workspace access",
           "Email configuration", "Employee onboarding", "Employee offboarding",
           "Hardware maintenance", "Equipment return", "General IT assistance"]
INVENTORY = {"Laptop allocation": "Laptop", "Laptop replacement": "Laptop",
             "Software licence": "Software licence"}
CHECKLISTS = {
    "Employee onboarding": ["Manager approval", "Laptop allocation", "Email setup",
                            "Software allocation", "Project workspace", "Orientation documents", "IT verification"],
    "Employee offboarding": ["Manager approval", "Equipment return", "Licence release",
                             "Administrative follow-up", "IT verification"],
}
STAFF = ("agent", "admin")


async def department(db, user):
    member = await db.get(Membership, user.id)
    return member.department if member else "Unassigned"


async def stock(db, kind):
    return await db.scalar(select(func.count()).select_from(Asset).where(
        Asset.kind == kind, Asset.owner.is_(None), Asset.condition == "Good"))


async def log(db, request, user, message, role=None):
    recipients = {request.employee}
    if role:
        query = select(User.id).where(User.role == role)
        if role == "manager":
            query = query.join(Membership, Membership.user_id == User.id).where(
                Membership.department == request.department)
        recipients.update(await db.scalars(query))
    for recipient in recipients:
        db.add(Event(request_id=request.id, actor=user.id, recipient=recipient,
                     message=f"{request.kind} · {message}"))


async def submit(db, user, kind, reason, priority="P3", due=None):
    if kind not in CATALOG or len(reason.strip()) < 5:
        raise HTTPException(422, "Choose a service and enter a business justification")
    dept = await department(db, user)
    if kind in CHECKLISTS and user.role not in ("manager", "admin"):
        raise HTTPException(403, "Manager access required")
    if kind in INVENTORY and not await stock(db, INVENTORY[kind]):
        raise HTTPException(409, "No available inventory")
    status = "Pending" if kind in CATALOG[:6] else "Approved"
    if kind in CHECKLISTS:
        status = "In progress"
    req = Request(employee=user.id, department=dept, kind=kind, reason=reason.strip(),
                  priority=priority, due=due or date.today() + timedelta(days=3), status=status,
                  active_key=f"{user.id}:{kind}:{reason.strip().casefold()}")
    db.add(req)
    try:
        await db.flush()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(409, "An identical active request already exists")
    for position, title in enumerate(CHECKLISTS.get(kind, [])):
        team = "Manager" if title in ("Manager approval", "Orientation documents") else "IT Support"
        db.add(Task(request_id=req.id, position=position, title=title, team=team))
    await log(db, req, user, status, "manager" if status == "Pending" else "agent")
    return req


async def transition(db, user, request_id, action, note, serial, task_id):
    if db.get_bind().dialect.name == "sqlite":
        await db.execute(update(Request).where(Request.id == request_id).values(status=Request.status))
    req = await db.get(Request, request_id, with_for_update=True)
    if not req:
        raise HTTPException(404, "Request unavailable")
    manager = (user.role == "manager" and req.department != "Unassigned"
               and await department(db, user) == req.department)
    staff = user.role in STAFF
    if not (manager or staff or req.employee == user.id):
        raise HTTPException(403, "Access denied")
    if action == "comment" and note:
        await log(db, req, user, note)
        return
    if action in ("approve", "reject") and req.status == "Pending":
        if not (manager or user.role == "admin") or req.employee == user.id:
            raise HTTPException(403, "Independent approval required")
        if action == "reject" and not note:
            raise HTTPException(422, "Give a rejection reason")
        req.status = "Approved" if action == "approve" else "Rejected"
    elif action == "complete" and req.status == "Approved" and staff:
        if req.kind in INVENTORY:
            if req.kind == "Laptop replacement":
                old = await db.scalar(select(Asset).where(Asset.owner == req.employee,
                                      Asset.kind == "Laptop").with_for_update())
                if not old:
                    raise HTTPException(409, "No previous laptop assigned")
                old.owner = None
                old.condition = "Maintenance"
                note = f"Returned {old.serial}. {note}"
            result = await db.execute(update(Asset).where(Asset.serial == serial,
                Asset.kind == INVENTORY[req.kind], Asset.owner.is_(None),
                Asset.condition == "Good").values(owner=req.employee))
            if result.rowcount != 1:
                raise HTTPException(409, "Choose an available matching asset")
            req.asset = serial
            note = f"Allocated {serial}. {note}"
        elif req.kind in ("Equipment return", "Hardware maintenance"):
            asset = await db.get(Asset, serial, with_for_update=True)
            if not asset or asset.owner != req.employee:
                raise HTTPException(409, "Choose the employee's assigned equipment")
            asset.owner = None
            asset.condition = "Good" if req.kind == "Equipment return" else "Maintenance"
            req.asset = serial
            note = f"{serial} · {note}"
        elif not note:
            raise HTTPException(422, "Add completion evidence")
        req.status = "Completed"
    elif action == "task" and req.status == "In progress":
        tasks = list(await db.scalars(select(Task).where(Task.request_id == req.id,
                     Task.evidence.is_(None)).order_by(Task.position)))
        if not tasks or tasks[0].id != task_id or not note:
            raise HTTPException(409, "Complete the next task with evidence")
        task = tasks[0]
        if user.role != "admin" and not (manager if task.team == "Manager" else staff):
            raise HTTPException(403, "Assigned team required")
        task.owner, task.evidence = user.id, note
        note = f"{task.title} · {note}"
        if len(tasks) == 1:
            req.status = "Completed"
    else:
        raise HTTPException(409, "Action unavailable for this role or request state")
    if req.status in ("Completed", "Rejected"):
        req.active_key = None
    await log(db, req, user, f"{req.status} {note}", "agent" if req.status == "Approved" else None)

