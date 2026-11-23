import uuid
from datetime import datetime
from sqlalchemy import Column, String, Boolean, DateTime, Date, Float, ForeignKey, Integer, Index
from sqlalchemy.orm import relationship

from app.modules.areas.models import Area
from app.shared.db import Base

class Employee(Base):
    __tablename__ = "employees"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    full_name = Column(String, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)  # Mapeia a 'password' tratada com hash
    auth_version = Column(Integer, default=0, nullable=False)
    cpf = Column(String, unique=True, nullable=False)
    phone = Column(String, nullable=True)
    department = Column(String, nullable=True)
    position = Column(String, nullable=True)
    birth_date = Column(Date, nullable=True)
    admission_date = Column(Date, nullable=True)
    role = Column(String, default="employee", nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    monthly_working_hours = Column(Float, nullable=True)
    area_id = Column(
        String, ForeignKey("areas.id", ondelete="SET NULL"), nullable=True, index=True
    )
    # Supervisor direto. A árvore do organograma sai daqui.
    manager_id = Column(
        String, ForeignKey("employees.id", ondelete="SET NULL"), nullable=True, index=True
    )

    area = relationship(Area, lazy="joined")

    @property
    def area_name(self):
        return self.area.name if self.area else None


class EmployeeOrganizationHistory(Base):
    __tablename__ = "employee_organization_history"
    __table_args__ = (
        Index("ix_employee_org_history_employee_at", "employee_id", "effective_at"),
    )

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    employee_id = Column(
        String, ForeignKey("employees.id", ondelete="CASCADE"), nullable=False
    )
    area_id = Column(String, nullable=True)
    area_name = Column(String, nullable=True)
    manager_id = Column(String, nullable=True)
    is_active = Column(Boolean, nullable=False)
    effective_at = Column(DateTime, nullable=False, index=True)
