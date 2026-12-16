from pydantic import BaseModel
from typing import List, Dict, Any, Optional
from datetime import datetime
from uuid import UUID


class TopicMasteryResponse(BaseModel):
    topic: str
    mastery_score: float
    questions_attempted: int
    correct_answers: int
    average_time: float
    last_updated: datetime
    
    class Config:
        from_attributes = True


class BadgeResponse(BaseModel):
    id: UUID
    badge_type: str
    badge_name: str
    badge_description: Optional[str] = None
    earned_date: datetime
    
    class Config:
        from_attributes = True


class PerformanceStats(BaseModel):
    total_quizzes: int
    total_questions: int
    average_score: float
    average_time_per_question: float
    accuracy_percentage: float
    current_streak: int
    best_streak: int


class DifficultyTrend(BaseModel):
    date: datetime
    difficulty_level: int
    average_score: float
    questions_count: int


class TopicPerformance(BaseModel):
    topic: str
    mastery_score: float
    questions_attempted: int
    accuracy: float
    average_time: float


class DashboardData(BaseModel):
    performance_stats: PerformanceStats
    topic_mastery: List[TopicMasteryResponse]
    difficulty_trends: List[DifficultyTrend]
    recent_quizzes: List[Dict[str, Any]]
    badges: List[BadgeResponse]
    recommendations: List[str]


class LeaderboardEntry(BaseModel):
    rank: int
    user_id: UUID
    user_name: str
    score: float
    elo_rating: int
    total_quizzes: int
    
    class Config:
        from_attributes = True


class LeaderboardResponse(BaseModel):
    entries: List[LeaderboardEntry]
    total_count: int
    user_rank: Optional[int] = None
