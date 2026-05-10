"""
Seed script to add multiple candidates with different positions/roles.
Run from the backend directory:
    python -m tests.create_candidate
"""
import asyncio
import os
import sys

# Ensure backend root is on path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import select, insert
from app.database import engine, AsyncSessionLocal, Base
from app.models import Candidate, User
from app.auth import get_password_hash


CANDIDATES = [
    {
        "name": "Rajesh Sharma",
        "email": "rajesh.sharma@example.com",
        "role_applied": "Backend Engineer",
        "skills": "Python,Django,PostgreSQL,REST API",
        "status": "new",
    },
    {
        "name": "Priya Karki",
        "email": "priya.karki@example.com",
        "role_applied": "Frontend Developer",
        "skills": "React,JavaScript,Tailwind,Next.js",
        "status": "reviewed",
    },
    {
        "name": "Amit Pandey",
        "email": "amit.pandey@example.com",
        "role_applied": "Full Stack Engineer",
        "skills": "Node.js,Express,React,MongoDB,Docker",
        "status": "new",
    },
    {
        "name": "Sneha Gurung",
        "email": "sneha.gurung@example.com",
        "role_applied": "DevOps Engineer",
        "skills": "AWS,Terraform,Kubernetes,CI/CD,Ansible",
        "status": "hired",
    },
    {
        "name": "Vikram Singh",
        "email": "vikram.singh@example.com",
        "role_applied": "Data Scientist",
        "skills": "Python,Pandas,Scikit-learn,TensorFlow,SQL",
        "status": "new",
    },
    {
        "name": "Anjali Thapa",
        "email": "anjali.thapa@example.com",
        "role_applied": "Product Manager",
        "skills": "Agile,Jira,Confluence,Product Analytics",
        "status": "rejected",
    },
    {
        "name": "Sujan Adhikari",
        "email": "sujan.adhikari@example.com",
        "role_applied": "Mobile Developer",
        "skills": "Flutter,Dart,Firebase,REST API",
        "status": "new",
    },
    {
        "name": "Deepa Rajbanshi",
        "email": "deepa.rajbanshi@example.com",
        "role_applied": "QA Engineer",
        "skills": "Selenium,Jenkins,Postman,Python,TestRail",
        "status": "reviewed",
    },
    {
        "name": "Rohan Poudel",
        "email": "rohan.poudel@example.com",
        "role_applied": "Security Engineer",
        "skills": "Penetration Testing,OWASP,Burp Suite,Python",
        "status": "new",
    },
    {
        "name": "Nisha Rana",
        "email": "nisha.rana@example.com",
        "role_applied": "Backend Engineer",
        "skills": "Java,Spring Boot,PostgreSQL,Redis",
        "status": "hired",
    },
    {
        "name": "Krishna Acharya",
        "email": "krishna.acharya@example.com",
        "role_applied": "Frontend Developer",
        "skills": "Vue.js,Vuex,TypeScript,Jest",
        "status": "archived",
    },
    {
        "name": "Manisha Basnet",
        "email": "manisha.basnet@example.com",
        "role_applied": "Data Engineer",
        "skills": "Python,Spark,Airflow,Kafka,BigQuery",
        "status": "new",
    },
    {
        "name": "Prakash Neupane",
        "email": "prakash.neupane@example.com",
        "role_applied": "Full Stack Engineer",
        "skills": "Ruby on Rails,React,PostgreSQL,Heroku",
        "status": "reviewed",
    },
    {
        "name": "Sunita Maharjan",
        "email": "sunita.maharjan@example.com",
        "role_applied": "Product Designer",
        "skills": "Figma,Adobe XD,Prototyping,User Research",
        "status": "new",
    },
    {
        "name": "Bikram Tamang",
        "email": "bikram.tamang@example.com",
        "role_applied": "DevOps Engineer",
        "skills": "Google Cloud,CircleCI,Pulumi,Prometheus",
        "status": "rejected",
    },
    {
        "name": "Ritu Joshi",
        "email": "ritu.joshi@example.com",
        "role_applied": "ML Engineer",
        "skills": "Python,PyTorch,MLflow,ONNX,Docker",
        "status": "new",
    },
    {
        "name": "Hari Shrestha",
        "email": "hari.shrestha@example.com",
        "role_applied": "Technical Support",
        "skills": "Linux,Networking,Zendesk,Bash Scripting",
        "status": "reviewed",
    },
    {
        "name": "Laxmi Chaudhary",
        "email": "laxmi.chaudhary@example.com",
        "role_applied": "Engineering Manager",
        "skills": "Agile,Leadership,Python,Project Management",
        "status": "hired",
    },
    {
        "name": "Arjun Subedi",
        "email": "arjun.subedi@example.com",
        "role_applied": "Blockchain Developer",
        "skills": "Solidity,Web3.js,Ethereum,Hardhat,Smart Contracts",
        "status": "new",
    },
    {
        "name": "Shanti Rai",
        "email": "shanti.rai@example.com",
        "role_applied": "Database Administrator",
        "skills": "MySQL,PostgreSQL,Oracle,Database Tuning,Backup Recovery",
        "status": "archived",
    },
]

async def seed_candidates():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(User).where(User.email == "admin@example.com")
        )
        if not result.scalar_one_or_none():
            admin = User(
                email="admin@example.com",
                hashed_password=get_password_hash("admin123"),
                role="admin",
            )
            session.add(admin)

        for data in CANDIDATES:
            existing = await session.execute(
                select(Candidate).where(Candidate.email == data["email"])
            )
            if existing.scalar_one_or_none():
                print(f"  Skipping (already exists): {data['email']}")
                continue

            candidate = Candidate(
                name=data["name"],
                email=data["email"],
                role_applied=data["role_applied"],
                skills=data["skills"],
                status=data["status"],
            )
            session.add(candidate)
            print(f"  Added: {data['name']} ({data['role_applied']})")

        await session.commit()
        print("\nDone. Candidates seeded successfully.")


if __name__ == "__main__":
    print("Seeding candidates with multiple positions...")
    asyncio.run(seed_candidates())
