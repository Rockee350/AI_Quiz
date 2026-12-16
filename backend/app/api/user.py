from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from typing import List
from ..core.database import get_db
from ..api.auth import get_current_user
from ..models import User, Quiz, Badge
from ..schemas import UserProfile, QuizHistory, BadgeResponse

router = APIRouter()


@router.get("/profile", response_model=UserProfile)
async def get_user_profile(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get user profile with statistics."""
    # Get quiz statistics
    quiz_stats_stmt = select(
        func.count(Quiz.id).label('total_quizzes'),
        func.sum(Quiz.total_questions).label('total_questions'),
        func.avg(Quiz.score).label('average_score')
    ).where(
        and_(Quiz.user_id == current_user.id, Quiz.status == "completed")
    )
    
    quiz_stats_result = await db.execute(quiz_stats_stmt)
    quiz_stats = quiz_stats_result.first()
    
    # Get badges count
    badges_count_stmt = select(func.count(Badge.id)).where(Badge.user_id == current_user.id)
    badges_count_result = await db.execute(badges_count_stmt)
    badges_count = badges_count_result.scalar() or 0
    
    return UserProfile(
        id=current_user.id,
        name=current_user.name,
        email=current_user.email,
        join_date=current_user.join_date,
        elo_rating=current_user.elo_rating,
        total_quizzes=quiz_stats.total_quizzes or 0,
        total_questions_answered=quiz_stats.total_questions or 0,
        average_score=float(quiz_stats.average_score or 0),
        badges_count=badges_count
    )


@router.get("/history", response_model=List[QuizHistory])
async def get_user_history(
    limit: int = 20,
    offset: int = 0,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get user's quiz history."""
    stmt = select(Quiz).where(
        and_(Quiz.user_id == current_user.id, Quiz.status == "completed")
    ).order_by(Quiz.timestamp.desc()).offset(offset).limit(limit)
    
    result = await db.execute(stmt)
    quizzes = result.scalars().all()
    
    return [
        QuizHistory(
            id=quiz.id,
            topic=quiz.topic,
            score=float(quiz.score),
            total_questions=quiz.total_questions,
            correct_answers=quiz.correct_answers,
            time_taken=quiz.time_taken,
            difficulty_level=quiz.difficulty_level,
            completed_at=quiz.timestamp
        )
        for quiz in quizzes
    ]


@router.get("/badges", response_model=List[BadgeResponse])
async def get_user_badges(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get user's earned badges."""
    stmt = select(Badge).where(Badge.user_id == current_user.id).order_by(Badge.earned_date.desc())
    result = await db.execute(stmt)
    badges = result.scalars().all()
    
    return [
        BadgeResponse(
            id=badge.id,
            badge_type=badge.badge_type,
            badge_name=badge.badge_name,
            badge_description=badge.badge_description,
            earned_date=badge.earned_date
        )
        for badge in badges
    ]
