from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_, update, delete
from sqlalchemy.orm import selectinload
from typing import Optional, List, Tuple
from datetime import datetime, timezone

from app.models import Candidate, Score, User
from app.schemas import CandidateCreate, CandidateUpdate, ScoreCreate
from app.services.ai_service import generate_ai_summary


class CandidateService:
    """Service layer for candidate-related operations."""

    def __init__(self, db: AsyncSession, current_user: User):
        self.db = db
        self.current_user = current_user

    async def get_candidates(
        self,
        status: Optional[str] = None,
        role_applied: Optional[str] = None,
        skill: Optional[str] = None,
        keyword: Optional[str] = None,
        page: int = 1,
        page_size: int = 20,
    ) -> Tuple[List[Candidate], int]:
        """
        Fetch paginated candidates with filters.
        Returns (candidates_list, total_count).
        """
        # Base query: only non-deleted candidates
        query = select(Candidate).where(Candidate.deleted_at.is_(None))

        # Apply filters
        if status:
            query = query.where(Candidate.status == status)
        if role_applied:
            query = query.where(Candidate.role_applied == role_applied)
        if skill:
            query = query.where(Candidate.skills.contains(skill))
        if keyword:
            query = query.where(
                or_(
                    Candidate.name.contains(keyword),
                    Candidate.email.contains(keyword),
                )
            )

        # Count total (before pagination)
        count_query = select(func.count()).select_from(query.subquery())
        total_result = await self.db.execute(count_query)
        total = total_result.scalar_one()

        # Pagination
        offset = (page - 1) * page_size
        query = query.offset(offset).limit(page_size)
        result = await self.db.execute(query)
        candidates = result.scalars().all()
        return candidates, total

    async def get_candidate(self, candidate_id: int) -> Optional[Candidate]:
        """Fetch a single candidate by ID, enforcing role‑based visibility of internal_notes."""
        query = select(Candidate).where(
            Candidate.id == candidate_id, Candidate.deleted_at.is_(None)
        )
        result = await self.db.execute(query)
        candidate = result.scalar_one_or_none()
        if candidate and self.current_user.role != "admin":
            # Admin-only field
            candidate.internal_notes = None
        return candidate

    async def get_scores_for_candidate(self, candidate_id: int) -> List[Score]:
        """Fetch scores for a candidate. Reviewer sees only their own scores."""
        query = select(Score).where(Score.candidate_id == candidate_id)
        if self.current_user.role == "reviewer":
            query = query.where(Score.reviewer_id == self.current_user.id)
        query = query.order_by(Score.created_at.desc())
        result = await self.db.execute(query)
        return result.scalars().all()

    async def add_score(self, candidate_id: int, score_data: ScoreCreate) -> Score:
        """Add a new score (reviewer only)."""
        # Verify candidate exists
        candidate = await self.get_candidate(candidate_id)
        if not candidate:
            raise ValueError("Candidate not found")

        new_score = Score(
            candidate_id=candidate_id,
            category=score_data.category,
            score=score_data.score,
            note=score_data.note or "",
            reviewer_id=self.current_user.id,
        )
        self.db.add(new_score)
        await self.db.commit()
        await self.db.refresh(new_score)
        return new_score

    async def generate_summary(self, candidate_id: int) -> str:
        """Generate AI summary (mock)."""
        candidate = await self.get_candidate(candidate_id)
        if not candidate:
            raise ValueError("Candidate not found")
        # Get all scores (no role restriction for summary – admin sees all, reviewer sees own)
        scores = await self.get_scores_for_candidate(candidate_id)
        summary = await generate_ai_summary(candidate, scores)
        return summary

    async def update_candidate(
        self, candidate_id: int, update_data: CandidateUpdate
    ) -> Candidate:
        """Update candidate status or internal_notes (admin only)."""
        candidate = await self.get_candidate(candidate_id)
        if not candidate:
            raise ValueError("Candidate not found")
        if update_data.status is not None:
            candidate.status = update_data.status
        if update_data.internal_notes is not None:
            candidate.internal_notes = update_data.internal_notes
        await self.db.commit()
        await self.db.refresh(candidate)
        return candidate

    async def soft_delete_candidate(self, candidate_id: int) -> None:
        """Soft delete candidate (admin only)."""
        candidate = await self.get_candidate(candidate_id)
        if not candidate:
            raise ValueError("Candidate not found")
        candidate.deleted_at = datetime.now(timezone.utc)
        await self.db.commit()