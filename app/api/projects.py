from uuid import UUID

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.project import (
    ProjectCreate,
    ProjectResponse,
    ProjectUpdate,
)
from app.services.projects import (
    create_project,
    delete_project,
    get_project_membership_or_404,
    get_project_for_member_or_404,
    list_projects_for_user,
    update_project,
)

"""Creating project routes"""

router = APIRouter(
    prefix="/api/v1/projects",
    tags=["Projects"],
    )

@router.post(
    "",
    response_model=ProjectResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_new_project(
    project_data: ProjectCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return create_project(
        db=db,
        owner=current_user,
        project_data=project_data,
    )


@router.get(
    "",
    response_model=list[ProjectResponse],
)
def list_my_projects(
    offset: int = 0,
    limit: int = 20,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    safe_offset = max(offset, 0)
    safe_limit = min(max(limit, 1), 100)

    return list_projects_for_user(
        db=db,
        user=current_user,
        offset=safe_offset,
        limit=safe_limit,
    )

@router.get(
    "/{project_id}",
    response_model=ProjectResponse,
)
def get_project(
    project_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return get_project_for_member_or_404(
        db=db,
        project_id=project_id,
        user=current_user,
    )

@router.patch(
    "/{project_id}",
    response_model=ProjectResponse,
)
def update_existing_project(
    project_id: UUID,
    project_data: ProjectUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = get_project_for_member_or_404(
        db=db,
        project_id=project_id,
        user=current_user,
    )

    membership = get_project_membership_or_404(
        db=db,
        project_id=project_id,
        user_id=current_user.id,
    )

    return update_project(
        db=db,
        project=project,
        membership=membership,
        project_data=project_data,
    )

@router.delete(
    "/{project_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_existing_project(
    project_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Response:
    project = get_project_for_member_or_404(
        db=db,
        project_id=project_id,
        user=current_user,
    )

    membership = get_project_membership_or_404(
        db=db,
        project_id=project_id,
        user_id=current_user.id,
    )

    delete_project(
        db=db,
        project=project,
        membership=membership,
    )

    return Response(status_code=status.HTTP_204_NO_CONTENT)