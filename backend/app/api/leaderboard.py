from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, desc
from typing import List, Optional
from ..core.database import get_db
from ..api.auth import get_current_user
from ..models import User, Quiz, LeaderboardCache
from ..schemas import LeaderboardResponse, LeaderboardEntry

router = APIRouter()


@router.get("/global", response_model=LeaderboardResponse)
async def get_global_leaderboard(
    limit: int = 50,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get global leaderboard."""
    # Get top users by ELO rating
    stmt = select(
        User.id,
        User.name,
        User.elo_rating,
        func.count(Quiz.id).label('total_quizzes')
    ).select_from(
        User.join(Quiz, User.id == Quiz.user_id)
    ).where(
        and_(Quiz.status == "completed", User.is_active == True)
    ).group_by(
        User.id, User.name, User.elo_rating
    ).order_by(
        desc(User.elo_rating)
    ).limit(limit)
    
    result = await db.execute(stmt)
    users = result.all()
    
    # Build leaderboard entries
    entries = []
    for rank, (user_id, name, elo_rating, total_quizzes) in enumerate(users, 1):
        entries.append(LeaderboardEntry(
            rank=rank,
            user_id=user_id,
            user_name=name,
            score=elo_rating,
            elo_rating=elo_rating,
            total_quizzes=total_quizzes
        ))
    
    # Find current user's rank
    user_rank = None
    for entry in entries:
        if entry.user_id == current_user.id:
            user_rank = entry.rank
            break
    
    return LeaderboardResponse(
        entries=entries,
        total_count=len(entries),
        user_rank=user_rank
    )


@router.get("/topic/{topic}", response_model=LeaderboardResponse)
async def get_topic_leaderboard(
    topic: str,
    limit: int = 50,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get topic-specific leaderboard."""
    # Get top users for specific topic
    stmt = select(
        User.id,
        User.name,
        User.elo_rating,
        func.count(Quiz.id).label('total_quizzes'),
        func.avg(Quiz.score).label('average_score')
    ).select_from(
        User.join(Quiz, User.id == Quiz.user_id)
    ).where(
        and_(
            Quiz.status == "completed",
            Quiz.topic.ilike(f"%{topic}%"),
            User.is_active == True
        )
    ).group_by(
        User.id, User.name, User.elo_rating
    ).order_by(
        desc(func.avg(Quiz.score))
    ).limit(limit)
    
    result = await db.execute(stmt)
    users = result.all()
    
    # Build leaderboard entries
    entries = []
    for rank, (user_id, name, elo_rating, total_quizzes, avg_score) in enumerate(users, 1):
        entries.append(LeaderboardEntry(
            rank=rank,
            user_id=user_id,
            user_name=name,
            score=float(avg_score or 0),
            elo_rating=elo_rating,
            total_quizzes=total_quizzes
        ))
    
    # Find current user's rank
    user_rank = None
    for entry in entries:
        if entry.user_id == current_user.id:
            user_rank = entry.rank
            break
    
    return LeaderboardResponse(
        entries=entries,
        total_count=len(entries),
        user_rank=user_rank
    )
