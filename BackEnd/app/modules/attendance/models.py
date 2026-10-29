import uuid
from datetime import date, datetime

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
    created_at = Column(
        DateTime,
        nullable=False,
        default=datetime.utcnow,
    )