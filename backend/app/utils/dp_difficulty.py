from typing import List, Dict, Any, Tuple, Optional
from functools import lru_cache
import math
from datetime import datetime, timedelta


class AdaptiveDifficultyCalculator:
    """Dynamic programming-based adaptive difficulty calculator."""
    
    def __init__(self):
        # Weights for different factors
        self.weights = {
            'accuracy': 0.40,
            'time_efficiency': 0.20,
            'topic_mastery': 0.25,
            'streak_bonus': 0.15
        }
        
        # Difficulty levels (1-5)
        self.min_difficulty = 1
        self.max_difficulty = 5
        
        # Time thresholds (in seconds)
        self.time_thresholds = {
            1: 120,  # Easy questions: 2 minutes
            2: 90,   # Medium-easy: 1.5 minutes
            3: 60,   # Medium: 1 minute
            4: 45,   # Hard: 45 seconds
            5: 30    # Very hard: 30 seconds
        }
    
    @lru_cache(maxsize=128)
    def calculate_next_difficulty(self, user_id: str, topic: str, 
                                recent_performance: Tuple[float, ...]) -> int:
        """Calculate the next difficulty level using DP with memoization."""
        if not recent_performance:
            return self.min_difficulty
        
        # Calculate individual scores
        accuracy_score = self._calculate_accuracy_score(recent_performance)
        time_score = self._calculate_time_efficiency_score(recent_performance)
        mastery_score = self._get_topic_mastery_score(user_id, topic)
        streak_score = self._calculate_streak_bonus(recent_performance)
        
        # Weighted combination
        total_score = (
            accuracy_score * self.weights['accuracy'] +
            time_score * self.weights['time_efficiency'] +
            mastery_score * self.weights['topic_mastery'] +
            streak_score * self.weights['streak_bonus']
        )
        
        # Convert to difficulty level
        difficulty = self._score_to_difficulty(total_score)
        
        return max(self.min_difficulty, min(self.max_difficulty, difficulty))
    
    def _calculate_accuracy_score(self, performance: Tuple[float, ...]) -> float:
        """Calculate accuracy score from recent performance."""
        if not performance:
            return 0.5  # Neutral score
        
        # Recent performance (last 10 questions)
        recent = performance[-10:] if len(performance) > 10 else performance
        accuracy = sum(recent) / len(recent)
        
        # Apply exponential smoothing for recent trends
        if len(performance) >= 5:
            recent_accuracy = sum(performance[-5:]) / 5
            older_accuracy = sum(performance[:-5]) / len(performance[:-5])
            # Weight recent performance more heavily
            accuracy = 0.7 * recent_accuracy + 0.3 * older_accuracy
        
        return accuracy
    
    def _calculate_time_efficiency_score(self, performance: Tuple[float, ...]) -> float:
        """Calculate time efficiency score."""
        # This would need actual time data, for now return neutral
        return 0.5
    
    def _get_topic_mastery_score(self, user_id: str, topic: str) -> float:
        """Get topic mastery score from database."""
        # This would query the topic_mastery table
        # For now, return a neutral score
        return 0.5
    
    def _calculate_streak_bonus(self, performance: Tuple[float, ...]) -> float:
        """Calculate streak bonus for consecutive correct answers."""
        if not performance:
            return 0.0
        
        # Count consecutive correct answers from the end
        streak = 0
        for score in reversed(performance):
            if score >= 0.8:  # 80% threshold for "correct"
                streak += 1
            else:
                break
        
        # Convert streak to score (max bonus at 5+ streak)
        return min(1.0, streak / 5.0)
    
    def _score_to_difficulty(self, score: float) -> int:
        """Convert composite score to difficulty level."""
        # Map [0, 1] to [1, 5]
        difficulty = 1 + (score * 4)
        return round(difficulty)
    
    def calculate_question_difficulty(self, question_data: Dict[str, Any]) -> int:
        """Calculate difficulty for a specific question based on its characteristics."""
        base_difficulty = question_data.get('difficulty_level', 1)
        
        # Adjust based on question type
        question_type = question_data.get('type', 'mcq')
        type_multiplier = {
            'mcq': 1.0,
            'true_false': 0.8,
            'short_answer': 1.2,
            'fill_blank': 1.1
        }
        
        adjusted_difficulty = base_difficulty * type_multiplier.get(question_type, 1.0)
        
        # Adjust based on question length/complexity
        question_text = question_data.get('question_text', '')
        if len(question_text) > 200:
            adjusted_difficulty *= 1.1
        elif len(question_text) < 50:
            adjusted_difficulty *= 0.9
        
        return max(1, min(5, round(adjusted_difficulty)))
    
    def get_adaptive_questions(self, available_questions: List[Dict[str, Any]], 
                             target_difficulty: int, count: int = 5) -> List[Dict[str, Any]]:
        """Select questions that match the target difficulty."""
        # Filter questions within difficulty range
        difficulty_range = (max(1, target_difficulty - 1), min(5, target_difficulty + 1))
        
        suitable_questions = [
            q for q in available_questions
            if difficulty_range[0] <= q.get('difficulty_level', 1) <= difficulty_range[1]
        ]
        
        if not suitable_questions:
            # Fallback to all questions if none match
            suitable_questions = available_questions
        
        # Sort by difficulty proximity to target
        suitable_questions.sort(
            key=lambda x: abs(x.get('difficulty_level', 1) - target_difficulty)
        )
        
        return suitable_questions[:count]
    
    def update_topic_mastery(self, user_id: str, topic: str, 
                           performance_data: List[Dict[str, Any]]) -> float:
        """Update and calculate topic mastery score."""
        if not performance_data:
            return 0.0
        
        # Calculate mastery based on recent performance
        recent_scores = [p.get('score', 0) for p in performance_data[-20:]]  # Last 20 questions
        accuracy = sum(recent_scores) / len(recent_scores)
        
        # Weight by recency
        weights = [0.9 ** (len(recent_scores) - i - 1) for i in range(len(recent_scores))]
        weighted_accuracy = sum(s * w for s, w in zip(recent_scores, weights)) / sum(weights)
        
        # Convert to mastery score (0-100)
        mastery_score = weighted_accuracy * 100
        
        return mastery_score
    
    def get_learning_recommendations(self, user_id: str, 
                                   topic_mastery: Dict[str, float]) -> List[str]:
        """Generate AI-powered learning recommendations."""
        recommendations = []
        
        # Find weak topics
        weak_topics = [topic for topic, score in topic_mastery.items() if score < 60]
        strong_topics = [topic for topic, score in topic_mastery.items() if score >= 80]
        
        if weak_topics:
            recommendations.append(f"Focus on improving your understanding of: {', '.join(weak_topics[:3])}")
        
        if strong_topics:
            recommendations.append(f"Great job on: {', '.join(strong_topics[:2])}! Consider exploring advanced topics.")
        
        # General recommendations
        if len(topic_mastery) < 3:
            recommendations.append("Try exploring more diverse topics to broaden your knowledge base.")
        
        if not recommendations:
            recommendations.append("Keep up the great work! Consider taking on more challenging questions.")
        
        return recommendations
    
    def calculate_elo_rating_change(self, current_rating: int, question_difficulty: int, 
                                  is_correct: bool, expected_score: float = 0.5) -> int:
        """Calculate ELO rating change based on question performance."""
        k_factor = 32  # Standard K-factor for ELO
        
        # Adjust K-factor based on question difficulty
        k_factor *= (0.5 + question_difficulty * 0.1)
        
        # Calculate rating change
        actual_score = 1.0 if is_correct else 0.0
        rating_change = k_factor * (actual_score - expected_score)
        
        return round(rating_change)
