from typing import List, Dict, Any, Optional
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, delete
from sqlalchemy.orm import selectinload
from ..models import Quiz, Question, UserAnswer, User, TopicMastery, Badge
from ..schemas import QuizCreate, AnswerSubmit
from ..utils import QuizQueueManager, AdaptiveDifficultyCalculator, ConceptTree
from .ai_service import AIService
import asyncio


class QuizService:
    """Service for managing quiz operations."""
    
    def __init__(self):
        self.ai_service = AIService()
        self.queue_manager = QuizQueueManager()
        self.difficulty_calculator = AdaptiveDifficultyCalculator()
        self.concept_tree = ConceptTree()
    
    async def create_quiz(self, db: AsyncSession, user_id: UUID, 
                         quiz_data: QuizCreate) -> Quiz:
        """Create a new quiz with AI-generated questions."""
        # Generate questions using AI (will raise if generation fails)
        questions_data = await self.ai_service.generate_questions(
            topic=quiz_data.topic,
            content=quiz_data.content,
            file_content=quiz_data.file_content,
            num_questions=quiz_data.num_questions,
            difficulty_level=quiz_data.difficulty_level,
            user_id=str(user_id),
            question_types=getattr(quiz_data, 'question_types', None),
            db=db
        )

        if not questions_data or len(questions_data) == 0:
            raise ValueError("No questions generated for the provided input.")
        
        # Create quiz record
        quiz = Quiz(
            user_id=user_id,
            topic=quiz_data.topic or "General",
            difficulty_level=quiz_data.difficulty_level,
            total_questions=len(questions_data),
            status="in_progress"
        )
        
        db.add(quiz)
        await db.flush()  # Get the quiz ID
        
        # Create question records
        questions = []
        # Use provided time per question if any
        default_time_limit = quiz_data.time_per_question or 60
        for i, q_data in enumerate(questions_data):
            question = Question(
                quiz_id=quiz.id,
                question_text=q_data['question_text'],
                options=q_data.get('options'),
                correct_answer=q_data['correct_answer'],
                explanation=q_data.get('explanation'),
                type=q_data['type'],
                difficulty_level=q_data.get('difficulty_level', 1),
                order_index=i,
                time_limit=q_data.get('time_limit') or default_time_limit
            )
            questions.append(question)
            db.add(question)
        
        await db.commit()
        
        # Setup quiz queue
        questions_dict = [
            {
                'id': str(q.id),
                'question_text': q.question_text,
                'options': q.options,
                'type': q.type,
                'difficulty_level': q.difficulty_level,
                'order_index': q.order_index,
                'time_limit': q.time_limit
            }
            for q in questions
        ]
        
        self.queue_manager.create_quiz_queue(quiz.id, questions_dict)
        
        return quiz
    
    async def get_next_question(self, db: AsyncSession, quiz_id: UUID, 
                              user_id: UUID) -> Optional[Dict[str, Any]]:
        """Get the next question for a quiz."""
        # Verify quiz belongs to user
        quiz = await db.get(Quiz, quiz_id)
        if not quiz or quiz.user_id != user_id:
            return None
        
        # Peek at the next question without removing it from queue
        question_data = self.queue_manager.peek_next_question(quiz_id)
        if not question_data:
            return None
        
        # Return the question data directly from the queue + simple progress
        current_index = question_data['order_index'] + 1
        total = quiz.total_questions or 0
        remaining = max(total - current_index, 0)
        return {
            'id': question_data['id'],
            'question_text': question_data['question_text'],
            'options': question_data['options'],
            'type': question_data['type'],
            'difficulty_level': question_data['difficulty_level'],
            'time_limit': question_data['time_limit'],
            'order_index': question_data['order_index'],
            'progress': {
                'current': current_index,
                'total': total,
                'remaining': remaining
            }
        }
    
    async def submit_answer(self, db: AsyncSession, quiz_id: UUID, user_id: UUID,
                          answer_data: AnswerSubmit) -> Dict[str, Any]:
        """Submit an answer for a question."""
        # Get question
        stmt = select(Question).where(Question.id == answer_data.question_id)
        result = await db.execute(stmt)
        question = result.scalar_one_or_none()
        
        if not question:
            return {'error': 'Question not found'}
        
        # Check if answer is correct
        is_correct = self._check_answer(question, answer_data.user_answer)
        
        # Create user answer record
        user_answer = UserAnswer(
            user_id=user_id,
            quiz_id=quiz_id,
            question_id=answer_data.question_id,
            user_answer=answer_data.user_answer,
            is_correct=is_correct,
            time_taken=answer_data.time_taken
        )
        
        db.add(user_answer)
        
        # Update quiz progress
        quiz = await db.get(Quiz, quiz_id)
        if quiz:
            if is_correct:
                quiz.correct_answers = (quiz.correct_answers or 0) + 1
            quiz.time_taken = (quiz.time_taken or 0) + answer_data.time_taken
        
        await db.commit()
        
        # Remove the current question from the queue since it's been answered
        self.queue_manager.get_next_question(quiz_id)
        
        # Check if quiz is complete
        is_complete = self.queue_manager.is_quiz_complete(quiz_id)
        if is_complete:
            await self._complete_quiz(db, quiz_id, user_id)
        
        return {
            'is_correct': is_correct,
            'correct_answer': question.correct_answer,
            'explanation': question.explanation,
            'is_complete': is_complete
        }
    
    def _check_answer(self, question: Question, user_answer: str) -> bool:
        """Check if user answer is correct."""
        correct_answer = question.correct_answer.lower().strip()
        user_answer_clean = user_answer.lower().strip()
        
        if question.type == 'true_false':
            return correct_answer == user_answer_clean
        elif question.type == 'mcq':
            return correct_answer == user_answer_clean
        elif question.type in ['short_answer', 'fill_blank']:
            # More flexible matching for text answers
            return self._fuzzy_match(correct_answer, user_answer_clean)
        
        return False
    
    def _fuzzy_match(self, correct: str, user: str) -> bool:
        """Fuzzy matching for text answers."""
        # Remove common words and normalize
        common_words = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by'}
        
        correct_words = set(correct.split()) - common_words
        user_words = set(user.split()) - common_words
        
        # Check if most words match
        if not correct_words:
            return correct == user
        
        match_ratio = len(correct_words & user_words) / len(correct_words)
        return match_ratio >= 0.7  # 70% word match
    
    async def _complete_quiz(self, db: AsyncSession, quiz_id: UUID, user_id: UUID):
        """Complete a quiz and update analytics."""
        # Get quiz with all answers
        stmt = (
            select(Quiz)
            .options(selectinload(Quiz.user_answers))
            .where(Quiz.id == quiz_id)
        )
        result = await db.execute(stmt)
        quiz = result.scalar_one_or_none()
        
        if not quiz:
            return
        
        # Calculate final score
        total_questions = quiz.total_questions
        correct_answers = quiz.correct_answers or 0
        score = (correct_answers / total_questions * 100) if total_questions > 0 else 0
        
        # Update quiz
        quiz.score = score
        quiz.status = "completed"
        
        # Update topic mastery
        await self._update_topic_mastery(db, user_id, quiz.topic, quiz.user_answers)
        
        # Check for badges
        await self._check_and_award_badges(db, user_id, quiz)
        
        # Update ELO rating
        await self._update_elo_rating(db, user_id, quiz)
        
        await db.commit()
    
    async def _update_topic_mastery(self, db: AsyncSession, user_id: UUID, 
                                  topic: str, user_answers: List[UserAnswer]):
        """Update topic mastery based on quiz performance."""
        # Get existing mastery or create new
        stmt = select(TopicMastery).where(
            TopicMastery.user_id == user_id,
            TopicMastery.topic == topic
        )
        result = await db.execute(stmt)
        mastery = result.scalar_one_or_none()
        
        if not mastery:
            mastery = TopicMastery(user_id=user_id, topic=topic)
            db.add(mastery)
        
        # Update mastery stats
        mastery.questions_attempted = (mastery.questions_attempted or 0) + len(user_answers)
        mastery.correct_answers = (mastery.correct_answers or 0) + sum(1 for answer in user_answers if answer.is_correct)
        
        if mastery.questions_attempted > 0:
            mastery.mastery_score = (mastery.correct_answers / mastery.questions_attempted) * 100
        
        # Update average time
        total_time = sum(answer.time_taken or 0 for answer in user_answers)
        mastery.average_time = total_time / len(user_answers) if user_answers else 0
    
    async def _check_and_award_badges(self, db: AsyncSession, user_id: UUID, quiz: Quiz):
        """Check and award badges based on quiz performance."""
        badges_to_check = []
        
        # First quiz badge
        user_quiz_count = await self._get_user_quiz_count(db, user_id)
        if user_quiz_count == 1:
            badges_to_check.append(("first_quiz", "First Quiz", "Completed your first quiz!"))
        
        # Perfect score badge
        if quiz.score == 100:
            badges_to_check.append(("perfect_score", "Perfect Score", "Got 100% on a quiz!"))
        
        # Speed demon badge (completed in under 2 minutes per question)
        avg_time_per_question = (quiz.time_taken or 0) / quiz.total_questions if quiz.total_questions > 0 else 0
        if avg_time_per_question < 120:  # 2 minutes
            badges_to_check.append(("speed_demon", "Speed Demon", "Completed quiz quickly!"))
        
        # Award badges
        for badge_type, badge_name, badge_desc in badges_to_check:
            await self._award_badge(db, user_id, badge_type, badge_name, badge_desc)
    
    async def _award_badge(self, db: AsyncSession, user_id: UUID, badge_type: str,
                         badge_name: str, badge_description: str):
        """Award a badge to a user."""
        # Check if badge already exists
        stmt = select(Badge).where(
            Badge.user_id == user_id,
            Badge.badge_type == badge_type
        )
        result = await db.execute(stmt)
        existing_badge = result.scalar_one_or_none()
        
        if not existing_badge:
            badge = Badge(
                user_id=user_id,
                badge_type=badge_type,
                badge_name=badge_name,
                badge_description=badge_description
            )
            db.add(badge)
    
    async def _get_user_quiz_count(self, db: AsyncSession, user_id: UUID) -> int:
        """Get total number of completed quizzes for a user."""
        stmt = select(Quiz).where(
            Quiz.user_id == user_id,
            Quiz.status == "completed"
        )
        result = await db.execute(stmt)
        quizzes = result.scalars().all()
        return len(quizzes)
    
    async def _update_elo_rating(self, db: AsyncSession, user_id: UUID, quiz: Quiz):
        """Update user's ELO rating based on quiz performance."""
        user = await db.get(User, user_id)
        if not user:
            return
        
        # Calculate ELO change based on performance
        expected_score = 0.5  # Default expectation
        actual_score = (quiz.score or 0) / 100  # Convert to 0-1 scale
        
        elo_change = self.difficulty_calculator.calculate_elo_rating_change(
            user.elo_rating, quiz.difficulty_level, actual_score > expected_score, expected_score
        )
        
        user.elo_rating += elo_change
        user.elo_rating = max(100, min(3000, user.elo_rating))  # Clamp between 100-3000
    
    async def get_quiz_results(self, db: AsyncSession, quiz_id: UUID, 
                             user_id: UUID) -> Optional[Dict[str, Any]]:
        """Get complete quiz results with explanations."""
        # Get quiz
        stmt = (
            select(Quiz)
            .options(selectinload(Quiz.questions), selectinload(Quiz.user_answers))
            .where(Quiz.id == quiz_id, Quiz.user_id == user_id)
        )
        result = await db.execute(stmt)
        quiz = result.scalar_one_or_none()
        
        if not quiz or quiz.status != "completed":
            return None
        
        # Build results
        questions_results = []
        for question in quiz.questions:
            # Find user's answer
            user_answer = next(
                (ua for ua in quiz.user_answers if ua.question_id == question.id),
                None
            )
            
            questions_results.append({
                'id': str(question.id),
                'question_text': question.question_text,
                'user_answer': user_answer.user_answer if user_answer else None,
                'correct_answer': question.correct_answer,
                'is_correct': user_answer.is_correct if user_answer else False,
                'explanation': question.explanation,
                'time_taken': user_answer.time_taken if user_answer else 0
            })
        
        return {
            'id': str(quiz.id),
            'topic': quiz.topic,
            'score': float(quiz.score),
            'total_questions': quiz.total_questions,
            'correct_answers': quiz.correct_answers,
            'time_taken': quiz.time_taken,
            'difficulty_level': quiz.difficulty_level,
            'questions': questions_results,
            'completed_at': quiz.updated_at
        }
