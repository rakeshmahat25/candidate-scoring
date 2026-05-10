from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models import User
from app.schemas import (
    CandidateCreate, CandidateOut, CandidateUpdate, ScoreCreate, ScoreOut,
    CandidateListResponse, AISummaryResponse
)
from app.auth import get_current_user, get_current_admin, get_current_reviewer
from app.services.candidate_service import CandidateService
from typing import Optional
from fastapi.responses import StreamingResponse
import asyncio
import json


router = APIRouter()

@router.get("/", response_model=CandidateListResponse)
async def list_candidates(
    status: Optional[str] = Query(None),
    role_applied: Optional[str] = Query(None),
    skill: Optional[str] = Query(None),
    keyword: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=50),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    service = CandidateService(db, current_user)
    candidates, total = await service.get_candidates(
        status=status,
        role_applied=role_applied,
        skill=skill,
        keyword=keyword,
        page=page,
        page_size=page_size
    )
    # The service already handles internal_notes nullification for non-admins in get_candidate,
    # but for list we should also do it if not handled there.
    # Looking at service.get_candidates, it returns raw models.
    cand_out = []
    for c in candidates:
        if current_user.role != "admin":
            c.internal_notes = None
        cand_out.append(CandidateOut.model_validate(c, from_attributes=True))
    return CandidateListResponse(total=total, candidates=cand_out)


@router.get("/{candidate_id}", response_model=CandidateOut)
async def get_candidate(
    candidate_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    service = CandidateService(db, current_user)
    candidate = await service.get_candidate(candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")
    
    scores = await service.get_scores_for_candidate(candidate_id)
    
    candidate_out = CandidateOut.model_validate(candidate, from_attributes=True)
    candidate_out.scores = [ScoreOut.model_validate(s, from_attributes=True) for s in scores]
    return candidate_out


@router.post("/{candidate_id}/scores", response_model=ScoreOut, status_code=status.HTTP_201_CREATED)
async def add_score(
    candidate_id: int,
    score_data: ScoreCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_reviewer)
):
    service = CandidateService(db, current_user)
    try:
        new_score = await service.add_score(candidate_id, score_data)
        return new_score
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/{candidate_id}/summary", response_model=AISummaryResponse)
async def generate_summary(
    candidate_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    service = CandidateService(db, current_user)
    try:
        summary_text = await service.generate_summary(candidate_id)
        return AISummaryResponse(summary=summary_text)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.put("/{candidate_id}", dependencies=[Depends(get_current_admin)])
async def update_candidate(
    candidate_id: int,
    update_data: CandidateUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    service = CandidateService(db, current_user)
    try:
        await service.update_candidate(candidate_id, update_data)
        return {"message": "Updated"}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.delete("/{candidate_id}", dependencies=[Depends(get_current_admin)])
async def delete_candidate(
    candidate_id: int, 
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    service = CandidateService(db, current_user)
    try:
        await service.soft_delete_candidate(candidate_id)
        return {"message": "Candidate archived"}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/{candidate_id}/stream")
async def stream_scores(
    candidate_id: int,
    token: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db)
):
    
    from app.auth import SECRET_KEY, ALGORITHM
    from jose import jwt, JWTError
    from app.models import User
    from sqlalchemy import select

    if not token:
        raise HTTPException(status_code=401, detail="Token required for stream")
    
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = int(payload.get("sub"))
    except (JWTError, ValueError, TypeError):
        raise HTTPException(status_code=401, detail="Invalid token")

    result = await db.execute(select(User).where(User.id == user_id))
    current_user = result.scalar_one_or_none()
    if not current_user:
        raise HTTPException(status_code=401, detail="User not found")

    async def event_generator():
        from app.models import Score
        from sqlalchemy import select
        last_id = 0
        while True:
            query = select(Score).where(Score.candidate_id == candidate_id, Score.id > last_id)
            if current_user.role == "reviewer":
                query = query.where(Score.reviewer_id == current_user.id)
            
            result = await db.execute(query.order_by(Score.id))
            new_scores = result.scalars().all()
            for score in new_scores:
                last_id = score.id
                yield f"data: {json.dumps({'id': score.id, 'category': score.category, 'score': score.score, 'note': score.note, 'reviewer_id': score.reviewer_id})}\n\n"
            await asyncio.sleep(2)
    return StreamingResponse(event_generator(), media_type="text/event-stream")
