from collections import deque
from typing import List, Dict, Any, Optional
from uuid import UUID
import random


class QuizQueueManager:
    """Manages the queue for question sequencing in quizzes."""
    
    def __init__(self):
        self.quiz_queues: Dict[UUID, deque] = {}
        self.current_question_index: Dict[UUID, int] = {}
        self.quiz_questions: Dict[UUID, List[Dict[str, Any]]] = {}
    
    def create_quiz_queue(self, quiz_id: UUID, questions: List[Dict[str, Any]], 
                         shuffle: bool = True) -> None:
        """Create a new quiz queue with questions."""
        # Sort questions by order_index if not shuffled
        if not shuffle:
            questions = sorted(questions, key=lambda x: x.get('order_index', 0))
        else:
            # Shuffle but maintain some logical order (easier questions first)
            questions = self._smart_shuffle(questions)
        
        self.quiz_questions[quiz_id] = questions
        self.quiz_queues[quiz_id] = deque(questions)
        self.current_question_index[quiz_id] = 0
    
    def _smart_shuffle(self, questions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Shuffle questions while maintaining some logical order."""
        # Group by difficulty
        difficulty_groups = {}
        for q in questions:
            diff = q.get('difficulty_level', 1)
            if diff not in difficulty_groups:
                difficulty_groups[diff] = []
            difficulty_groups[diff].append(q)
        
        # Shuffle within each difficulty group
        shuffled_questions = []
        for diff in sorted(difficulty_groups.keys()):
            group = difficulty_groups[diff]
            random.shuffle(group)
            shuffled_questions.extend(group)
        
        return shuffled_questions
    
    def get_next_question(self, quiz_id: UUID) -> Optional[Dict[str, Any]]:
        """Get the next question from the queue."""
        if quiz_id not in self.quiz_queues or not self.quiz_queues[quiz_id]:
            return None
        
        question = self.quiz_queues[quiz_id].popleft()
        self.current_question_index[quiz_id] += 1
        return question
    
    def peek_next_question(self, quiz_id: UUID) -> Optional[Dict[str, Any]]:
        """Peek at the next question without removing it."""
        if quiz_id not in self.quiz_queues or not self.quiz_queues[quiz_id]:
            return None
        
        return self.quiz_queues[quiz_id][0]
    
    def get_remaining_count(self, quiz_id: UUID) -> int:
        """Get the number of remaining questions."""
        if quiz_id not in self.quiz_queues:
            return 0
        return len(self.quiz_queues[quiz_id])
    
    def get_total_questions(self, quiz_id: UUID) -> int:
        """Get the total number of questions in the quiz."""
        if quiz_id not in self.quiz_questions:
            return 0
        return len(self.quiz_questions[quiz_id])
    
    def get_progress(self, quiz_id: UUID) -> Dict[str, int]:
        """Get quiz progress information."""
        if quiz_id not in self.quiz_questions:
            return {"current": 0, "total": 0, "remaining": 0}
        
        total = len(self.quiz_questions[quiz_id])
        current = self.current_question_index.get(quiz_id, 0)
        remaining = self.get_remaining_count(quiz_id)
        
        return {
            "current": current,
            "total": total,
            "remaining": remaining
        }
    
    def is_quiz_complete(self, quiz_id: UUID) -> bool:
        """Check if the quiz is complete."""
        return self.get_remaining_count(quiz_id) == 0
    
    def reset_quiz_queue(self, quiz_id: UUID) -> None:
        """Reset the quiz queue to the beginning."""
        if quiz_id in self.quiz_questions:
            questions = self.quiz_questions[quiz_id]
            self.quiz_queues[quiz_id] = deque(questions)
            self.current_question_index[quiz_id] = 0
    
    def remove_quiz(self, quiz_id: UUID) -> None:
        """Remove a quiz from the queue manager."""
        self.quiz_queues.pop(quiz_id, None)
        self.current_question_index.pop(quiz_id, None)
        self.quiz_questions.pop(quiz_id, None)
    
    def get_question_by_index(self, quiz_id: UUID, index: int) -> Optional[Dict[str, Any]]:
        """Get a specific question by index."""
        if quiz_id not in self.quiz_questions:
            return None
        
        questions = self.quiz_questions[quiz_id]
        if 0 <= index < len(questions):
            return questions[index]
        return None
    
    def reorder_questions(self, quiz_id: UUID, new_order: List[int]) -> bool:
        """Reorder questions based on new indices."""
        if quiz_id not in self.quiz_questions:
            return False
        
        questions = self.quiz_questions[quiz_id]
        if len(new_order) != len(questions):
            return False
        
        try:
            reordered_questions = [questions[i] for i in new_order]
            self.quiz_questions[quiz_id] = reordered_questions
            self.reset_quiz_queue(quiz_id)
            return True
        except IndexError:
            return False
