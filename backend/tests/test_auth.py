import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.main import app
from app.core.database import get_db, Base
from app.core.security import get_password_hash

# Test database setup
SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)

@pytest.fixture(scope="module")
def setup_database():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)

def test_signup_success(setup_database):
    response = client.post("/api/auth/signup", json={
        "name": "Test User",
        "email": "test@example.com",
        "password": "testpassword123"
    })
    assert response.status_code == 200
    data = response.json()
    assert data["email"] == "test@example.com"
    assert data["name"] == "Test User"
    assert "id" in data

def test_signup_duplicate_email(setup_database):
    # First signup
    client.post("/api/auth/signup", json={
        "name": "Test User",
        "email": "test2@example.com",
        "password": "testpassword123"
    })
    
    # Duplicate signup
    response = client.post("/api/auth/signup", json={
        "name": "Test User 2",
        "email": "test2@example.com",
        "password": "testpassword123"
    })
    assert response.status_code == 400
    assert "already registered" in response.json()["detail"]

def test_login_success(setup_database):
    # First signup
    client.post("/api/auth/signup", json={
        "name": "Test User",
        "email": "test3@example.com",
        "password": "testpassword123"
    })
    
    # Login
    response = client.post("/api/auth/login", json={
        "email": "test3@example.com",
        "password": "testpassword123"
    })
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["token_type"] == "bearer"

def test_login_invalid_credentials(setup_database):
    response = client.post("/api/auth/login", json={
        "email": "nonexistent@example.com",
        "password": "wrongpassword"
    })
    assert response.status_code == 401
    assert "Incorrect email or password" in response.json()["detail"]

def test_get_current_user(setup_database):
    # Signup and login
    client.post("/api/auth/signup", json={
        "name": "Test User",
        "email": "test4@example.com",
        "password": "testpassword123"
    })
    
    login_response = client.post("/api/auth/login", json={
        "email": "test4@example.com",
        "password": "testpassword123"
    })
    
    token = login_response.json()["access_token"]
    
    # Get current user
    response = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    data = response.json()
    assert data["email"] == "test4@example.com"
    assert data["name"] == "Test User"

def test_get_current_user_invalid_token(setup_database):
    response = client.get("/api/auth/me", headers={"Authorization": "Bearer invalid_token"})
    assert response.status_code == 401
