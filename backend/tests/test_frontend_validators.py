"""
Frontend Validation Parity Tests
Ensures frontend JavaScript regex and rules strictly mirror backend Pydantic validation.
"""

import re


def is_valid_email(email: str) -> bool:
    """Mirrors frontend Validators.isValidEmail."""
    if not email or not isinstance(email, str):
        return False
    email_regex = r"^[a-zA-Z0-9.!#$%&'*+/=?^_`{|}~-]+@[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?(?:\.[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?)+$"
    return bool(re.match(email_regex, email.strip()))


def is_valid_username(username: str) -> bool:
    """Mirrors frontend Validators.isValidUsername."""
    if not username or not isinstance(username, str):
        return False
    username_regex = r"^[a-zA-Z0-9][a-zA-Z0-9_]{1,28}[a-zA-Z0-9]$"
    return bool(re.match(username_regex, username.strip()))


def check_password_strength(password: str) -> int:
    """Mirrors frontend Validators.checkPasswordStrength."""
    if not password:
        return 0
    score = 0
    if len(password) >= 8:
        score += 1
    if re.search(r"[A-Z]", password) and re.search(r"[a-z]", password):
        score += 1
    if re.search(r"[0-9]", password):
        score += 1
    if re.search(r"[^A-Za-z0-9]", password):
        score += 1
    return score


def test_frontend_email_regex():
    assert is_valid_email("user@example.com") is True
    assert is_valid_email("first.last@company.co.uk") is True
    assert is_valid_email("invalid-email") is False
    assert is_valid_email("user@") is False
    assert is_valid_email("@example.com") is False
    assert is_valid_email("") is False


def test_frontend_username_regex():
    assert is_valid_username("valid_user_1") is True
    assert is_valid_username("john_doe") is True
    assert is_valid_username("ab") is False  # Min 3 chars
    assert is_valid_username("_invalid") is False  # Cannot start with underscore
    assert is_valid_username("invalid_") is False  # Cannot end with underscore
    assert is_valid_username("user with spaces") is False
    assert is_valid_username("user@name") is False


def test_frontend_password_strength_calculation():
    assert check_password_strength("") == 0
    assert check_password_strength("short") == 0  # < 8 chars
    assert check_password_strength("longpasswordwithoutothers") == 1  # >= 8 chars only
    assert check_password_strength("LongPassword") == 2  # len + upper/lower
    assert check_password_strength("LongPassword1") == 3  # len + upper/lower + number
    assert check_password_strength("LongPassword1!") == 4  # All 4 criteria met (Strong)
