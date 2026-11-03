import uuid
from datetime import datetime

from sqlalchemy import Column, DateTime, ForeignKey, String, Text
from sqlalchemy.orm import relationship

from app.shared.db import Base


class PermissionGroup(Base):
    __tablename__ = "permission_groups"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(80), unique=True, nullable=False)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

    permissions = relationship(
        "PermissionGroupPermission", cascade="all, delete-orphan", lazy="selectin"
    )
    members = relationship(
        "PermissionGroupMember", cascade="all, delete-orphan", lazy="selectin"
    )


class PermissionGroupPermission(Base):
    __tablename__ = "permission_group_permissions"

    group_id = Column(
        String, ForeignKey("permission_groups.id", ondelete="CASCADE"), primary_key=True
    )
    permission_key = Column(String(50), primary_key=True)


class PermissionGroupMember(Base):
    __tablename__ = "permission_group_members"

    group_id = Column(
        String, ForeignKey("permission_groups.id", ondelete="CASCADE"), primary_key=True
    )
    employee_id = Column(
        String, ForeignKey("employees.id", ondelete="CASCADE"), primary_key=True, index=True
    )
    added_at = Column(DateTime, default=datetime.utcnow, nullable=False)
