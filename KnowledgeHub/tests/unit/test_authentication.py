import pytest
from fastapi import HTTPException

from knowledgehub.api.routes import auth


def test_signup_and_login(tmp_path, monkeypatch):
    monkeypatch.setattr(auth, "DB_PATH", tmp_path / "users.db")
    user = auth.AuthRequest(username="alex", password="test-pass", claim_id="CLM-1001")
    expected = {"username": "alex", "role": "user", "claim_id": "CLM-1001"}

    assert auth.signup(user) == expected
    login = auth.LoginRequest(username="alex", password="test-pass")
    assert auth.login(login) == expected


def test_duplicate_username(tmp_path, monkeypatch):
    monkeypatch.setattr(auth, "DB_PATH", tmp_path / "users.db")
    user = auth.AuthRequest(username="alex", password="test-pass", claim_id="CLM-1001")
    auth.signup(user)

    with pytest.raises(HTTPException) as error:
        auth.signup(user)
    assert error.value.status_code == 400
    assert error.value.detail == "Username already exists"


@pytest.mark.parametrize("claim_id", [None, "CLM-9999"])
def test_signup_requires_valid_claim(tmp_path, monkeypatch, claim_id):
    monkeypatch.setattr(auth, "DB_PATH", tmp_path / "users.db")
    user = auth.AuthRequest(username="alex", password="test-pass", claim_id=claim_id)

    with pytest.raises(HTTPException) as error:
        auth.signup(user)
    assert error.value.status_code == 400
    assert error.value.detail == "Invalid claim_id"


def test_wrong_password(tmp_path, monkeypatch):
    monkeypatch.setattr(auth, "DB_PATH", tmp_path / "users.db")
    auth.signup(auth.AuthRequest(username="alex", password="test-pass", claim_id="CLM-1001"))

    with pytest.raises(HTTPException) as error:
        auth.login(auth.LoginRequest(username="alex", password="wrong"))
    assert error.value.status_code == 401
