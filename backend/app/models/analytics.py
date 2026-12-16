from sqlalchemy import Column, String, DateTime, Integer, Numeric, ForeignKey, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import uuid
from ..core.database import Base


class TopicMastery(Base):
    __tablename__ = "topic_mastery"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    topic = Column(String(255), nullable=False)
    mastery_score = Column(Numeric(5, 2), default=0.0)
    questions_attempted = Column(Integer, default=0)
    correct_answers = Column(Integer, default=0)
    average_time = Column(Numeric(8, 2), default=0.0)
    last_updated = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    user = relationship("User", back_populates="topic_mastery")
    
    # Unique constraint
    __table_args__ = (UniqueConstraint('user_id', 'topic', name='_user_topic_uc'),)


class Badge(Base):
    __tablename__ = "badges"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    badge_type = Column(String(50), nullable=False)
    badge_name = Column(String(100), nullable=False)
    badge_description = Column(String(255))
    earned_date = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    user = relationship("User", back_populates="badges")
    
    # Unique constraint
    __table_args__ = (UniqueConstraint('user_id', 'badge_type', name='_user_badge_uc'),)


class LeaderboardCache(Base):
    __tablename__ = "leaderboard_cache"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    global_rank = Column(Integer)
    global_score = Column(Numeric(10, 2), default=0.0)
    topic = Column(String(255))  # NULL for global leaderboard
    topic_rank = Column(Integer)
    topic_score = Column(Numeric(10, 2), default=0.0)
    last_updated = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    user = relationship("User", back_populates="leaderboard_cache")
    
    # Unique constraint
    __table_args__ = (UniqueConstraint('user_id', 'topic', name='_user_topic_leaderboard_uc'),)
