from typing import List, Dict, Any, Optional
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, desc, and_
from sqlalchemy.orm import selectinload
from datetime import datetime, timedelta
from ..models import User, Quiz, UserAnswer, TopicMastery, Badge
from ..schemas import DashboardData, PerformanceStats, TopicPerformance, DifficultyTrend
from .ai_service import AIService


class AnalyticsService:
    """Service for analytics and performance tracking."""
    
    def __init__(self):
        self.ai_service = AIService()
    
    async def get_dashboard_data(self, db: AsyncSession, user_id: UUID) -> DashboardData:
        """Get comprehensive dashboard data for a user."""
        # Get performance stats
        performance_stats = await self._get_performance_stats(db, user_id)
        
        # Get topic mastery
        topic_mastery = await self._get_topic_mastery(db, user_id)
        
        # Get difficulty trends
        difficulty_trends = await self._get_difficulty_trends(db, user_id)
        
        # Get recent quizzes
        recent_quizzes = await self._get_recent_quizzes(db, user_id)
        
        # Get badges
        badges = await self._get_user_badges(db, user_id)
        
        # Generate AI recommendations
        recommendations = await self._generate_recommendations(db, user_id, performance_stats, topic_mastery)
        
        return DashboardData(
            performance_stats=performance_stats,
            topic_mastery=topic_mastery,
            difficulty_trends=difficulty_trends,
            recent_quizzes=recent_quizzes,
            badges=badges,
            recommendations=recommendations
        )
    
    async def _get_performance_stats(self, db: AsyncSession, user_id: UUID) -> PerformanceStats:
        """Get overall performance statistics."""
        # Get total quizzes
        total_quizzes_stmt = select(func.count(Quiz.id)).where(
            and_(Quiz.user_id == user_id, Quiz.status == "completed")
        )
        total_quizzes_result = await db.execute(total_quizzes_stmt)
        total_quizzes = total_quizzes_result.scalar() or 0
        
        # Get total questions and correct answers
        quiz_stats_stmt = select(
            func.sum(Quiz.total_questions).label('total_questions'),
            func.sum(Quiz.correct_answers).label('correct_answers'),
            func.avg(Quiz.score).label('average_score'),
            func.avg(Quiz.time_taken / Quiz.total_questions).label('avg_time_per_question')
        ).where(
            and_(Quiz.user_id == user_id, Quiz.status == "completed")
        )
        quiz_stats_result = await db.execute(quiz_stats_stmt)
        quiz_stats = quiz_stats_result.first()
        
        total_questions = quiz_stats.total_questions or 0
        correct_answers = quiz_stats.correct_answers or 0
        average_score = float(quiz_stats.average_score or 0)
        average_time_per_question = float(quiz_stats.avg_time_per_question or 0)
        
        # Calculate accuracy percentage
        accuracy_percentage = (correct_answers / total_questions * 100) if total_questions > 0 else 0
        
        # Get current streak
        current_streak = await self._get_current_streak(db, user_id)
        
        # Get best streak
        best_streak = await self._get_best_streak(db, user_id)
        
        return PerformanceStats(
            total_quizzes=total_quizzes,
            total_questions=total_questions,
            average_score=average_score,
            average_time_per_question=average_time_per_question,
            accuracy_percentage=accuracy_percentage,
            current_streak=current_streak,
            best_streak=best_streak
        )
    
    async def _get_topic_mastery(self, db: AsyncSession, user_id: UUID) -> List[TopicMastery]:
        """Get topic mastery data."""
        stmt = select(TopicMastery).where(TopicMastery.user_id == user_id).order_by(desc(TopicMastery.mastery_score))
        result = await db.execute(stmt)
        return result.scalars().all()
    
    async def _get_difficulty_trends(self, db: AsyncSession, user_id: UUID) -> List[DifficultyTrend]:
        """Get difficulty trends over time."""
        # Get quizzes from last 30 days grouped by date and difficulty
        thirty_days_ago = datetime.utcnow() - timedelta(days=30)
        
        stmt = select(
            func.date(Quiz.timestamp).label('date'),
            Quiz.difficulty_level,
            func.avg(Quiz.score).label('avg_score'),
            func.count(Quiz.id).label('questions_count')
        ).where(
            and_(
                Quiz.user_id == user_id,
                Quiz.status == "completed",
                Quiz.timestamp >= thirty_days_ago
            )
        ).group_by(
            func.date(Quiz.timestamp),
            Quiz.difficulty_level
        ).order_by(
            func.date(Quiz.timestamp),
            Quiz.difficulty_level
        )
        
        result = await db.execute(stmt)
        trends = []
        
        for row in result:
            trends.append(DifficultyTrend(
                date=row.date,
                difficulty_level=row.difficulty_level,
                average_score=float(row.avg_score),
                questions_count=row.questions_count
            ))
        
        return trends
    
    async def _get_recent_quizzes(self, db: AsyncSession, user_id: UUID) -> List[Dict[str, Any]]:
        """Get recent quiz history."""
        stmt = select(Quiz).where(
            and_(Quiz.user_id == user_id, Quiz.status == "completed")
        ).order_by(desc(Quiz.timestamp)).limit(5)
        
        result = await db.execute(stmt)
        quizzes = result.scalars().all()
        
        return [
            {
                'id': str(quiz.id),
                'topic': quiz.topic,
                'score': float(quiz.score),
                'total_questions': quiz.total_questions,
                'difficulty_level': quiz.difficulty_level,
                'completed_at': quiz.timestamp
            }
            for quiz in quizzes
        ]
    
    async def _get_user_badges(self, db: AsyncSession, user_id: UUID) -> List[Badge]:
        """Get user's badges."""
        stmt = select(Badge).where(Badge.user_id == user_id).order_by(desc(Badge.earned_date))
        result = await db.execute(stmt)
        return result.scalars().all()
    
    async def _get_current_streak(self, db: AsyncSession, user_id: UUID) -> int:
        """Get current streak of consecutive days with completed quizzes."""
        # Get all completed quiz dates
        stmt = select(func.date(Quiz.timestamp)).where(
            and_(Quiz.user_id == user_id, Quiz.status == "completed")
        ).order_by(desc(func.date(Quiz.timestamp)))
        
        result = await db.execute(stmt)
        dates = [row[0] for row in result]
        
        if not dates:
            return 0
        
        # Calculate consecutive days
        streak = 0
        current_date = datetime.utcnow().date()
        
        for date in dates:
            if date == current_date or date == current_date - timedelta(days=streak):
                streak += 1
                current_date = date
            else:
                break
        
        return streak
    
    async def _get_best_streak(self, db: AsyncSession, user_id: UUID) -> int:
        """Get best streak of consecutive days with completed quizzes."""
        # Get all completed quiz dates
        stmt = select(func.date(Quiz.timestamp)).where(
            and_(Quiz.user_id == user_id, Quiz.status == "completed")
        ).order_by(func.date(Quiz.timestamp))
        
        result = await db.execute(stmt)
        dates = [row[0] for row in result]
        
        if not dates:
            return 0
        
        # Calculate best streak
        best_streak = 0
        current_streak = 1
        
        for i in range(1, len(dates)):
            if dates[i] == dates[i-1] + timedelta(days=1):
                current_streak += 1
            else:
                best_streak = max(best_streak, current_streak)
                current_streak = 1
        
        return max(best_streak, current_streak)
    
    async def _generate_recommendations(self, db: AsyncSession, user_id: UUID,
                                      performance_stats: PerformanceStats,
                                      topic_mastery: List[TopicMastery]) -> List[str]:
        """Generate AI-powered learning recommendations."""
        # Prepare performance data for AI
        user_performance = {
            'total_quizzes': performance_stats.total_quizzes,
            'average_score': performance_stats.average_score,
            'accuracy_percentage': performance_stats.accuracy_percentage,
            'strong_topics': [tm.topic for tm in topic_mastery if tm.mastery_score >= 80],
            'weak_topics': [tm.topic for tm in topic_mastery if tm.mastery_score < 60],
            'trend': 'improving' if performance_stats.average_score > 70 else 'stable'
        }
        
        return await self.ai_service.generate_recommendations(user_performance)
    
    async def get_topic_performance(self, db: AsyncSession, user_id: UUID) -> List[TopicPerformance]:
        """Get detailed topic performance analysis."""
        stmt = select(TopicMastery).where(TopicMastery.user_id == user_id)
        result = await db.execute(stmt)
        mastery_records = result.scalars().all()
        
        topic_performances = []
        for mastery in mastery_records:
            accuracy = (mastery.correct_answers / mastery.questions_attempted * 100) if mastery.questions_attempted > 0 else 0
            
            topic_performances.append(TopicPerformance(
                topic=mastery.topic,
                mastery_score=float(mastery.mastery_score),
                questions_attempted=mastery.questions_attempted,
                accuracy=accuracy,
                average_time=float(mastery.average_time)
            ))
        
        return sorted(topic_performances, key=lambda x: x.mastery_score, reverse=True)
    
    async def get_learning_path_recommendations(self, db: AsyncSession, user_id: UUID) -> List[str]:
        """Get personalized learning path recommendations."""
        # Get weak topics
        weak_topics_stmt = select(TopicMastery).where(
            and_(
                TopicMastery.user_id == user_id,
                TopicMastery.mastery_score < 60
            )
        ).order_by(TopicMastery.mastery_score)
        
        result = await db.execute(weak_topics_stmt)
        weak_topics = result.scalars().all()
        
        recommendations = []
        
        if weak_topics:
            top_weak_topics = [t.topic for t in weak_topics[:3]]
            recommendations.append(f"Focus on improving: {', '.join(top_weak_topics)}")
        
        # Get strong topics for advanced learning
        strong_topics_stmt = select(TopicMastery).where(
            and_(
                TopicMastery.user_id == user_id,
                TopicMastery.mastery_score >= 80
            )
        ).order_by(desc(TopicMastery.mastery_score))
        
        result = await db.execute(strong_topics_stmt)
        strong_topics = result.scalars().all()
        
        if strong_topics:
            top_strong_topics = [t.topic for t in strong_topics[:2]]
            recommendations.append(f"Consider advanced topics in: {', '.join(top_strong_topics)}")
        
        # General recommendations
        if not recommendations:
            recommendations.append("Try exploring new topics to broaden your knowledge base")
            recommendations.append("Practice regularly to maintain your skills")
        
        return recommendations
