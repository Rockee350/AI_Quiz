from pydantic import BaseModel, field_validator
from typing import Optional, List, Dict, Any, Union
from datetime import datetime
from uuid import UUID
from enum import Enum


class QuestionType(str, Enum):
    MCQ = "mcq"
    TRUE_FALSE = "true_false"
    SHORT_ANSWER = "short_answer"
    FILL_BLANK = "fill_blank"


class QuizCreate(BaseModel):
    topic: Optional[str] = None
    content: Optional[str] = None
    file_content: Optional[str] = None
    num_questions: int = 5
    difficulty_level: int = 1
    question_types: Optional[List[str]] = None
    time_per_question: Optional[int] = None


class QuestionResponse(BaseModel):
    id: UUID
    question_text: str
    options: Optional[Union[List[str], Dict[str, Any]]] = None
    type: QuestionType
    difficulty_level: int
    time_limit: int
    order_index: int
    
    @field_validator('options', mode='before')
    @classmethod
    def validate_options(cls, v):
        if v is None:
            return None
        if isinstance(v, list):
            return v
        if isinstance(v, dict):
            return v
        return None
    
    class Config:
        from_attributes = True


class AnswerSubmit(BaseModel):
    question_id: UUID
    user_answer: str
    time_taken: int


class QuizResponse(BaseModel):
    id: UUID
    topic: str
    difficulty_level: int
    total_questions: int
    current_question: Optional[QuestionResponse] = None
    progress: int  # percentage
    status: str
    
    class Config:
        from_attributes = True


class QuestionResult(BaseModel):
    id: UUID
    question_text: str
    user_answer: str
    correct_answer: str
    is_correct: bool
    explanation: Optional[str] = None
    time_taken: int
    
    class Config:
        from_attributes = True


class QuizResult(BaseModel):
    id: UUID
    topic: str
    score: float
    total_questions: int
    correct_answers: int
    time_taken: int
    difficulty_level: int
    questions: List[QuestionResult]
    completed_at: datetime
    
    class Config:
        from_attributes = True


class QuizHistory(BaseModel):
    id: UUID
    topic: str
    score: float
    total_questions: int
    correct_answers: int
    time_taken: int
    difficulty_level: int
    completed_at: datetime
    
    class Config:
        from_attributes = True
