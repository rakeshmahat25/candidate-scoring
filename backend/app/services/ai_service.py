import asyncio
import logging
from typing import List
from app.models import Candidate, Score

logger = logging.getLogger(__name__)

def _local_summary(candidate: Candidate, avg_score: float) -> str:
    """Generate a structured summary based on candidate data and scores."""
    skills = candidate.skills.split(",") if candidate.skills else []
    strength = "a strong match" if avg_score >= 4 else "a potential candidate"
    skills_preview = ", ".join(s.strip() for s in skills[:3])
    return (
        f"{candidate.name} is {strength} for the {candidate.role_applied} role "
        f"with an average reviewer score of {avg_score:.1f}/5. "
        f"Key skills include {skills_preview}."
    )

async def generate_ai_summary(candidate: Candidate, scores: List[Score]) -> str:
    avg_score = sum(s.score for s in scores) / len(scores) if scores else 0
    await asyncio.sleep(2)  # Simulate async processing delay
    return _local_summary(candidate, avg_score)