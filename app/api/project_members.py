from uuid import UUID

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.project_member import (
    ProjectMemberAdd,
    ProjectMemberResponse,
    ProjectMemberRoleUpdate,
)
from app.services.project_member import (
    add_project_member,
    list_project_members,
    remove_project_member,
    update_project_member_role,
)

router = APIRouter(
    prefix="/api/v1/projects/{project_id}/members",
    tags=["Project Members"],
)

@router.get(
    "",
    response_model=list[ProjectMemberResponse],
)
def get_project_members(
    project_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return list_project_members(
        db=db,
        project_id=project_id,
        requester_id=current_user.id,
    )

@router.post(
    "",
    response_model=ProjectMemberResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_member(
    project_id: UUID,
    member_data: ProjectMemberAdd,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return add_project_member(
        db=db,
        project_id=project_id,
        requester_id=current_user.id,
        member_data=member_data,
    )

@router.patch(
    "/{user_id}",
    response_model=ProjectMemberResponse,
)
def change_member_role(
    project_id: UUID,
    user_id: UUID,
    role_data: ProjectMemberRoleUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return update_project_member_role(
        db=db,
        project_id=project_id,
        requester_id=current_user.id,
        target_user_id=user_id,
        new_role=role_data.role,
    )

@router.delete(
    "/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def remove_member(
    project_id: UUID,
    user_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Response:
    remove_project_member(
        db=db,
        project_id=project_id,
        requester_id=current_user.id,
        target_user_id=user_id,
    )

    return Response(status_code=status.HTTP_204_NO_CONTENT)
