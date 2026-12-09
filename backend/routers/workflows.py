from datetime import date
from typing import Literal
from services.mail import deliver
from fastapi import BackgroundTasks, APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select, update

from db.database import User, get_db
from db.workflows import OnboardingLink, Asset, Request, Task, Event, Membership
from services.workflows import link_employee, CATALOG, STAFF, department, submit, transition
from utils.auth import get_current_user, get_current_admin
from services.sla import Policy, Alert, policies

router = APIRouter()


class Submission(BaseModel):
    kind: str
    reason: str = Field(min_length=5, max_length=1000)
    priority: Literal["P1", "P2", "P3", "P4"] = "P3"
    employee_id: str | None = None
    due: date | None = None


class Action(BaseModel):
    action: Literal["approve", "reject", "complete", "task", "comment"]
    note: str = Field(default="", max_length=1000)
    serial: str = ""
    task_id: int | None = None


@router.get("")
async def dashboard(db=Depends(get_db), user=Depends(get_current_user)):
    dept = await department(db, user)
    query = select(Request)
    if user.role == "manager" and dept != "Unassigned":
        query = query.where(Request.department == dept)
    elif user.role not in STAFF:
        query = query.where(Request.employee == user.id)
    requests = list(await db.scalars(query.order_by(Request.created.desc())))
    ids = [r.id for r in requests]
    assets = select(Asset)
    if user.role not in STAFF:
        assets = assets.where(Asset.owner == user.id)
    events = select(Event).order_by(Event.id.desc())
    names = dict((await db.execute(select(User.id, User.name).where(
        User.id.in_([r.employee for r in requests])))).all())
    alerts = list(await db.scalars(select(Alert).where(Alert.recipient == user.id)
                  .order_by(Alert.created.desc()).limit(100)))
    candidates = []
    if user.role in ("admin", "manager"):
        q = select(User.id, User.name, User.email).where(User.role == "user")
        if user.role == "manager":
            q = q.join(Membership, Membership.user_id == User.id).where(Membership.department == dept)
        candidates = [dict(row) for row in (await db.execute(q.order_by(User.name))).mappings()]
    linked = dict((await db.execute(select(OnboardingLink.request_id, User.name).join(
        User, User.id == OnboardingLink.employee_id).where(OnboardingLink.request_id.in_(ids)))).all())
    return dict(candidates=candidates, linked=linked, alerts=alerts, policies=await policies(db), department=dept, catalog=CATALOG, requests=requests, names=names,
                assets=list(await db.scalars(assets.order_by(Asset.serial))),
                tasks=list(await db.scalars(select(Task).where(Task.request_id.in_(ids)).order_by(Task.position))),
                timeline=list(await db.scalars(events.join(Request).where(
                    Event.request_id.in_(ids), Event.recipient == Request.employee))),
                notifications=list(await db.scalars(events.where(Event.recipient == user.id).limit(100))))


@router.post("")
async def create(body: Submission, background: BackgroundTasks, db=Depends(get_db), user=Depends(get_current_user)):
    req = await submit(db, user, **body.model_dump(exclude={"employee_id"}))
    if body.employee_id and body.kind == "Employee onboarding":
        await link_employee(db, user, req, body.employee_id)
    await db.commit()
    background.add_task(deliver, user.email, req.status)
    return req


@router.post("/read")
async def read(db=Depends(get_db), user=Depends(get_current_user)):
    await db.execute(update(Alert).where(Alert.recipient == user.id).values(seen=True))
    await db.execute(update(Event).where(Event.recipient == user.id).values(seen=True))
    await db.commit()
    return {"read": True}


class Target(BaseModel):
    priority: Literal["Critical", "High", "Medium", "Low"]
    response: int = Field(gt=0, le=43200)
    resolution: int = Field(gt=0, le=43200)


@router.post("/policy")
async def policy(body: Target, db=Depends(get_db), user=Depends(get_current_admin)):
    if body.resolution < body.response:
        raise HTTPException(422, "Resolution target must follow the response target")
    await db.merge(Policy(**body.model_dump()))
    await db.commit()
    return {"saved": True}


@router.get("/people")
async def people(db=Depends(get_db), user=Depends(get_current_admin)):
    rows = await db.execute(select(User.id, User.name, User.email, User.role, Membership.department)
                            .outerjoin(Membership, Membership.user_id == User.id).order_by(User.name))
    return [dict(row) for row in rows.mappings()]


class Assignment(BaseModel):
    role: Literal["user", "manager", "agent", "admin"]
    department: Literal["Engineering", "Human Resources", "Finance", "Sales", "Operations", "IT Support"]


@router.put("/people/{person_id}")
async def assign(person_id: str, body: Assignment, db=Depends(get_db), user=Depends(get_current_admin)):
    if person_id == user.id:
        raise HTTPException(409, "Another administrator must change your access")
    person = await db.get(User, person_id, with_for_update=True)
    if not person:
        raise HTTPException(404, "Employee not found")
    person.role = body.role
    await db.merge(Membership(user_id=person.id, department=body.department))
    await db.execute(update(Request).where(Request.employee == person.id,
                     Request.department == "Unassigned", Request.active_key.is_not(None))
                     .values(department=body.department))
    await db.commit()
    return {"saved": True}


@router.post("/{request_id}")
async def act(request_id: str, body: Action, background: BackgroundTasks, db=Depends(get_db), user=Depends(get_current_user)):
    await transition(db, user, request_id, body.action, body.note.strip(), body.serial, body.task_id)
    req = await db.get(Request, request_id)
    address = await db.scalar(select(User.email).where(User.id == req.employee))
    await db.commit()
    background.add_task(deliver, address, req.status)
    return {"updated": True}



class LinkEmployee(BaseModel):
    employee_id: str


@router.post("/{request_id}/employee")
async def attach(request_id: str, body: LinkEmployee, db=Depends(get_db), user=Depends(get_current_user)):
    req = await db.get(Request, request_id, with_for_update=True)
    if not req:
        raise HTTPException(404, "Request unavailable")
    await link_employee(db, user, req, body.employee_id)
    await db.commit()
    return {"linked": True}
