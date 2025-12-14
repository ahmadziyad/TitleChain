"""Test health check endpoint"""

import pytest


def test_health_check(client):
    """Test that health check endpoint returns 200"""
    response = client.get("/health")
    assert response.status_code == 200
    
    data = response.json()
    assert data["status"] == "healthy"
    assert "app" in data
    assert "version" in data
    assert "environment" in data


def test_health_check_response_structure(client):
    """Test health check response has correct structure"""
    response = client.get("/health")
    data = response.json()
    
    assert isinstance(data, dict)
    assert data["app"] == "Title Chain Automation System"
    assert data["version"] == "1.0.0"
