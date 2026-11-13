import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    Float,
    ForeignKey,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from app.modules.people.models import Employee
from app.shared.db import Base


class AttendanceOccurrence(Base):
    __tablename__ = "attendance_occurrences"

    id = Column(
        String,
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )
    employee_id = Column(
        String,
        ForeignKey("employees.id"),
        nullable=False,
        index=True,
    )
    occurrence_date = Column(Date, nullable=False, index=True)
    occurrence_type = Column(String(30), nullable=False)
    duration_hours = Column(Float, nullable=False)
    is_justified = Column(Boolean, nullable=False, default=False)
    notes = Column(Text, nullable=True)
    # Quem lançou; fica vazio nas ocorrências antigas.
    registered_by_id = Column(
        String,
        ForeignKey("employees.id", ondelete="SET NULL"),
        nullable=True,
    )
    created_at = Column(
        DateTime,
        nullable=False,
        default=datetime.utcnow,
    )

    employee = relationship(Employee, foreign_keys=[employee_id], lazy="joined")
    registered_by = relationship(Employee, foreign_keys=[registered_by_id], lazy="joined")
