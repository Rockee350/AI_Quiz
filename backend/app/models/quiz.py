from sqlalchemy import Column, String, DateTime, Integer, Numeric, ForeignKey, Text, Boolean
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import uuid
from ..core.database import Base


class Quiz(Base):
    __tablename__ = "quizzes"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    topic = Column(String(255), nullable=False)
    timestamp = Column(DateTime(timezone=True), server_default=func.now())
    difficulty_level = Column(Integer, default=1)
    score = Column(Numeric(5, 2), default=0.0)
    time_taken = Column(Integer, default=0)  # in seconds
    total_questions = Column(Integer, default=0)
    correct_answers = Column(Integer, default=0)
    status = Column(String(20), default="in_progress")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    user = relationship("User", back_populates="quizzes")
    questions = relationship("Question", back_populates="quiz", cascade="all, delete-orphan")
    user_answers = relationship("UserAnswer", back_populates="quiz", cascade="all, delete-orphan")


class Question(Base):
    __tablename__ = "questions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    quiz_id = Column(UUID(as_uuid=True), ForeignKey("quizzes.id"), nullable=False, index=True)
    question_text = Column(Text, nullable=False)
    options = Column(JSONB)  # For MCQ options, null for other types
    correct_answer = Column(Text, nullable=False)
    explanation = Column(Text)
    type = Column(String(20), nullable=False)  # mcq, true_false, short_answer, fill_blank
    difficulty_level = Column(Integer, default=1)
    concept_node_id = Column(UUID(as_uuid=True), ForeignKey("concept_nodes.id"), nullable=True)
    order_index = Column(Integer, nullable=False)
    time_limit = Column(Integer, default=60)  # in seconds
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    quiz = relationship("Quiz", back_populates="questions")
    concept_node = relationship("ConceptNode", back_populates="questions")
    user_answers = relationship("UserAnswer", back_populates="question", cascade="all, delete-orphan")


class UserAnswer(Base):
    __tablename__ = "user_answers"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    quiz_id = Column(UUID(as_uuid=True), ForeignKey("quizzes.id"), nullable=False, index=True)
    question_id = Column(UUID(as_uuid=True), ForeignKey("questions.id"), nullable=False, index=True)
    user_answer = Column(Text)
    is_correct = Column(Boolean, default=False)
    time_taken = Column(Integer, default=0)  # in seconds
    submitted_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    user = relationship("User", back_populates="user_answers")
    quiz = relationship("Quiz", back_populates="user_answers")
    question = relationship("Question", back_populates="user_answers")
