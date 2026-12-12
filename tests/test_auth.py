from fastapi.testclient import TestClient


users_api_endpoint: str = "/api/v1/users"
login_api_endpoint: str = "/api/v1/auth/login"
me_api_endpoint: str = users_api_endpoint + "/me"

email: str = "alice@example.com"
password: str = "correct-horse-battery-staple"
full_name: str = "Alice Example"


USER_PAYLOAD = {
    "email": email,
    "password": password,
    "full_name": full_name,
}

def register_user(client: TestClient) -> None:
    response = client.post(
        users_api_endpoint,
        json=USER_PAYLOAD,
    )

    assert response.status_code == 201

 
def login_user(client: TestClient) -> str:
    response = client.post(
        login_api_endpoint,
        data={
            "username": USER_PAYLOAD["email"],
            "password": USER_PAYLOAD["password"] 
        },
    )
    print("Status:", response.status_code)
    print("Response:", response.text)
    assert response.status_code == 200
    
    return response.json()["access_token"]


def test_login_returns_access_token(
        client: TestClient
) -> None:
    register_user(client)

    response = client.post(
        login_api_endpoint,
        data={
            "username": USER_PAYLOAD["email"],
            "password": USER_PAYLOAD["password"],
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["token_type"] == "Bearer"
    assert isinstance(data["access_token"], str)
    assert len(data["access_token"]) > 20


def test_login_rejects_wrong_password(
        client: TestClient
) -> None:
    register_user(client)

    response = client.post(
        login_api_endpoint,
        data={
            "username": USER_PAYLOAD["email"],
            "password": "wrong-password",
        },
    )

    assert response.status_code == 401
    assert response.json() == {
        "detail": "Invalid email or password."
    }

def test_login_rejects_unknown_email(
        client: TestClient
) -> None:
    response = client.post(
        login_api_endpoint,
        data={
            "username": "unknown@example.com",
            "password": password,
        },
    )

    assert response.status_code == 401
    assert response.json() == {
        "detail": "Invalid email or password."
    }

def test_current_user_requires_authentication(
        client: TestClient
) -> None:
    response = client.get(me_api_endpoint)

    assert response.status_code == 401

def test_current_user_endpoint(
        client: TestClient
) -> None:
    register_user(client)
    access_token = login_user(client)

    response = client.get(
        me_api_endpoint,
        headers={
            "Authorization": f"Bearer {access_token}",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["email"] == USER_PAYLOAD["email"]
    assert data["full_name"] == USER_PAYLOAD["full_name"]
    assert data["is_active"] is True
    assert "password" not in data
    assert "password_hash" not in data


def test_current_user_rejects_invalid_token(
        client: TestClient
) -> None:
    response = client.get(
        me_api_endpoint,
        headers={
            "Authorization": "Bearer invalid-token"
        },
    )

    assert response.status_code == 401