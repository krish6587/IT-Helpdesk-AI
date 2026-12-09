from datetime import datetime, date
from uuid import uuid4
from sqlalchemy import ForeignKey, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from db.operations import OperationsBase


class Membership(OperationsBase):
    __tablename__ = "department_members"
    user_id: Mapped[str] = mapped_column(primary_key=True)
    department: Mapped[str] = mapped_column(index=True)


class Asset(OperationsBase):
    __tablename__ = "assets"
    serial: Mapped[str] = mapped_column(primary_key=True)
    kind: Mapped[str]
    model: Mapped[str]
    owner: Mapped[str | None] = mapped_column(index=True)
    condition: Mapped[str] = mapped_column(default="Good")
    expiry: Mapped[date | None]


class Request(OperationsBase):
    __tablename__ = "service_requests"
    id: Mapped[str] = mapped_column(primary_key=True, default=lambda: str(uuid4()))
    employee: Mapped[str] = mapped_column(index=True)
    department: Mapped[str]
    kind: Mapped[str]
    reason: Mapped[str] = mapped_column(Text)
    priority: Mapped[str]
    status: Mapped[str] = mapped_column(index=True)
    created: Mapped[datetime] = mapped_column(default=datetime.utcnow)
    due: Mapped[date]
    asset: Mapped[str | None] = mapped_column(ForeignKey("assets.serial"))
    active_key: Mapped[str | None] = mapped_column(unique=True)


class Task(OperationsBase):
    __tablename__ = "employee_tasks"
    __table_args__ = (UniqueConstraint("request_id", "position"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    request_id: Mapped[str] = mapped_column(ForeignKey("service_requests.id"))
    position: Mapped[int]
    title: Mapped[str]
    team: Mapped[str]
    owner: Mapped[str | None]
    evidence: Mapped[str | None]


class Event(OperationsBase):
    __tablename__ = "workflow_events"
    id: Mapped[int] = mapped_column(primary_key=True)
    request_id: Mapped[str] = mapped_column(ForeignKey("service_requests.id"), index=True)
    actor: Mapped[str]
    recipient: Mapped[str] = mapped_column(index=True)
    message: Mapped[str]
    created: Mapped[datetime] = mapped_column(default=datetime.utcnow)
    seen: Mapped[bool] = mapped_column(default=False)



class OnboardingLink(OperationsBase):
    __tablename__ = "onboarding_links"
    request_id: Mapped[str] = mapped_column(ForeignKey("service_requests.id"), primary_key=True)
    employee_id: Mapped[str] = mapped_column(index=True)
