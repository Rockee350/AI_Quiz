from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional
from uuid import UUID
from ..core.database import get_db
from ..api.auth import get_current_user
from ..models import User
from ..schemas import QuizCreate, QuizResponse, QuestionResponse, AnswerSubmit, QuizResult
from ..services import QuizService, AIService
import base64

router = APIRouter()
quiz_service = QuizService()
ai_service = AIService()


@router.post("/generate", response_model=QuizResponse)
async def generate_quiz(
    quiz_data: QuizCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Generate a new quiz with AI-powered questions."""
    try:
        quiz = await quiz_service.create_quiz(db, current_user.id, quiz_data)
        
        # Get first question
        first_question = await quiz_service.get_next_question(db, quiz.id, current_user.id)
        
        return QuizResponse(
            id=quiz.id,
            topic=quiz.topic,
            difficulty_level=quiz.difficulty_level,
            total_questions=quiz.total_questions,
            current_question=first_question,
            progress=0,
            status=quiz.status
        )
    except (ValueError, RuntimeError) as e:
        # Input or model-related errors → client-visible 400
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate quiz: {str(e)}"
        )


@router.post("/generate-from-file", response_model=QuizResponse)
async def generate_quiz_from_file(
    file: UploadFile = File(...),
    num_questions: int = 5,
    difficulty_level: int = 1,
    question_types: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Generate quiz from uploaded file (PDF or text)."""
    try:
        # Read file content
        file_content = await file.read()
        
        # Extract text based on file type
        if file.filename.lower().endswith('.pdf'):
            text_content = ai_service.extract_text_from_pdf(file_content)
        else:
            text_content = ai_service.extract_text_from_file(file_content, file.filename)
        
        if not text_content:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Could not extract text from file"
            )
        
        # Parse question types if provided
        parsed_question_types = None
        if question_types:
            try:
                import json
                parsed_question_types = json.loads(question_types)
            except:
                parsed_question_types = [question_types]
        
        # Create quiz data
        quiz_data = QuizCreate(
            topic=file.filename,
            file_content=text_content,
            num_questions=num_questions,
            difficulty_level=difficulty_level,
            question_types=parsed_question_types
        )
        
        quiz = await quiz_service.create_quiz(db, current_user.id, quiz_data)
        
        # Get first question
        first_question = await quiz_service.get_next_question(db, quiz.id, current_user.id)
        
        return QuizResponse(
            id=quiz.id,
            topic=quiz.topic,
            difficulty_level=quiz.difficulty_level,
            total_questions=quiz.total_questions,
            current_question=first_question,
            progress=0,
            status=quiz.status
        )
    except HTTPException:
        raise
    except (ValueError, RuntimeError) as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate quiz from file: {str(e)}"
        )


@router.get("/{quiz_id}/next", response_model=QuestionResponse)
async def get_next_question(
    quiz_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get the next question in the quiz."""
    question = await quiz_service.get_next_question(db, quiz_id, current_user.id)
    
    if not question:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No more questions available"
        )
    
    return QuestionResponse(**question)


@router.post("/{quiz_id}/submit")
async def submit_answer(
    quiz_id: UUID,
    answer_data: AnswerSubmit,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Submit an answer for a question."""
    try:
        result = await quiz_service.submit_answer(db, quiz_id, current_user.id, answer_data)
        
        if 'error' in result:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=result['error']
            )
        
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to submit answer: {str(e)}"
        )


@router.get("/{quiz_id}/results", response_model=QuizResult)
async def get_quiz_results(
    quiz_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get complete quiz results with explanations."""
    results = await quiz_service.get_quiz_results(db, quiz_id, current_user.id)
    
    if not results:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Quiz not found or not completed"
        )
    
    return QuizResult(**results)


@router.get("/{quiz_id}/progress")
async def get_quiz_progress(
    quiz_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get quiz progress information."""
    progress = quiz_service.queue_manager.get_progress(quiz_id)
    
    if not progress:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Quiz not found"
        )
    
    return {
        "current_question": progress["current"],
        "total_questions": progress["total"],
        "remaining_questions": progress["remaining"],
        "progress_percentage": (progress["current"] / progress["total"] * 100) if progress["total"] > 0 else 0
    }
