"""
Database Model & Relational Integrity Tests
Validates CRUD operations, unique constraints, foreign keys, relationships, and cascade deletions.
"""

from datetime import datetime, timezone, timedelta
import pytest
from sqlalchemy.exc import IntegrityError

from app.models.user import User
from app.models.session import UserSession


def test_create_and_read_user(db_session):
    """Test creating a new User record and reading it back from MySQL."""
    user = User(
        email="test_db@example.com",
        username="db_tester",
        full_name="Database Tester",
        hashed_password="argon2id$mockedhash123",
        is_active=True,
        is_superuser=False
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    assert user.id is not None
    assert user.email == "test_db@example.com"
    assert user.username == "db_tester"
    assert user.created_at is not None
    assert user.updated_at is not None


def test_unique_email_constraint(db_session):
    """Test that creating two users with the same email raises IntegrityError."""
    user1 = User(
        email="duplicate@example.com",
        username="user_one",
        full_name="First User",
        hashed_password="hash1"
    )
    db_session.add(user1)
    db_session.commit()

    user2 = User(
        email="duplicate@example.com",  # Duplicate email!
        username="user_two",
        full_name="Second User",
        hashed_password="hash2"
    )
    db_session.add(user2)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_unique_username_constraint(db_session):
    """Test that creating two users with the same username raises IntegrityError."""
    user1 = User(
        email="user1@example.com",
        username="unique_handle",
        full_name="First User",
        hashed_password="hash1"
    )
    db_session.add(user1)
    db_session.commit()

    user2 = User(
        email="user2@example.com",
        username="unique_handle",  # Duplicate username!
        full_name="Second User",
        hashed_password="hash2"
    )
    db_session.add(user2)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_user_session_relationship_and_cascade(db_session):
    """Test 1-to-many relationship between User and UserSession and verify CASCADE on delete."""
    user = User(
        email="session_user@example.com",
        username="session_user",
        full_name="Session User",
        hashed_password="hash1"
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    # Create two sessions for this user
    session1 = UserSession(
        user_id=user.id,
        refresh_token_hash="hash_token_abc_1",
        expires_at=datetime.now(timezone.utc) + timedelta(days=7),
        user_agent="Mozilla/5.0",
        ip_address="127.0.0.1"
    )
    session2 = UserSession(
        user_id=user.id,
        refresh_token_hash="hash_token_abc_2",
        expires_at=datetime.now(timezone.utc) + timedelta(days=7),
        user_agent="Mozilla/5.0 Mobile",
        ip_address="127.0.0.1"
    )
    db_session.add_all([session1, session2])
    db_session.commit()

    # Query sessions back through relationship
    db_session.refresh(user)
    assert len(user.sessions) == 2

    # Verify CASCADE: Deleting the user must automatically delete all their sessions
    db_session.delete(user)
    db_session.commit()

    remaining_sessions = db_session.query(UserSession).filter_by(user_id=user.id).all()
    assert len(remaining_sessions) == 0


def test_transaction_rollback(db_session):
    """Test that an error inside a transaction cleanly rolls back and leaves no orphaned rows."""
    try:
        user = User(
            email="rollback@example.com",
            username="rollback_user",
            full_name="Rollback User",
            hashed_password="hash"
        )
        db_session.add(user)
        db_session.flush()

        # Intentionally force a database error (null non-nullable field or duplicate)
        invalid_user = User(email=None, username=None, full_name=None, hashed_password=None)
        db_session.add(invalid_user)
        db_session.commit()
    except Exception:
        db_session.rollback()

    # Verify first user was not persisted due to rollback
    persisted = db_session.query(User).filter_by(email="rollback@example.com").first()
    assert persisted is None
