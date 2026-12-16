from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List
from ..core.database import get_db
from ..api.auth import get_current_user
from ..models import User
from ..schemas import DashboardData, TopicMasteryResponse, LeaderboardEntry
from ..services import AnalyticsService

router = APIRouter()
analytics_service = AnalyticsService()


@router.get("/dashboard", response_model=DashboardData)
async def get_dashboard_data(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get comprehensive dashboard data."""
    return await analytics_service.get_dashboard_data(db, current_user.id)


@router.get("/recommendations")
async def get_learning_recommendations(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get AI-powered learning recommendations."""
    return await analytics_service.get_learning_path_recommendations(db, current_user.id)


@router.get("/topic-mastery", response_model=List[TopicMasteryResponse])
async def get_topic_mastery(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get topic-wise performance analysis."""
    return await analytics_service.get_topic_performance(db, current_user.id)
