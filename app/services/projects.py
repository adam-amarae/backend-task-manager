from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.project import Project, ProjectMember
from app.models.user import User
from app.schemas.project import ProjectCreate, ProjectUpdate


EDITABLE_ROLES = {"owner", "admin"}


def create_project(
    db: Session,
    owner: User,
    project_data: ProjectCreate,
) -> Project:
    project = Project(
        name=project_data.name,
        description=project_data.description,
        owner_id=owner.id,
    )

    db.add(project)
    db.flush()

    membership = ProjectMember(
        project_id=project.id,
        user_id=owner.id,
        role="owner",
    )

    db.add(membership),
    db.commit()
    db.refresh(project)

    return project

def list_projects_for_user(
    db: Session,
    user: User,
    offset: int,
    limit: int,
) -> list[Project]:
    statement = (
        select(Project)
        .join(
            ProjectMember,
            ProjectMember.project_id == Project.id,
        )
        .where(ProjectMember.user_id == user.id)
        .order_by(Project.created_at.desc())
        .offset(offset)
        .limit(limit)
    )

    return list(db.scalars(statement).all())

def get_project_membership_or_404(
    db: Session,
    project_id: UUID,
    user_id: UUID, 
) -> ProjectMember:
    membership = db.scalar(
        select(ProjectMember).where(
            ProjectMember.project_id == project_id,
            ProjectMember.user_id == user_id,
        )
    )

    if membership is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found.",
        )

    return membership


def get_project_for_member_or_404(
    db: Session,
    project_id: UUID,
    user: User,
) -> Project:
    get_project_membership_or_404(
        db=db,
        project_id=project_id,
        user_id=user.id,
    )

    project = db.get(Project, project_id)

    if project is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found.",
        )

    return project


def update_project(
    db: Session,
    project: Project,
    membership: ProjectMember,
    project_data: ProjectUpdate,
) -> Project:
    if membership.role not in EDITABLE_ROLES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to edit this project.",
        )

    update_data = project_data.model_dump(exclude_unset=True)

    if not update_data:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="At least one field must be provided.",
        )

    for field_name, value in update_data.items():
        setattr(project, field_name, value)

    db.commit()
    db.refresh(project)

    return project


def delete_project(
    db: Session,
    project: Project,
    membership: ProjectMember,
) -> None:
    if membership.role != "owner":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the project owner can delete this project.",
        )


    db.delete(project)
    db.commit()

