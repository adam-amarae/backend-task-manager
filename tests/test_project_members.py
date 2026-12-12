from fastapi.testclient import TestClient

OWNER = {
    "email": "owner@example.com",
    "password": "correct-horse-battery-staple",
    "full_name": "Project Owner",
}

MEMBER = {
    "email": "member@example.com",
    "password": "correct-horse-battery-staple",
    "full_name": "Project Member",
}

ADMIN = {
    "email": "admin@example.com",
    "password": "correct-horse-battery-staple",
    "full_name": "Project Admin",
}

def register_and_login(
    client: TestClient,
    user: dict[str, str],
) -> str:
    register_response = client.post(
        "/api/v1/users",
        json=user,
    )
    assert register_response.status_code == 201

    login_response = client.post(
        "/api/v1/auth/login",
        data={
            "username": user["email"],
            "password": user["password"],
        },
    )

    return login_response.json()["access_token"]

def headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}

def create_project(
    client: TestClient,
    token: str,
) -> dict:
    response = client.post(
        "/api/v1/projects",
        headers=headers(token),
        json={"name": "TaskForge Project"},
    )
    assert response.status_code == 201
    return response.json()

def test_owner_can_list_project_members(
    client: TestClient,
) -> None:
    owner_token = register_and_login(client, OWNER)
    project = create_project(client, owner_token)

    response = client.get(
        f"/api/v1/projects/{project['id']}/members",
        headers=headers(owner_token),
    )

    assert response.status_code == 200
    assert len(response.json()) == 1

    owner_membership = response.json()[0]
    assert owner_membership["email"] == OWNER["email"]
    assert owner_membership["role"] == "owner"

def test_owner_can_add_member(
    client: TestClient,
) -> None:
    owner_token = register_and_login(client, OWNER)
    register_and_login(client, MEMBER)
    project = create_project(client, owner_token)

    response = client.post(
        f"/api/v1/projects/{project['id']}/members",
        headers=headers(owner_token),
        json={"email": MEMBER["email"]},
    )

    """ 
    - Inspecting response body -
    'pytest -s tests/test_project_members.py'

    
    data = response.json()
    print(data['full_name'])
    """
    

    assert response.status_code == 201
    assert response.json()["email"] == MEMBER["email"]
    assert response.json()["role"] == "member"


def test_adding_duplicate_member_returns_conflict(
    client: TestClient,
) -> None:
    owner_token = register_and_login(client, OWNER)
    register_and_login(client, MEMBER)
    project = create_project(client, owner_token)

    url = f"/api/v1/projects/{project['id']}/members"
    payload = {"email": MEMBER["email"]}

    first_response = client.post(
        url,
        headers=headers(owner_token),
        json=payload,
    )
    second_response = client.post(
        url,
        headers=headers(owner_token),
        json=payload,
    )

    """
    - Inspecting the second repsonse -
    data = second_response.json()
    print(data)
    """
    assert first_response.status_code == 201
    assert second_response.status_code == 409

"""
To test this spesific method with pytest:
'pytest tests/test_project_members.py::test_owner_can_add_admin'
"""
def test_owner_can_add_admin(
    client: TestClient,
) -> None:
    owner_token = register_and_login(client, OWNER)
    register_and_login(client, ADMIN)
    project = create_project(client, owner_token)

    url = f"/api/v1/projects/{project['id']}/members"
    payload = {"email": ADMIN["email"], "role": "admin"}

    response = client.post(
        url,
        headers=headers(owner_token),
        json=payload,
    )

    assert response.status_code == 201
    assert response.json()["role"] == "admin"


def test_admin_cannot_add_another_admin(
    client: TestClient,
) -> None:
    owner_token = register_and_login(client, OWNER)
    register_and_login(client, ADMIN)
    register_and_login(client, MEMBER)
    project = create_project(client, owner_token)

    owner_header = headers(owner_token)
    project_members_url = f"/api/v1/projects/{project['id']}/members"
    owner_payload = {"email": ADMIN["email"], "role": "admin"}

    add_admin_response = client.post(
        url=project_members_url,
        headers=owner_header,
        json=owner_payload,
    )

    assert add_admin_response.status_code == 201

    login_url = "/api/v1/auth/login"
    admin_payload = {
        "username": ADMIN["email"],
        "password": ADMIN["password"]
    }

    login_admin_response = client.post(
        login_url,
        data=admin_payload,
    )

    assert login_admin_response.status_code == 200

    admin_token = login_admin_response.json()["access_token"]
    admin_header = headers(admin_token)
    admin_payload = {
        "email": MEMBER["email"],
        "role": "admin"
    }

    response = client.post(
        project_members_url,
        headers=admin_header,
        json=admin_payload
    )

    assert response.status_code == 403


def test_non_member_cannot_list_members(
    client: TestClient,
) -> None:
    NON_MEMBER = {
        "email": "outsider@example.com",
        "password": "correct-horse-battery-staple",
        "full_name": "Project Outsider",
    }

    owner_token = register_and_login(client, OWNER)
    outsider_token = register_and_login(client, NON_MEMBER)
    outsider_header = headers(outsider_token)

    project = create_project(client, owner_token)
    url = f"/api/v1/projects/{project['id']}/members"

    response = client.get(
        url,
        headers=outsider_header,
    )

    assert response.status_code == 404


def test_only_owner_can_change_roles(
    client: TestClient
) -> None:
    owner_token = register_and_login(client, OWNER)
    register_and_login(client, MEMBER)
    project = create_project(client, owner_token)

    member_payload = {
        "email": MEMBER["email"]
    }

    role_payload = {
        "role": "admin"
    }

    members_url = f"/api/v1/projects/{project['id']}/members"
    owner_header = headers(owner_token)

    add_response = client.post(
        members_url,
        headers=owner_header,
        json=member_payload,
    )

    member_id = add_response.json()["user_id"]

    add_data = add_response.json()
    print(f"Role BEFORE change: {add_data["role"]}")

    change_role_url = f"/api/v1/projects/{project['id']}/members/{member_id}"

    response = client.patch(
        change_role_url,
        headers=owner_header,
        json=role_payload,
    )

    data = response.json()
    print(f"Role AFTER change: {data["role"]}")

    assert response.status_code == 200
    assert response.json()["role"] == "admin"


def test_owner_cannot_be_removed(
    client: TestClient
) -> None:
    owner_token = register_and_login(client, OWNER)
    project = create_project(client, owner_token)
    owner_id = project["owner_id"]

    header = headers(owner_token)
    url = f"/api/v1/projects/{project['id']}/members/{owner_id}"

    response = client.delete(
        url,
        headers=header
    )

    assert response.status_code == 409