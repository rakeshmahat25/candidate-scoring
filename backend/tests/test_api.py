import os
import pytest
import pytest_asyncio

# Use in-memory DB for tests to avoid file locking with app startup
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///:memory:"

from httpx import AsyncClient, ASGITransport
from app.main import app
from app.database import engine, Base
from app.models import User
from app.auth import get_password_hash


@pytest_asyncio.fixture(autouse=True)
async def setup_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    from sqlalchemy import insert
    async with engine.connect() as conn:
        await conn.execute(insert(User).values(
            id=1, email="reviewer@test.com", hashed_password=get_password_hash("pass"), role="reviewer"
        ))
        await conn.execute(insert(User).values(
            id=2, email="admin@test.com", hashed_password=get_password_hash("adminpass"), role="admin"
        ))
        await conn.commit()


@pytest.mark.asyncio
async def test_create_candidate_and_get():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        # Login as admin
        login_resp = await ac.post("/api/auth/login", json={"email": "admin@test.com", "password": "adminpass"})
        token = login_resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # Create candidate
        create_resp = await ac.post("/api/candidates/", json={
            "name": "Alice Smith",
            "email": "alice@example.com",
            "role_applied": "Backend Engineer",
            "skills": ["Python", "FastAPI", "PostgreSQL"]
        }, headers=headers)
        assert create_resp.status_code == 201
        data = create_resp.json()
        assert data["name"] == "Alice Smith"
        assert data["email"] == "alice@example.com"
        assert data["role_applied"] == "Backend Engineer"
        assert data["skills"] == ["Python", "FastAPI", "PostgreSQL"]
        assert data["status"] == "new"
        candidate_id = data["id"]

        # Get candidate and verify
        get_resp = await ac.get(f"/api/candidates/{candidate_id}", headers=headers)
        assert get_resp.status_code == 200
        get_data = get_resp.json()
        assert get_data["name"] == "Alice Smith"
        assert get_data["skills"] == ["Python", "FastAPI", "PostgreSQL"]


@pytest.mark.asyncio
async def test_reviewer_cannot_create_candidate():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        # Login as reviewer
        login_resp = await ac.post("/api/auth/login", json={"email": "reviewer@test.com", "password": "pass"})
        token = login_resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # Reviewer tries to create candidate — should be forbidden
        resp = await ac.post("/api/candidates/", json={
            "name": "Eve",
            "email": "eve@example.com",
            "role_applied": "DevOps",
            "skills": ["Docker", "K8s"]
        }, headers=headers)
        assert resp.status_code == 403


@pytest.mark.asyncio
async def test_reviewer_cannot_see_other_reviewers_scores():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        # Login as admin and create candidate
        admin_login = await ac.post("/api/auth/login", json={"email": "admin@test.com", "password": "adminpass"})
        admin_token = admin_login.json()["access_token"]
        admin_headers = {"Authorization": f"Bearer {admin_token}"}

        create_resp = await ac.post("/api/candidates/", json={
            "name": "Bob Jones",
            "email": "bob@example.com",
            "role_applied": "Frontend Dev",
            "skills": ["React", "TypeScript"]
        }, headers=admin_headers)
        assert create_resp.status_code == 201
        candidate_id = create_resp.json()["id"]

        # Register a second reviewer
        await ac.post("/api/auth/register", json={"email": "reviewer2@test.com", "password": "pass2"})

        # Login as reviewer1
        login1 = await ac.post("/api/auth/login", json={"email": "reviewer@test.com", "password": "pass"})
        token1 = login1.json()["access_token"]
        h1 = {"Authorization": f"Bearer {token1}"}

        # Login as reviewer2
        login2 = await ac.post("/api/auth/login", json={"email": "reviewer2@test.com", "password": "pass2"})
        token2 = login2.json()["access_token"]
        h2 = {"Authorization": f"Bearer {token2}"}

        # Reviewer1 adds a score
        s1 = await ac.post(f"/api/candidates/{candidate_id}/scores", json={"category": "Technical", "score": 4, "note": "Good"}, headers=h1)
        assert s1.status_code == 201

        # Reviewer2 adds a score
        s2 = await ac.post(f"/api/candidates/{candidate_id}/scores", json={"category": "Culture", "score": 5, "note": "Excellent"}, headers=h2)
        assert s2.status_code == 201

        # Reviewer1 gets candidate — should only see their own score
        get1 = await ac.get(f"/api/candidates/{candidate_id}", headers=h1)
        assert get1.status_code == 200
        data1 = get1.json()
        assert len(data1["scores"]) == 1
        assert data1["scores"][0]["category"] == "Technical"

        # Reviewer2 gets candidate — should only see their own score
        get2 = await ac.get(f"/api/candidates/{candidate_id}", headers=h2)
        assert get2.status_code == 200
        data2 = get2.json()
        assert len(data2["scores"]) == 1
        assert data2["scores"][0]["category"] == "Culture"