"""
Pytest Global Test Fixtures
Provides reusable test client and configuration overrides for automated testing.
"""

import pytest
from fastapi.testclient import TestClient
from app.main import app


@pytest.fixture(scope="session")
def client():
    """Returns a FastAPI TestClient instance configured for testing."""
    with TestClient(app) as test_client:
        yield test_client
