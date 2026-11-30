from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.modules.audit import record_audit
from app.modules.people.models import Employee
from app.modules.permissions.catalog import (
    ALL_PERMISSIONS,
    PERMISSIONS,
    default_permissions_for_role,
)
from app.modules.permissions.models import (
    PermissionGroup,
    PermissionGroupMember,
    PermissionGroupPermission,
)
from app.modules.permissions.schemas import (
    GroupCreate,
    GroupMember,
    GroupResponse,
    GroupUpdate,
)


def effective_permissions(db: Session, user: dict) -> frozenset[str]:
    """Admin tem tudo; quem está em grupos soma as permissões deles;
    quem não está em nenhum grupo fica com o padrão do papel."""
    role = str(user.get("role", "")).lower()
    if role == "admin":
        return ALL_PERMISSIONS

    memberships = (
        db.query(PermissionGroupMember)
        .filter(PermissionGroupMember.employee_id == user["user_id"])
        .all()
    )
    if not memberships:
        return default_permissions_for_role(role)

    group_ids = [membership.group_id for membership in memberships]
    rows = (
        db.query(PermissionGroupPermission.permission_key)
        .filter(PermissionGroupPermission.group_id.in_(group_ids))
        .all()
    )
    # Chaves que saíram do catálogo deixam de valer.
    return frozenset(key for (key,) in rows if key in PERMISSIONS)


def to_response(db: Session, group: PermissionGroup) -> GroupResponse:
    member_ids = [member.employee_id for member in group.members]
    employees = (
        db.query(Employee).filter(Employee.id.in_(member_ids)).all()
        if member_ids else []
    )
    return GroupResponse(
        id=group.id,
        name=group.name,
        description=group.description,
        permissions=sorted(
            p.permission_key for p in group.permissions if p.permission_key in PERMISSIONS
        ),
        members=[
            GroupMember(id=e.id, full_name=e.full_name, email=e.email)
            for e in sorted(employees, key=lambda e: e.full_name)
        ],
        created_at=group.created_at,
        updated_at=group.updated_at,
    )


def get_group_or_404(db: Session, group_id: str) -> PermissionGroup:
    group = db.get(PermissionGroup, group_id)
    if group is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Grupo não encontrado.")
    return group


def ensure_unique_name(db: Session, name: str, group_id: str | None = None):
    query = db.query(PermissionGroup).filter(PermissionGroup.name.ilike(name))
    if group_id:
        query = query.filter(PermissionGroup.id != group_id)
    if query.first():
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Já existe um grupo com este nome."
        )


def group_state(group: PermissionGroup) -> dict:
    return {
        "name": group.name,
        "description": group.description,
        "permissions": sorted(p.permission_key for p in group.permissions),
        "members": sorted(m.employee_id for m in group.members),
    }


def list_groups(db: Session) -> list[PermissionGroup]:
    return db.query(PermissionGroup).order_by(PermissionGroup.name).all()


def create_group(db: Session, payload: GroupCreate) -> PermissionGroup:
    ensure_unique_name(db, payload.name)
    group = PermissionGroup(
        name=payload.name,
        description=payload.description,
        permissions=[
            PermissionGroupPermission(permission_key=key)
            for key in payload.permissions
        ],
    )
    db.add(group)
    db.flush()
    record_audit(db, "permissions.group.created", "permission_group", group.id, None, group_state(group))
    db.commit()
    db.refresh(group)
    return group


def update_group(db: Session, group_id: str, payload: GroupUpdate) -> PermissionGroup:
    group = get_group_or_404(db, group_id)
    before = group_state(group)
    changes = payload.model_dump(exclude_unset=True)
    if changes.get("name"):
        ensure_unique_name(db, changes["name"], group_id)
        group.name = changes["name"]
    if "description" in changes:
        group.description = changes["description"]
    after = group_state(group)
    if before != after:
        record_audit(db, "permissions.group.updated", "permission_group", group.id, before, after)
    db.commit()
    db.refresh(group)
    return group


def delete_group(db: Session, group_id: str) -> None:
    group = get_group_or_404(db, group_id)
    record_audit(db, "permissions.group.deleted", "permission_group", group.id, group_state(group), None)
    db.delete(group)
    db.commit()


def set_permissions(db: Session, group_id: str, keys: list[str]) -> PermissionGroup:
    group = get_group_or_404(db, group_id)
    before = group_state(group)
    group.permissions = [PermissionGroupPermission(permission_key=key) for key in keys]
    after = group_state(group)
    if before != after:
        record_audit(db, "permissions.group.permissions_updated", "permission_group", group.id, before, after)
    db.commit()
    db.refresh(group)
    return group


def add_permission(db: Session, group_id: str, key: str) -> PermissionGroup:
    group = get_group_or_404(db, group_id)
    if key not in {p.permission_key for p in group.permissions}:
        before = group_state(group)
        group.permissions.append(PermissionGroupPermission(permission_key=key))
        record_audit(db, "permissions.group.permission_added", "permission_group", group.id, before, group_state(group))
        db.commit()
        db.refresh(group)
    return group


def remove_permission(db: Session, group_id: str, key: str) -> PermissionGroup:
    group = get_group_or_404(db, group_id)
    before = group_state(group)
    group.permissions = [p for p in group.permissions if p.permission_key != key]
    after = group_state(group)
    if before != after:
        record_audit(db, "permissions.group.permission_removed", "permission_group", group.id, before, after)
    db.commit()
    db.refresh(group)
    return group


def add_member(db: Session, group_id: str, employee_id: str) -> PermissionGroup:
    group = get_group_or_404(db, group_id)
    if db.get(Employee, employee_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Colaborador não encontrado.")
    if employee_id not in {m.employee_id for m in group.members}:
        before = group_state(group)
        group.members.append(PermissionGroupMember(employee_id=employee_id))
        record_audit(db, "permissions.group.member_added", "permission_group", group.id, before, group_state(group))
        db.commit()
        db.refresh(group)
    return group


def remove_member(db: Session, group_id: str, employee_id: str) -> PermissionGroup:
    group = get_group_or_404(db, group_id)
    if employee_id not in {m.employee_id for m in group.members}:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, "Colaborador não faz parte deste grupo."
        )
    before = group_state(group)
    group.members = [m for m in group.members if m.employee_id != employee_id]
    record_audit(db, "permissions.group.member_removed", "permission_group", group.id, before, group_state(group))
    db.commit()
    db.refresh(group)
    return group


def has_permission(db: Session, user: dict, key: str) -> bool:
    return key in effective_permissions(db, user)
