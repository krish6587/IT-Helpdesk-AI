from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, Integer, String, Text, text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from datetime import datetime


class OperationsBase(DeclarativeBase):
    pass


class Service(OperationsBase):
    __tablename__ = "monitored_services"
    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    status: Mapped[str] = mapped_column(String(20), default="Unknown")
    consecutive_failures: Mapped[int] = mapped_column(default=0)
    maintenance: Mapped[bool] = mapped_column(default=False)
    last_check_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_success_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class HealthCheck(OperationsBase):
    __tablename__ = "service_health_checks"
    __table_args__ = (Index("ix_service_checks_time", "service_id", "checked_at"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    service_id: Mapped[str] = mapped_column(ForeignKey("monitored_services.id"))
    checked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(20))
    response_ms: Mapped[int | None]
    healthy: Mapped[bool | None]
    detail: Mapped[str] = mapped_column(String(100))


class Incident(OperationsBase):
    __tablename__ = "service_incidents"
    __table_args__ = (
        Index("uq_active_service_incident", "service_id", unique=True,
              postgresql_where=text("recovered_at IS NULL")),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    service_id: Mapped[str] = mapped_column(ForeignKey("monitored_services.id"))
    severity: Mapped[str] = mapped_column(String(2))
    opened_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    recovered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    opening_check_id: Mapped[int] = mapped_column(ForeignKey("service_health_checks.id"))
    recovery_check_id: Mapped[int | None] = mapped_column(ForeignKey("service_health_checks.id"))


class Complaint(OperationsBase):
    __tablename__ = "service_complaints"
    incident_id: Mapped[int] = mapped_column(ForeignKey("service_incidents.id"), primary_key=True)
    employee_id: Mapped[str] = mapped_column(String, primary_key=True)
    description: Mapped[str] = mapped_column(Text)
    reported_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class ToolExecution(OperationsBase):
    __tablename__ = "assistant_tool_executions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[str] = mapped_column(String, index=True)
    tool: Mapped[str] = mapped_column(String(40))
    outcome: Mapped[str] = mapped_column(String(20))
    executed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class DemoOrder(OperationsBase):
    __tablename__ = "demo_orders"
    __table_args__ = (CheckConstraint("amount_minor > 0", name="ck_demo_order_amount"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    amount_minor: Mapped[int]
    status: Mapped[str] = mapped_column(String(20))
    processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class DemoPayment(OperationsBase):
    __tablename__ = "demo_payments"
    __table_args__ = (CheckConstraint("amount_minor > 0", name="ck_demo_payment_amount"),)
    order_id: Mapped[str] = mapped_column(ForeignKey("demo_orders.id"), primary_key=True)
    amount_minor: Mapped[int]
    status: Mapped[str] = mapped_column(String(20))
    paid_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)


class RecoveryCase(OperationsBase):
    __tablename__ = "demo_recovery_cases"
    order_id: Mapped[str] = mapped_column(ForeignKey("demo_orders.id"), primary_key=True)
    detected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    amount_minor: Mapped[int]
    approved_by: Mapped[str | None]
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    executed_by: Mapped[str | None]
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
