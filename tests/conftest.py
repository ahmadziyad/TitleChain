"""Pytest configuration and fixtures"""

import pytest


@pytest.fixture
def app():
    """Create test application"""
    try:
        from fastapi.testclient import TestClient
        from src.main import create_app
        return create_app()
    except ImportError:
        # Return None if dependencies not available
        return None


@pytest.fixture
def client(app):
    """Create test client"""
    if app is None:
        pytest.skip("FastAPI dependencies not available")
    from fastapi.testclient import TestClient
    return TestClient(app)
