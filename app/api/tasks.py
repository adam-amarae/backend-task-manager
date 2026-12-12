from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response, status, HTTPException
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.db.session import get_db
from app.models.project import ProjectMember
from app.models.user import User
from app.schemas.task import TaskCreate, TaskResponse, TaskUpdate
from app.services.tasks import (
    create_project_task,
    delete_project_task,
    get_project_task,
    list_project_tasks,
    update_project_task,
)


router = APIRouter(
    prefix="/api/v1/projects/{project_id}/tasks",
    tags=["Tasks"],
)

@router.post(
    "",
    response_model=TaskResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_task(
    project_id: UUID,
    task_data: TaskCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return create_project_task(
        db=db,
        project_id=project_id,
        requester_id=current_user.id,
        task_data=task_data,
    )

@router.get(
    "",
    response_model=list[TaskResponse],
)
def list_tasks(
    project_id: UUID,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    task_status: Annotated[
        str | None,
        Query(alias="status", pattern="^(todo|in_progress|done)$"),
    ] = None,
    priority: Annotated[
        str | None,
        Query(pattern="^(low|medium|high|urgent)$"),
    ] = None,
    assignee_id: UUID | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
): 
    return list_project_tasks(
        db=db,
        project_id=project_id,
        requester_id=current_user.id,
        offset=offset,
        limit=limit,
        task_status=task_status,
        task_priority=priority,
        assignee_id=assignee_id,
    )


@router.get(
    "/{task_id}",
    response_model=TaskResponse,
)
def get_task(
    project_id: UUID,
    task_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return get_project_task(
        db=db,
        project_id=project_id,
        task_id=task_id,
        requester_id=current_user.id,
    )


@router.patch(
    "/{task_id}",
    response_model=TaskResponse,
)
def update_task(
    project_id: UUID,
    task_id: UUID,
    task_data: TaskUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    task = get_project_task(
        db=db,
        project_id=project_id,
        task_id=task_id,
        requester_id=current_user.id,
    )

    return update_project_task(
        db=db,
        task=task,
        task_data=task_data,
    )


@router.delete(
    "/{task_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_task(
    project_id: UUID,
    task_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Response:
    task = get_project_task(
        db=db,
        project_id=project_id,
        task_id=task_id,
        requester_id=current_user.id,
    )

    membership = db.get(
        ProjectMember,
        {
            "project_id": project_id,
            "user_id": current_user.id,
        },
    )

    if membership is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found.",
        )

    delete_project_task(
        db=db,
        task=task,
        requester_membership=membership,
    )

    return Response(status_code=status.HTTP_204_NO_CONTENT)