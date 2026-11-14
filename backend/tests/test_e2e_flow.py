"""
End-to-End System Integration Flow Test
Simulates the complete client-server lifecycle from registration to session revocation.
Flow: Signup -> DB Check -> Login -> Cookie Storage -> Profile Fetch -> Profile Edit -> Token Refresh -> Password Change -> Logout.
"""

from fastapi import status
from app.models.user import User
from app.models.session import UserSession


def test_complete_user_lifecycle_e2e(client, db_session):
    """
    Executes the full end-to-end integration lifecycle matching real browser actions.
    """
    # -------------------------------------------------------------
    # Step 1: User Signup from frontend registration form
    # -------------------------------------------------------------
    signup_data = {
        "full_name": "Sarah Connor",
        "username": "sarah_c",
        "email": "sarah@resistance.org",
        "password": "Password2026!"
    }
    signup_resp = client.post("/api/v1/auth/register", json=signup_data)
    assert signup_resp.status_code == status.HTTP_201_CREATED
    user_payload = signup_resp.json()
    assert user_payload["username"] == "sarah_c"
    user_id = user_payload["id"]

    # Verify user was written into MySQL database
    db_user = db_session.query(User).filter_by(id=user_id).first()
    assert db_user is not None
    assert db_user.hashed_password.startswith("$argon2id$")

    # -------------------------------------------------------------
    # Step 2: User Sign-in from login form
    # -------------------------------------------------------------
    login_data = {
        "identity": "sarah@resistance.org",
        "password": "Password2026!",
        "remember_me": True
    }
    login_resp = client.post("/api/v1/auth/login", json=login_data)
    assert login_resp.status_code == status.HTTP_200_OK
    assert "access_token" in login_resp.cookies
    assert "refresh_token" in login_resp.cookies

    # Verify session recorded in MySQL user_sessions table
    sessions = db_session.query(UserSession).filter_by(user_id=user_id).all()
    assert len(sessions) == 1
    assert sessions[0].is_revoked is False

    # -------------------------------------------------------------
    # Step 3: Authenticated Dashboard loads User Data (/auth/me)
    # -------------------------------------------------------------
    me_resp = client.get("/api/v1/auth/me")
    assert me_resp.status_code == status.HTTP_200_OK
    me_data = me_resp.json()
    assert me_data["full_name"] == "Sarah Connor"
    assert me_data["email"] == "sarah@resistance.org"

    # -------------------------------------------------------------
    # Step 4: User updates their profile from /profile.html
    # -------------------------------------------------------------
    update_data = {
        "full_name": "Sarah J. Connor",
        "username": "sarah_connor"
    }
    update_resp = client.put("/api/v1/users/me", json=update_data)
    assert update_resp.status_code == status.HTTP_200_OK
    updated_data = update_resp.json()
    assert updated_data["full_name"] == "Sarah J. Connor"
    assert updated_data["username"] == "sarah_connor"

    # Verify database was updated
    db_session.refresh(db_user)
    assert db_user.full_name == "Sarah J. Connor"
    assert db_user.username == "sarah_connor"

    # -------------------------------------------------------------
    # Step 5: Silent Token Refresh (Rotation in action)
    # -------------------------------------------------------------
    refresh_resp = client.post("/api/v1/auth/refresh")
    assert refresh_resp.status_code == status.HTTP_200_OK
    assert "access_token" in refresh_resp.cookies
    assert "refresh_token" in refresh_resp.cookies

    # Verify session rotation in database: 1 revoked, 1 new active
    all_sessions = db_session.query(UserSession).filter_by(user_id=user_id).all()
    assert len(all_sessions) == 2
    revoked_count = sum(1 for s in all_sessions if s.is_revoked)
    active_count = sum(1 for s in all_sessions if not s.is_revoked)
    assert revoked_count == 1
    assert active_count == 1

    # -------------------------------------------------------------
    # Step 6: User changes password from Profile settings
    # -------------------------------------------------------------
    change_pwd_data = {
        "current_password": "Password2026!",
        "new_password": "NewSecretPassword2027@"
    }
    change_resp = client.post("/api/v1/auth/change-password", json=change_pwd_data)
    assert change_resp.status_code == status.HTTP_200_OK

    # Verify prior sessions are all revoked after password change
    active_after_pwd = db_session.query(UserSession).filter_by(user_id=user_id, is_revoked=False).all()
    assert len(active_after_pwd) == 0

    # -------------------------------------------------------------
    # Step 7: Login with new password succeeds, old password fails
    # -------------------------------------------------------------
    # Old password fails:
    old_fail = client.post("/api/v1/auth/login", json={
        "identity": "sarah_connor",
        "password": "Password2026!"
    })
    assert old_fail.status_code == status.HTTP_401_UNAUTHORIZED

    # New password succeeds:
    new_success = client.post("/api/v1/auth/login", json={
        "identity": "sarah_connor",
        "password": "NewSecretPassword2027@"
    })
    assert new_success.status_code == status.HTTP_200_OK

    # -------------------------------------------------------------
    # Step 8: User signs out via Logout button
    # -------------------------------------------------------------
    logout_resp = client.post("/api/v1/auth/logout")
    assert logout_resp.status_code == status.HTTP_200_OK

    # -------------------------------------------------------------
    # Step 9: Verify protected endpoints reject requests after logout
    # -------------------------------------------------------------
    unauth_resp = client.get("/api/v1/auth/me")
    assert unauth_resp.status_code == status.HTTP_401_UNAUTHORIZED
