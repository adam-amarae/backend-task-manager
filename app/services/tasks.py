from uuid import UUID # Universally Unique Identifier
# Randomly generated 128-bit number, purposfully long to avoid duplicates
from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session # The connection between database and application

from app.models.project import ProjectMember
from app.models.task import Task
from app.models.user import User
from app.schemas.task import TaskCreate, TaskUpdate

""" Methods meant for internal use only """

# Look for specific project - if project not found return 404
def _get_project_membership_or_404(
    db: Session, 
    project_id: UUID,
    user_id: UUID,
) -> ProjectMember:
    membership = db.get(
        ProjectMember,
        {
            "project_id": project_id,
            "user_id": user_id
        },
    )

    if membership is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found.",
        )

    return membership

# Check authorization
def _validate_assignee(
    db: Session,
    project_id: UUID,
    assignee_id: UUID | None,
) -> None:
    if assignee_id is None:
        return

    assignee = db.scalar(
        select(User)
        .join(
            ProjectMember,
            ProjectMember.user_id == User.id,
        )
        .where(
            ProjectMember.project_id == project_id,
            ProjectMember.user_id == assignee_id,
            User.is_active.is_(True),
        )
    )

    if assignee is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Assignee must be an active member of this project.",
        )

def list_project_tasks(
    db: Session,
    project_id: UUID,
    requester_id: UUID,
    offset: int,
    limit: int,
    task_status: str | None = None,
    task_priority: str | None = None,
    assignee_id: UUID | None = None,
) -> list[Task]:
    _get_project_membership_or_404(
        db=db,
        project_id=project_id,
        user_id=requester_id,
    )

    statement = select(Task).where(Task.project_id == project_id)

    if task_status is not None:
        statement = statement.where(Task.status == task_status)

    if task_priority is not None:
        statement = statement.where(Task.priority == task_priority)

    if assignee_id is not None:
        statement = statement.where(Task.assignee_id == assignee_id)

    statement = (
        statement
        .order_by(Task.created_at.desc())
        .offset(offset)
        .limit(limit)
    )

    return list(db.scalars(statement).all())


def create_project_task(
    db: Session,
    project_id: UUID, # What project does the task belong to?
    requester_id: User, # Who's asking?
    task_data: TaskCreate, # The task
) -> Task:
    # Does project exist?
    _get_project_membership_or_404(
        db=db,
        project_id=project_id,
        user_id=requester_id,
    )

    # Is requester authorized to create task for this project?
    _validate_assignee(
        db=db,
        project_id=project_id,
        assignee_id=task_data.assignee_id,
    )

    task = Task(
        project_id=project_id,
        title=task_data.title,
        description=task_data.description,
        status=task_data.status,
        priority=task_data.priority,
        assignee_id=task_data.assignee_id,
        created_by_id=requester_id,
        due_date=task_data.due_date,
    )

    db.add(task)
    db.commit()
    db.refresh(task)

    return task


def get_project_task(
    db: Session,
    project_id: UUID,
    task_id: UUID,
    requester_id: UUID,
) -> Task:
    _get_project_membership_or_404(
        db=db,
        project_id=project_id,
        user_id=requester_id,
    )

    task = db.scalar(
        select(Task).where(
            Task.id == task_id,
            Task.project_id == project_id,
        )
    )

    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found.",
        )


    return task


def update_project_task(
    db: Session,
    task: Task,
    task_data: TaskUpdate,
) -> Task:
    update_data = task_data.model_dump(exclude_unset=True)

    if not update_data:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="At least one field must be provided.",
        )

    for required_field in ("title", "status", "priority"):
        if(
            required_field in update_data
            and update_data[required_field] is None
        ):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=f"{required_field} cannot be null.",
            )

        if "assignee" in update_data:
            _validate_assignee(
                db=db,
                project_id=task.project_id,
                assignee_id=update_data["assignee_id"],
            )

        for field_name, value in update_data.items():
            setattr(task, field_name, value)


        db.commit()
        db.refresh(task)

        return task


def delete_project_task(
    db: Session,
    task: Task,
    requester_membership: ProjectMember,
) -> None:
    if requester_membership.role not in {"owner", "admin"}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only project owners and admins can delete tasks.",
        )

    db.delete(task)
    db.commit()


