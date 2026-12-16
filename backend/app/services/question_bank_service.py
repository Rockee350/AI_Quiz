from typing import List, Dict, Any, Optional
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, func, desc
from sqlalchemy.orm import selectinload
from ..models import QuestionBank, ConceptNode, UserAnswer, Question
import random


class QuestionBankService:
    """Service for managing the question bank and intelligent question selection."""
    
    def __init__(self):
        pass
    
    async def get_questions_from_bank(
        self, 
        db: AsyncSession, 
        topic: str, 
        difficulty_level: int, 
        question_types: List[str] = None,
        num_questions: int = 5,
        user_id: str = None,
        exclude_used: bool = True
    ) -> List[Dict[str, Any]]:
        """Get questions from the question bank with intelligent selection."""
        
        # Build query conditions
        conditions = [
            QuestionBank.is_active == True,
            QuestionBank.difficulty_level == difficulty_level
        ]
        
        # Topic matching (exact or similar)
        topic_conditions = [
            QuestionBank.topic.ilike(f'%{topic}%'),
            QuestionBank.subtopic.ilike(f'%{topic}%')
        ]
        conditions.append(or_(*topic_conditions))
        
        # Question type filtering
        if question_types and 'mix' not in question_types:
            conditions.append(QuestionBank.question_type.in_(question_types))
        
        # Exclude recently used questions for this user
        if exclude_used and user_id:
            used_question_ids = await self._get_recently_used_questions(db, user_id, topic)
            if used_question_ids:
                conditions.append(~QuestionBank.id.in_(used_question_ids))
        
        # Execute query
        stmt = (
            select(QuestionBank)
            .where(and_(*conditions))
            .order_by(QuestionBank.usage_count.asc(), func.random())  # Prefer less used questions
            .limit(num_questions * 2)  # Get more than needed for better selection
        )
        
        result = await db.execute(stmt)
        questions = result.scalars().all()
        
        if not questions:
            return []
        
        # Convert to dict format and select best questions
        question_dicts = []
        for q in questions:
            question_dicts.append({
                'id': str(q.id),
                'question_text': q.question_text,
                'type': q.question_type,
                'options': q.options or [],
                'correct_answer': q.correct_answer,
                'explanation': q.explanation or '',
                'difficulty_level': q.difficulty_level,
                'topic': q.topic,
                'subtopic': q.subtopic,
                'tags': q.tags or [],
                'source': 'question_bank'
            })
        
        # Intelligent selection based on variety and quality
        selected_questions = self._select_best_questions(question_dicts, num_questions, question_types)
        
        # Update usage count for selected questions
        await self._update_usage_count(db, [q['id'] for q in selected_questions])
        
        return selected_questions
    
    async def _get_recently_used_questions(self, db: AsyncSession, user_id: str, topic: str) -> List[str]:
        """Get recently used question IDs for a user on a specific topic."""
        try:
            stmt = (
                select(Question.id)
                .join(UserAnswer, Question.id == UserAnswer.question_id)
                .where(
                    UserAnswer.user_id == user_id,
                    Question.question_text.ilike(f'%{topic}%')
                )
                .order_by(desc(UserAnswer.submitted_at))
                .limit(20)  # Get last 20 questions
            )
            result = await db.execute(stmt)
            return [str(row[0]) for row in result.fetchall()]
        except Exception as e:
            print(f"Error getting recently used questions: {e}")
            return []
    
    def _select_best_questions(
        self, 
        questions: List[Dict[str, Any]], 
        num_questions: int, 
        question_types: List[str] = None
    ) -> List[Dict[str, Any]]:
        """Intelligently select the best questions based on variety and quality."""
        
        if len(questions) <= num_questions:
            return questions
        
        # If specific question types requested, ensure we have variety
        if question_types and 'mix' not in question_types:
            selected = []
            questions_by_type = {}
            
            # Group questions by type
            for q in questions:
                q_type = q['type']
                if q_type not in questions_by_type:
                    questions_by_type[q_type] = []
                questions_by_type[q_type].append(q)
            
            # Select from each type proportionally
            for q_type in question_types:
                if q_type in questions_by_type:
                    type_questions = questions_by_type[q_type]
                    num_from_type = max(1, num_questions // len(question_types))
                    selected.extend(random.sample(type_questions, min(num_from_type, len(type_questions))))
            
            # Fill remaining slots randomly
            remaining = num_questions - len(selected)
            if remaining > 0:
                remaining_questions = [q for q in questions if q not in selected]
                selected.extend(random.sample(remaining_questions, min(remaining, len(remaining_questions))))
            
            return selected[:num_questions]
        
        # For mixed types, ensure variety
        else:
            # Group by type and select proportionally
            questions_by_type = {}
            for q in questions:
                q_type = q['type']
                if q_type not in questions_by_type:
                    questions_by_type[q_type] = []
                questions_by_type[q_type].append(q)
            
            selected = []
            types = list(questions_by_type.keys())
            
            # Distribute questions across types
            for i in range(num_questions):
                q_type = types[i % len(types)]
                if questions_by_type[q_type]:
                    selected.append(questions_by_type[q_type].pop(0))
            
            return selected
    
    async def _update_usage_count(self, db: AsyncSession, question_ids: List[str]):
        """Update usage count for selected questions."""
        try:
            for question_id in question_ids:
                stmt = (
                    select(QuestionBank)
                    .where(QuestionBank.id == question_id)
                )
                result = await db.execute(stmt)
                question = result.scalar_one_or_none()
                if question:
                    question.usage_count += 1
            await db.commit()
        except Exception as e:
            print(f"Error updating usage count: {e}")
    
    async def add_questions_to_bank(
        self, 
        db: AsyncSession, 
        questions: List[Dict[str, Any]], 
        topic: str, 
        subtopic: str = None
    ) -> List[str]:
        """Add generated questions to the question bank."""
        added_question_ids = []
        
        for q_data in questions:
            try:
                # Check if similar question already exists
                existing = await self._check_similar_question(db, q_data['question_text'], topic)
                if existing:
                    continue
                
                question = QuestionBank(
                    topic=topic,
                    subtopic=subtopic,
                    question_text=q_data['question_text'],
                    options=q_data.get('options'),
                    correct_answer=q_data['correct_answer'],
                    explanation=q_data.get('explanation', ''),
                    question_type=q_data['type'],
                    difficulty_level=q_data.get('difficulty_level', 1),
                    tags=q_data.get('tags', []),
                    source='ai_generated'
                )
                
                db.add(question)
                await db.flush()
                added_question_ids.append(str(question.id))
                
            except Exception as e:
                print(f"Error adding question to bank: {e}")
                continue
        
        await db.commit()
        return added_question_ids
    
    async def _check_similar_question(self, db: AsyncSession, question_text: str, topic: str) -> bool:
        """Check if a similar question already exists in the bank."""
        try:
            stmt = (
                select(QuestionBank)
                .where(
                    and_(
                        QuestionBank.topic == topic,
                        QuestionBank.question_text.ilike(f'%{question_text[:50]}%')  # Check first 50 chars
                    )
                )
                .limit(1)
            )
            result = await db.execute(stmt)
            return result.scalar_one_or_none() is not None
        except Exception as e:
            print(f"Error checking similar question: {e}")
            return False
    
    async def get_topic_statistics(self, db: AsyncSession, topic: str) -> Dict[str, Any]:
        """Get statistics about questions available for a topic."""
        try:
            stmt = (
                select(
                    QuestionBank.difficulty_level,
                    QuestionBank.question_type,
                    func.count(QuestionBank.id).label('count')
                )
                .where(
                    and_(
                        QuestionBank.is_active == True,
                        or_(
                            QuestionBank.topic.ilike(f'%{topic}%'),
                            QuestionBank.subtopic.ilike(f'%{topic}%')
                        )
                    )
                )
                .group_by(QuestionBank.difficulty_level, QuestionBank.question_type)
            )
            
            result = await db.execute(stmt)
            stats = {}
            
            for row in result.fetchall():
                diff_level = row.difficulty_level
                q_type = row.question_type
                count = row.count
                
                if diff_level not in stats:
                    stats[diff_level] = {}
                stats[diff_level][q_type] = count
            
            return stats
        except Exception as e:
            print(f"Error getting topic statistics: {e}")
            return {}
    
    async def create_concept_hierarchy(self, db: AsyncSession, topic: str, subtopics: List[str] = None):
        """Create or update concept hierarchy for a topic."""
        try:
            # Create or get root topic node
            root_stmt = select(ConceptNode).where(
                and_(
                    ConceptNode.name == topic,
                    ConceptNode.parent_id.is_(None)
                )
            )
            root_result = await db.execute(root_stmt)
            root_node = root_result.scalar_one_or_none()
            
            if not root_node:
                root_node = ConceptNode(
                    name=topic,
                    description=f"Root concept for {topic}",
                    level=0,
                    path=topic
                )
                db.add(root_node)
                await db.flush()
            
            # Create subtopic nodes
            if subtopics:
                for subtopic in subtopics:
                    subtopic_stmt = select(ConceptNode).where(
                        and_(
                            ConceptNode.name == subtopic,
                            ConceptNode.parent_id == root_node.id
                        )
                    )
                    subtopic_result = await db.execute(subtopic_stmt)
                    subtopic_node = subtopic_result.scalar_one_or_none()
                    
                    if not subtopic_node:
                        subtopic_node = ConceptNode(
                            name=subtopic,
                            description=f"Subtopic: {subtopic}",
                            parent_id=root_node.id,
                            level=1,
                            path=f"{topic}/{subtopic}"
                        )
                        db.add(subtopic_node)
            
            await db.commit()
            
        except Exception as e:
            print(f"Error creating concept hierarchy: {e}")
            await db.rollback()
