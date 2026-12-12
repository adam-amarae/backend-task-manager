from fastapi.testclient import TestClient

OWNER_PAYLOAD = {
    "email": "owner@example.com",
    "password": "correct-horse-battery-staple",
    "full_name": "Project Owner",
}

def register_and_login(
    client: TestClient,
    user_payload: dict[str, str],
) -> str:
    register_response = client.post(
        "/api/v1/users",
        json=user_payload,
    )

    assert register_response.status_code == 201

    login_response = client.post(
        "/api/v1/auth/login",
        data={
            "username": user_payload["email"],
            "password": user_payload["password"],
        },
    )

    assert login_response.status_code == 200

    return login_response.json()["access_token"]


def auth_headers(access_token: str) -> dict[str, str]:
    return {
        "Authorization": f"Bearer {access_token}",
    }

def create_project(
    client: TestClient,
    access_token: str,
) -> dict[str, object]:
    response = client.post(
        "/api/v1/projects",
        headers=auth_headers(access_token),
        json={
            "name": "TaskForge API",
            "description": "Backend portfolio project.",
        },
    )

    assert response.status_code == 201

    return response.json()


def test_create_project(
    client: TestClient,
) -> None:
    access_token = register_and_login(
        client,
        OWNER_PAYLOAD,
    )

    response = client.post(
        "/api/v1/projects",
        headers=auth_headers(access_token),
        json={
            "name": "TaskForge API",
            "description": "Backend portfolio project.",
        },
    )

    print(response.status_code, response.text)

    assert response.status_code == 201

    data = response.json()

    assert data["name"] == "TaskForge API"
    assert data["description"] == "Backend portfolio project."
    assert "id" in data
    assert "owner_id" in data
    assert "created_at" in data
    assert "updated_at" in data


def test_create_project_requires_authentication(
    client: TestClient,
) -> None:
    response = client.post(
        "/api/v1/projects",
        json={
            "name": "Private Project",
        },
    )

    assert response.status_code == 401


def test_list_projects_only_returns_member_project(
    client: TestClient,
) -> None:
    owner_token = register_and_login(
        client,
        OWNER_PAYLOAD,
    )

    create_project(client, owner_token)

    other_user_payload = {
        "email": "other@example.com",
        "password": "correct-horse-battery-staple",
        "full_name": "Other User",
    }

    other_user_token = register_and_login(
        client,
        other_user_payload,
    )

    response = client.get(
        "/api/v1/projects",
        headers=auth_headers(other_user_token),
    )

    assert response.status_code == 200
    assert response.json() == []


def test_project_owner_can_read_and_update_project(
    client: TestClient,
) -> None:
    access_token = register_and_login(
        client,
        OWNER_PAYLOAD,
    )

    project = create_project(client, access_token)
    project_id = project["id"]

    get_response = client.get(
        f"/api/v1/projects/{project_id}",
        headers=auth_headers(access_token),
    )

    assert get_response.status_code == 200
    assert get_response.json()["name"] == "TaskForge API"

    update_response = client.patch(
        f"/api/v1/projects/{project_id}",
        headers=auth_headers(access_token),
        json={
            "name": "TaskForge Backend API",
            "description": "Updated description.",
        },
    )

    assert update_response.status_code == 200

    updated_project = update_response.json()

    assert updated_project["name"] == "TaskForge Backend API"
    assert updated_project["description"] == "Updated description."


def test_non_member_cannot_view_project(
    client: TestClient,
) -> None:
    owner_token = register_and_login(
        client,
        OWNER_PAYLOAD,
    )

    project = create_project(client, owner_token)

    other_user_payload = {
        "email": "other@example.com",
        "password": "correct-horse-battery-staple",
        "full_name": "Other User",
    }

    other_user_token = register_and_login(
        client,
        other_user_payload,
    )

    response = client.get(
        f"/api/v1/projects/{project['id']}",
        headers=auth_headers(other_user_token),
    )

    assert response.status_code == 404
    assert response.json() == {
        "detail": "Project not found.",
    }


def test_owner_can_delete_project(
    client: TestClient,
) -> None:
    access_token = register_and_login(
        client,
        OWNER_PAYLOAD,
    )

    project = create_project(client, access_token)

    delete_response = client.delete(
        f"/api/v1/projects/{project['id']}",
        headers=auth_headers(access_token),
    )

    assert delete_response.status_code == 204
    assert delete_response.content == b""

    get_response = client.get(
        f"/api/v1/projects/{project['id']}",
        headers=auth_headers(access_token),
    )

    assert get_response.status_code == 404