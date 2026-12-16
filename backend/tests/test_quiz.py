import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.main import app
from app.core.database import get_db, Base
from app.models import User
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

@pytest.fixture
def auth_headers(setup_database):
    # Create test user
    client.post("/api/auth/signup", json={
        "name": "Test User",
        "email": "test@example.com",
        "password": "testpassword123"
    })
    
    # Login
    response = client.post("/api/auth/login", json={
        "email": "test@example.com",
        "password": "testpassword123"
    })
    
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}

def test_generate_quiz_topic(auth_headers):
    response = client.post("/api/quiz/generate", 
        json={
            "topic": "Python Programming",
            "num_questions": 5,
            "difficulty_level": 2
        },
        headers=auth_headers
    )
    assert response.status_code == 200
    data = response.json()
    assert data["topic"] == "Python Programming"
    assert data["total_questions"] == 5
    assert data["difficulty_level"] == 2
    assert "id" in data

def test_generate_quiz_content(auth_headers):
    response = client.post("/api/quiz/generate", 
        json={
            "content": "Python is a programming language. It is easy to learn and widely used.",
            "num_questions": 3,
            "difficulty_level": 1
        },
        headers=auth_headers
    )
    assert response.status_code == 200
    data = response.json()
    assert data["total_questions"] == 3
    assert data["difficulty_level"] == 1

def test_generate_quiz_unauthorized():
    response = client.post("/api/quiz/generate", 
        json={
            "topic": "Test Topic",
            "num_questions": 5,
            "difficulty_level": 1
        }
    )
    assert response.status_code == 401

def test_get_quiz_progress(auth_headers):
    # First generate a quiz
    quiz_response = client.post("/api/quiz/generate", 
        json={
            "topic": "Test Topic",
            "num_questions": 3,
            "difficulty_level": 1
        },
        headers=auth_headers
    )
    
    quiz_id = quiz_response.json()["id"]
    
    # Get progress
    response = client.get(f"/api/quiz/{quiz_id}/progress", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert "current_question" in data
    assert "total_questions" in data
    assert "remaining_questions" in data
