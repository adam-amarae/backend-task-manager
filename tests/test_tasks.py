from fastapi.testclient import TestClient

OWNER = {
    "email": "task-owner@example.com",
    "password": "correct-horse-battery-staple",
    "full_name": "Task Owner",
}

MEMBER = {
    "email": "task-member@example.com",
    "password": "correct-horse-battery-staple",
    "full_name": "Task Member",
}

NON_MEMBER = {
    "email": "task-outsider@example.com",
    "password": "correct-horse-battery-staple",
    "full_name": "Task Outsider",
}

def register_and_login(
    client: TestClient,
    user: dict[str, str],
) -> str:
    registration = client.post(
        "/api/v1/users",
        json=user,
    )
    assert registration.status_code == 201

    login = client.post(
        "/api/v1/auth/login",
        data={
            "username": user["email"],
            "password": user["password"],
        },
    )
    assert login.status_code == 200

    return login.json()["access_token"]

def authorize(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}

def create_project(
    client: TestClient,
    owner_token: str,
) -> dict:
    response = client.post(
        "/api/v1/projects",
        headers=authorize(owner_token),
        json={"name": "Test Tasks"},
    )
    assert response.status_code == 201
    return response.json()


def add_member(
    client: TestClient,
    owner_token: str,
    project_id: str,
    email: str,
) -> None:
    response = client.post(
        f"/api/v1/projects/{project_id}/members",
        headers=authorize(owner_token),
        json={"email": email}
    )
    assert response.status_code == 201


def create_task(
    client: TestClient,
    token: str,
    project_id: str,
    payload: dict | None = None,
) -> dict:
    response = client.post(
        f"/api/v1/projects/{project_id}/tasks",
        headers=authorize(token),
        json=payload or {"title": "Implement task endpoint"},
    )
    assert response.status_code == 201
    return response.json()

def test_member_can_create_task_and_list_tasks(
    client: TestClient,
) -> None:
    owner_token = register_and_login(client, OWNER)
    member_token = register_and_login(client, MEMBER)
    project = create_project(client, owner_token)

    add_member(
        client,
        owner_token,
        project["id"],
        MEMBER["email"],
    )

    created_task = create_task(
        client,
        member_token,
        project["id"],
        {
            "title": "Write API tests",
            "description": "Cover common task workflows.",
            "priority": "high",
        },
    )

    assert created_task["title"] == "Write API tests"
    assert created_task["status"] == "todo"
    assert created_task["priority"] == "high"
    assert created_task["created_by_id"] is not None

    list_response = client.get(
        f"/api/v1/projects/{project['id']}/tasks",
        headers=authorize(member_token),
    )

    assert list_response.status_code == 200
    assert len(list_response.json()) == 1


def test_non_member_cannot_access_project_tasks(
    client: TestClient,
) -> None:
    owner_token = register_and_login(client, OWNER)
    outsider_token = register_and_login(client, NON_MEMBER)

    project = create_project(client, owner_token)

    response = client.get(
        f"/api/v1/projects/{project['id']}/tasks",
        headers=authorize(outsider_token),
    )

    assert response.status_code == 404


def test_task_can_be_assigned_to_project_member(
    client: TestClient,
) -> None:
    owner_token = register_and_login(client, OWNER)
    member_token = register_and_login(client, MEMBER)
    project = create_project(client, owner_token)

    add_member(
            client,
            owner_token,
            project["id"],
            MEMBER["email"],
        )

    member_profile = client.get(
        "/api/v1/users/me",
        headers=authorize(member_token),
    ).json()

    task = create_task(
        client,
        owner_token,
        project["id"],
        {
            "title": "Prepare review",
            "assignee_id": member_profile["id"],
        },
    )

    assert task["assignee_id"] == member_profile["id"]


def test_task_cannot_be_assigned_to_non_member(
    client: TestClient,
) -> None:
    owner_token = register_and_login(client, OWNER)
    outsider_token = register_and_login(client, NON_MEMBER)
    
    project = create_project(client, owner_token)

    outsider_profile = client.get(
        "/api/v1/users/me",
        headers=authorize(outsider_token),
    ).json()

    response = client.post(
        f"/api/v1/projects/{project['id']}/tasks",
        headers=authorize(owner_token),
        json={
            "title": "Test invalid assignment",
            "assignee_id": outsider_profile["id"]
        },   
    )

    assert response.status_code == 422


def test_member_can_update_task(
    client: TestClient,
) -> None:
    owner_token = register_and_login(client, OWNER)
    member_token = register_and_login(client, MEMBER)
    project = create_project(client, owner_token)
    
    add_member(
        client,
        owner_token,
        project["id"],
        MEMBER["email"],
    )

    task = create_task(
        client,
        owner_token,
        project["id"]
    )

    response = client.patch(
        f"/api/v1/projects/{project['id']}/tasks/{task['id']}",
        headers=authorize(member_token),
        json={"status": "in_progress"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "in_progress"


def test_member_cannot_delete_task(
    client: TestClient,
) -> None:
    owner_token = register_and_login(client, OWNER)
    member_token = register_and_login(client, MEMBER)
    project = create_project(client, owner_token)
    
    add_member(
        client,
        owner_token,
        project["id"],
        MEMBER["email"],
    )

    task = create_task(
        client,
        owner_token,
        project["id"]
    )

    response = client.delete(
        f"/api/v1/projects/{project['id']}/tasks/{task['id']}",
        headers=authorize(member_token),
    )

    assert response.status_code == 403


def test_task_list_can_filter_by_status(
    client: TestClient,
) -> None:
    owner_token = register_and_login(client, OWNER)
    project = create_project(client, owner_token)

    create_task(
        client,
        owner_token,
        project["id"],
        {"title": "Todo task", "status": "todo"},
    )

    create_task(
        client,
        owner_token,
        project["id"],
        {"title": "Finished task", "status": "done"},
    )

    response = client.get(
        f"/api/v1/projects/{project['id']}/tasks?status=done",
        headers=authorize(owner_token),
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["title"] == "Finished task"

