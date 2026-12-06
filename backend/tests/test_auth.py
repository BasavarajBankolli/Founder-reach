def _signup(c, email="a@b.com", pw="password123"):
    return c.post("/auth/signup", json={"email": email, "password": pw, "name": "A"})


def test_signup_login_me_logout(client):
    assert _signup(client).status_code == 201
    assert client.get("/auth/me").json()["email"] == "a@b.com"
    client.post("/auth/logout")
    assert client.get("/auth/me").status_code == 401
    assert client.post("/auth/login", json={"email": "a@b.com", "password": "password123"}).status_code == 200
    assert client.get("/auth/me").status_code == 200


def test_duplicate_and_bad_credentials(client):
    _signup(client)
    assert _signup(client).status_code == 409
    assert client.post("/auth/login", json={"email": "a@b.com", "password": "wrong"}).status_code == 401


def test_validation(client):
    assert _signup(client, pw="short").status_code == 422
    assert _signup(client, email="not-an-email").status_code == 422


def test_protected_route_requires_cookie(client):
    assert client.get("/auth/me").status_code == 401


def test_password_is_hashed(client):
    from app.core.security import hash_password, verify_password
    h = hash_password("password123")
    assert h != "password123" and verify_password("password123", h) and not verify_password("x", h)
