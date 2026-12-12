from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.project import ProjectMember
from app.models.user import User
from app.schemas.project_member import (
    AssignableProjectRole,
    ProjectMemberAdd,
    ProjectMemberResponse
)


def _get_requester_membership(
    db: Session,
    project_id: UUID,
    requester_id: UUID,
) -> ProjectMember:
    membership = db.get(
        ProjectMember,
        {
            "project_id": project_id,
            "user_id": requester_id,
        },
    )

    if membership is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found."
        )

    return membership

def _require_manager(membership: ProjectMember) -> None:
    if membership.role not in {"owner", "admin"}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to manage project members."
        )

def _get_member_or_404(
    db: Session,
    project_id: UUID,
    user_id: UUID,
) -> ProjectMember:
    membership = db.get(
        ProjectMember,
        {
            "project_id": project_id,
            "user_id": user_id,
        },
    )

    if membership is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project member not found.",
        )

    return membership

def _to_response(
    membership: ProjectMember,
    user: User,
) -> ProjectMemberResponse:
    return ProjectMemberResponse(
       user_id=user.id,
       email=user.email,
       full_name=user.full_name,
       role=membership.role,
       joined_at=membership.joined_at,
    )

def list_project_members(
    db: Session,
    project_id: UUID,
    requester_id: UUID,
) -> list[ProjectMemberResponse]:
    _get_requester_membership(
        db=db,
        project_id=project_id,
        requester_id=requester_id,
    )

    rows = db.execute(
        select(ProjectMember, User)
        .join(User, User.id == ProjectMember.user_id)
        .where(ProjectMember.project_id == project_id)
        .order_by(ProjectMember.joined_at, User.email)
    ).all()

    return [
        _to_response(membership, user)
        for membership, user in rows
    ]

def add_project_member(
    db: Session,
    project_id: UUID,
    requester_id: UUID,
    member_data: ProjectMemberAdd,
) -> ProjectMemberAdd:
    requester_membership = _get_requester_membership(
        db=db,
        project_id=project_id,
        requester_id=requester_id,
    )

    _require_manager(requester_membership)

    if (
        requester_membership.role == "admin"
        and member_data.role == "admin"
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the project owner can add admins."
        )

    email = str(member_data.email).lower()

    user = db.scalar(
        select(User).where(
            User.email == email,
            User.is_active.is_(True),
        )
    )

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Activate user not found.",
        )

    existing_membership = db.get(
        ProjectMember,
        {
            "project_id": project_id,
            "user_id": user.id,
        },
    )

    if existing_membership is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User is already a project member.",
        )

    membership = ProjectMember(
        project_id=project_id,
        user_id=user.id,
        role=member_data.role,
    )

    db.add(membership)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User is already a project member.",
        ) from None

    db.refresh(membership)

    return _to_response(membership, user)

def update_project_member_role(
    db: Session,
    project_id: UUID,
    requester_id: UUID,
    target_user_id: UUID,
    new_role: AssignableProjectRole,
) -> ProjectMemberResponse:
    requester_membership = _get_requester_membership(
        db=db,
        project_id=project_id,
        requester_id=requester_id,
    )

    if requester_membership.role != "owner":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the project owner can change member roles.",
        )

    target_membership = _get_member_or_404(
        db=db,
        project_id=project_id,
        user_id=target_user_id,
    )

    if target_membership.role == "owner":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Ownership cannot be changed through this endpoint.",
        )

    user = db.get(User, target_user_id)

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project member not found.",
        )

    target_membership.role = new_role
    db.commit()
    db.refresh(target_membership)

    return _to_response(target_membership, user)


def remove_project_member(
    db: Session,
    project_id: UUID,
    requester_id: UUID,
    target_user_id: UUID,
) -> None:
    requester_membership = _get_requester_membership(
        db=db,
        project_id=project_id,
        requester_id=requester_id,
    )
    _require_manager(requester_membership)

    target_membership = _get_member_or_404(
        db=db,
        project_id=project_id,
        user_id=target_user_id,
    )

    if target_membership.role == "owner":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The project owner cannot be removed.",
        )

    if (
        requester_membership.role == "admin"
        and target_membership.role != "member"
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admins can only remove regular members.",
        )

    db.delete(target_membership)
    db.commit()