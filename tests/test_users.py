from fastapi.testclient import TestClient

email: str = "alice@example.com"
password: str = "correct-horse-battery-staple"
full_name: str = "Alice Example"

users_endpoint = "/api/v1/users"

def test_register_user(client: TestClient) -> None:
    response = client.post(
        "/api/v1/users",
        json={
            "email": email,
            "password": password,
            "full_name": full_name,
        },
    )
    assert response.status_code == 201

    data = response.json()

    assert data["email"] == email
    assert data["full_name"] == full_name
    assert data["is_active"] is True
    assert "id" in data
    assert "created_at" in data

    assert "password" not in data
    assert "password_hash" not in data

def test_register_user_normalized_email(
    client: TestClient,
) -> None:
    response = client.post(
        "/api/v1/users",
        json={
            "email": " ALICE@EXAMPLE.COM ",
            "password": password,
            "full_name": full_name,
        },
    )

    assert response.status_code == 201
    assert response.json()["email"] == email


def test_register_duplicate_email(
        client: TestClient
) -> None:
    payload = {
        "email": email,
        "password": password,
        "full_name": full_name,
    }

    first_response = client.post(
        "/api/v1/users",
        json=payload,
    )

    second_response = client.post(
        "/api/v1/users",
        json={
            **payload,
            "email": "ALICE@example.com",
        },
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 409
    assert second_response.json() == {
        "detail": "A user with this email already exists."
    }

def test_register_user_reject_invalid_email(
        client: TestClient,
) -> None:
    response = client.post(
        users_endpoint,
        json={
            "email": "not-an-email",
            "password": password,
            "full_name": full_name,
        },
    )

    assert response.status_code == 422

def test_register_user_rejects_short_password(
        client: TestClient,
) -> None:
    response = client.post(
        users_endpoint,
        json={
            "email": email,
            "password": "short",
            "full_name": full_name
        },
    )

    assert response.status_code == 422