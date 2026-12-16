from sqlalchemy import Column, String, DateTime, Integer, Text, Boolean, ForeignKey
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import uuid
from ..core.database import Base


class QuestionBank(Base):
    """Model for storing a bank of questions organized by topic, subtopic, and difficulty."""
    
    __tablename__ = "question_bank"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    topic = Column(String(255), nullable=False, index=True)
    subtopic = Column(String(255), nullable=True, index=True)
    question_text = Column(Text, nullable=False)
    options = Column(JSONB)  # For MCQ options, null for other types
    correct_answer = Column(Text, nullable=False)
    explanation = Column(Text)
    question_type = Column(String(20), nullable=False)  # mcq, true_false, short_answer, fill_blank
    difficulty_level = Column(Integer, nullable=False, index=True)  # 1-5
    tags = Column(JSONB)  # Additional tags for better categorization
    source = Column(String(100), default="ai_generated")  # ai_generated, manual, imported
    is_active = Column(Boolean, default=True)
    usage_count = Column(Integer, default=0)  # Track how many times this question has been used
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships - removed problematic relationship for now


# ConceptNode is already defined in concept.py, so we'll use that one
