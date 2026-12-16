import google.generativeai as genai
from typing import List, Dict, Any, Optional
import json
import re
from ..core.config import settings
import fitz  # PyMuPDF
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from ..models import Question, UserAnswer
from .question_bank_service import QuestionBankService


class AIService:
    """Service for AI-powered question generation and analysis using Google Gemini."""
    
    def __init__(self):
        if settings.gemini_api_key:
            genai.configure(api_key=settings.gemini_api_key)
            # Prefer stable models first for broader SDK compatibility
            self.model = None
            init_errors = []
            for model_name in [
                'gemini-2.0-flash-exp'
            ]:
                try:
                    self.model = genai.GenerativeModel(model_name)
                    print(f"✅ Successfully initialized Gemini model: {model_name}")
                    break
                except Exception as e:
                    init_errors.append(f"{model_name}: {e}")
            if not self.model:
                print("❌ Failed to initialize Gemini models in order: " + "; ".join(init_errors))
                print("⚠️ Warning: Could not initialize any Gemini model, using fallback")
        else:
            print("⚠️ Warning: No Gemini API key provided, using fallback")
            self.model = None
        
        self.question_bank_service = QuestionBankService()
    
    async def generate_questions(self, topic: str = None, content: str = None, 
                               file_content: str = None, num_questions: int = 5,
                               difficulty_level: int = 1, user_id: str = None,
                               question_types: List[str] = None, db: AsyncSession = None) -> List[Dict[str, Any]]:
        """Generate questions using intelligent question bank and AI generation."""
        
        # First, try to get questions from the question bank
        if db and topic:
            bank_questions = await self.question_bank_service.get_questions_from_bank(
                db=db,
                topic=topic,
                difficulty_level=difficulty_level,
                question_types=question_types,
                num_questions=num_questions,
                user_id=user_id,
                exclude_used=True
            )
            
            if bank_questions and len(bank_questions) >= num_questions:
                print(f"Using {len(bank_questions)} questions from question bank for topic: {topic}")
                return bank_questions[:num_questions]
        
        # If not enough questions in bank, generate new ones with AI
        print(f"Generating new questions with AI for topic: {topic}")
        
        if not self.model:
            raise RuntimeError("AI model is not initialized. Please configure a valid Gemini API key.")
        
        # Get previously asked questions to avoid repetition
        previous_questions = []
        if user_id and db:
            previous_questions = await self._get_previous_questions(db, user_id, topic)
        
        # Prepare input text with better context
        input_text = self._prepare_enhanced_input_text(topic, content, file_content, difficulty_level)
        
        # Generate questions using enhanced AI prompt
        prompt = self._create_enhanced_question_generation_prompt(
            input_text, num_questions, difficulty_level, question_types, previous_questions, topic
        )
        
        try:
            print(f"🤖 Generating {num_questions} questions using Gemini AI for topic: {topic}")
            response = self.model.generate_content(prompt)
            questions = self._parse_ai_response(response.text)
            
            if questions:
                print(f"✅ Successfully generated {len(questions)} questions using AI")
                
                # Add generated questions to the question bank for future use
                if db and topic and questions:
                    await self.question_bank_service.add_questions_to_bank(
                        db=db,
                        questions=questions,
                        topic=topic
                    )
                    print(f"📚 Added {len(questions)} new questions to question bank for topic: {topic}")
                
                return questions[:num_questions]
            else:
                raise ValueError("AI returned no valid questions. Try adjusting topic/content or check model availability.")
        except Exception as e:
            print(f"❌ Error generating questions with AI: {e}")
            raise
    
    def _prepare_input_text(self, topic: str = None, content: str = None, 
                          file_content: str = None) -> str:
        """Prepare input text for question generation."""
        if file_content:
            return f"Content from uploaded file:\n{file_content}"
        elif content:
            return f"Content provided:\n{content}"
        elif topic:
            return f"Topic: {topic}"
        else:
            return "General knowledge"
    
    def _prepare_enhanced_input_text(self, topic: str = None, content: str = None, 
                                   file_content: str = None, difficulty_level: int = 1) -> str:
        """Prepare enhanced input text with difficulty context."""
        base_text = self._prepare_input_text(topic, content, file_content)
        
        # Add difficulty-specific context
        difficulty_context = self._get_difficulty_context(difficulty_level)
        
        return f"{base_text}\n\nDifficulty Level: {difficulty_context}"
    
    def _get_difficulty_context(self, difficulty_level: int) -> str:
        """Get context description for difficulty level."""
        difficulty_contexts = {
            1: "Beginner level - Basic concepts, definitions, simple applications",
            2: "Easy level - Fundamental understanding, basic problem-solving",
            3: "Intermediate level - Application of concepts, moderate complexity",
            4: "Advanced level - Complex problem-solving, deep understanding, analysis",
            5: "Expert level - Advanced concepts, synthesis, critical thinking, complex scenarios"
        }
        return difficulty_contexts.get(difficulty_level, "Intermediate level")
    
    async def _get_previous_questions(self, db: AsyncSession, user_id: str, topic: str) -> List[str]:
        """Get previously asked questions for a user on a specific topic."""
        try:
            # Get questions that the user has already answered
            stmt = (
                select(Question.question_text)
                .join(UserAnswer, Question.id == UserAnswer.question_id)
                .where(
                    UserAnswer.user_id == user_id,
                    Question.question_text.ilike(f'%{topic}%')
                )
                .limit(10)  # Get last 10 questions to avoid repetition
            )
            result = await db.execute(stmt)
            previous_questions = [row[0] for row in result.fetchall()]
            return previous_questions
        except Exception as e:
            print(f"Error getting previous questions: {e}")
            return []

    def _create_enhanced_question_generation_prompt(self, input_text: str, num_questions: int, 
                                                  difficulty_level: int, question_types: List[str] = None,
                                                  previous_questions: List[str] = None, topic: str = None) -> str:
        """Create enhanced prompt for question generation with better difficulty scaling."""
        
        # Enhanced difficulty descriptions with specific requirements
        difficulty_requirements = {
            1: {
                "level": "Beginner",
                "description": "Basic concepts, definitions, simple recall, fundamental understanding",
                "examples": "What is X? Define Y. Which of the following is true about Z?",
                "complexity": "Simple, straightforward questions that test basic knowledge"
            },
            2: {
                "level": "Easy", 
                "description": "Fundamental understanding, basic applications, simple problem-solving",
                "examples": "How does X work? What happens when Y? Which method is used for Z?",
                "complexity": "Questions that require understanding of basic concepts and simple applications"
            },
            3: {
                "level": "Intermediate",
                "description": "Application of concepts, moderate complexity, analysis of relationships",
                "examples": "Compare X and Y. Analyze the relationship between A and B. What would happen if...?",
                "complexity": "Questions that require applying knowledge to solve problems or analyze situations"
            },
            4: {
                "level": "Advanced",
                "description": "Complex problem-solving, deep understanding, synthesis of multiple concepts",
                "examples": "Design a solution for X. Evaluate the effectiveness of Y. What are the implications of Z?",
                "complexity": "Questions that require deep understanding and ability to synthesize multiple concepts"
            },
            5: {
                "level": "Expert",
                "description": "Advanced concepts, critical thinking, complex scenarios, expert-level analysis",
                "examples": "Critically analyze X. Propose an innovative solution for Y. What are the long-term implications of Z?",
                "complexity": "Questions that require expert-level knowledge and critical thinking skills"
            }
        }
        
        diff_req = difficulty_requirements.get(difficulty_level, difficulty_requirements[3])
        
        # Build question types requirement
        if question_types and len(question_types) > 0:
            if 'mix' in question_types or len(question_types) > 1:
                type_requirement = "Create a mix of question types: multiple choice (mcq), true/false, short answer, and fill in the blank"
            else:
                type_requirement = f"Create only {question_types[0]} type questions"
        else:
            type_requirement = "Create a mix of question types: multiple choice (mcq), true/false, short answer, and fill in the blank"
        
        # Build previous questions context
        previous_context = ""
        if previous_questions:
            previous_context = f"""
        
        IMPORTANT: Avoid creating questions similar to these previously asked questions:
        {chr(10).join(f"- {q}" for q in previous_questions[:5])}
        
        Make sure your new questions are different and test different aspects of the topic.
        """
        
        # Topic-specific context
        topic_context = ""
        if topic:
            topic_context = f"""
        
        TOPIC FOCUS: {topic}
        - Create questions that are specifically relevant to {topic}
        - Use terminology and concepts specific to {topic}
        - Ensure questions test knowledge that is directly applicable to {topic}
        - Avoid generic questions that could apply to any topic
        """
        
        prompt = f"""
        You are an expert quiz creator specializing in {topic or 'educational content'}. Generate {num_questions} high-quality quiz questions.

        CONTENT TO BASE QUESTIONS ON:
        {input_text}

        DIFFICULTY LEVEL: {diff_req['level']} ({difficulty_level}/5)
        - Description: {diff_req['description']}
        - Complexity: {diff_req['complexity']}
        - Examples: {diff_req['examples']}

        REQUIREMENTS:
        1. {type_requirement}
        2. Each question must be at {diff_req['level']} level complexity
        3. Questions should be specific to the topic and content provided
        4. For multiple choice questions, provide 4 plausible options with only one correct answer
        5. Include detailed explanations that help learners understand the concept
        6. Questions should test understanding, application, and analysis - not just memorization
        7. Make questions unique and avoid repetition
        8. Use proper terminology and concepts relevant to the topic
        9. Include diverse question types: definitions, case studies, scenarios, "why" questions, "how" questions, practical applications
        10. Create challenging questions that require deep thinking and real-world application
        11. Ensure questions are comprehensive and test multiple aspects of the topic{topic_context}{previous_context}

        QUALITY STANDARDS:
        - Questions should be clear, unambiguous, and well-structured
        - Avoid trick questions or overly complex wording
        - Ensure questions are educationally valuable
        - Make sure answers are factually correct and well-explained
        - Questions should progressively test deeper understanding at this difficulty level
        
        QUESTION TYPE EXAMPLES:
        - Definition: "What is [concept] and how is it defined?"
        - Case Study: "Case Study: A developer needs to [scenario]. What approach should they take?"
        - Scenario: "Scenario: You are working on [situation]. How would you handle this?"
        - Why Questions: "Why is [concept] important in [context]?"
        - How Questions: "How does [concept] work in practice?"
        - Application: "How would you apply [concept] to solve [problem]?"
        - Analysis: "Analyze the relationship between [concept1] and [concept2]"
        - Evaluation: "Evaluate the effectiveness of [approach] for [purpose]"

        Format your response as a JSON array with the following structure:
        [
            {{
                "question_text": "The question text here",
                "type": "mcq|true_false|short_answer|fill_blank",
                "options": ["Option A", "Option B", "Option C", "Option D"] (only for mcq),
                "correct_answer": "The correct answer",
                "explanation": "Detailed explanation of why this is correct and how it relates to the topic",
                "difficulty_level": {difficulty_level}
            }}
        ]

        Make sure the JSON is valid and properly formatted. Focus on creating questions that truly test {diff_req['level']} level understanding of {topic or 'the subject matter'}.
        """
        return prompt
    
    def _parse_ai_response(self, response_text: str) -> List[Dict[str, Any]]:
        """Parse AI response and extract questions."""
        try:
            # Clean the response text
            cleaned_text = self._clean_json_response(response_text)
            
            # Try to parse as JSON
            questions = json.loads(cleaned_text)
            
            # Validate and clean questions
            validated_questions = []
            for i, q in enumerate(questions):
                if self._validate_question(q):
                    validated_questions.append(self._clean_question(q, i))
            
            return validated_questions
        except json.JSONDecodeError as e:
            print(f"Error parsing AI response: {e}")
            # Return empty to trigger upstream enhanced fallback logic
            return []
    
    def _clean_json_response(self, text: str) -> str:
        """Clean AI response to extract valid JSON."""
        # Remove markdown code blocks
        text = re.sub(r'```json\s*', '', text)
        text = re.sub(r'```\s*', '', text)
        
        # Find JSON array
        start_idx = text.find('[')
        end_idx = text.rfind(']') + 1
        
        if start_idx != -1 and end_idx != -1:
            return text[start_idx:end_idx]
        
        return text
    
    def _validate_question(self, question: Dict[str, Any]) -> bool:
        """Validate a question has required fields."""
        required_fields = ['question_text', 'type', 'correct_answer']
        return all(field in question for field in required_fields)
    
    def _clean_question(self, question: Dict[str, Any], index: int) -> Dict[str, Any]:
        """Clean and standardize a question."""
        return {
            'question_text': question['question_text'].strip(),
            'type': question['type'].lower(),
            'options': question.get('options', []),
            'correct_answer': question['correct_answer'].strip(),
            'explanation': question.get('explanation', '').strip(),
            'difficulty_level': question.get('difficulty_level', 1),
            'order_index': index
        }
    
    def _get_enhanced_fallback_questions(self, topic: str, num_questions: int, 
                                       difficulty_level: int, question_types: List[str] = None) -> List[Dict[str, Any]]:
        """Generate enhanced fallback questions with proper difficulty scaling."""
        topic_name = topic or "this subject"
        
        # Create difficulty-specific questions
        difficulty_questions = self._get_difficulty_specific_questions(topic_name, difficulty_level)
        
        # Filter by question types if specified
        if question_types and len(question_types) > 0 and 'mix' not in question_types:
            filtered_questions = [q for q in difficulty_questions if q['type'] in question_types]
            if filtered_questions:
                return filtered_questions[:num_questions]
        
        return difficulty_questions[:num_questions]
    
    def _get_difficulty_specific_questions(self, topic: str, difficulty_level: int) -> List[Dict[str, Any]]:
        """Generate questions specific to difficulty level."""
        
        if difficulty_level == 1:  # Beginner
            return [
                {
                    'question_text': f'What is {topic}?',
                    'type': 'short_answer',
                    'options': [],
                    'correct_answer': f'{topic} is a fundamental concept in this field',
                    'explanation': f'This is a basic definition question about {topic}.',
                    'difficulty_level': 1,
                    'order_index': 0
                },
                {
                    'question_text': f'Is {topic} important to learn?',
                    'type': 'true_false',
                    'options': [],
                    'correct_answer': 'True',
                    'explanation': f'Understanding {topic} is essential for building knowledge in this field.',
                    'difficulty_level': 1,
                    'order_index': 1
                },
                {
                    'question_text': f'Which of the following best describes {topic}?',
                    'type': 'mcq',
                    'options': ['A fundamental concept', 'An advanced technique', 'A simple tool', 'A complex system'],
                    'correct_answer': 'A fundamental concept',
                    'explanation': f'{topic} serves as a foundational concept that other ideas build upon.',
                    'difficulty_level': 1,
                    'order_index': 2
                },
                {
                    'question_text': f'To understand {topic}, you need to know the _____ principles.',
                    'type': 'fill_blank',
                    'options': [],
                    'correct_answer': 'basic',
                    'explanation': f'Basic principles are essential for understanding {topic}.',
                    'difficulty_level': 1,
                    'order_index': 3
                },
                {
                    'question_text': f'What is the primary purpose of {topic}?',
                    'type': 'mcq',
                    'options': ['To gain knowledge', 'To solve problems', 'To understand concepts', 'All of the above'],
                    'correct_answer': 'All of the above',
                    'explanation': f'{topic} serves multiple purposes including gaining knowledge, understanding concepts, and solving problems.',
                    'difficulty_level': 1,
                    'order_index': 4
                }
            ]
        
        elif difficulty_level == 2:  # Easy
            return [
                {
                    'question_text': f'Which of the following best describes {topic}?',
                    'type': 'mcq',
                    'options': ['A fundamental concept', 'An advanced technique', 'A simple tool', 'A complex system'],
                    'correct_answer': 'A fundamental concept',
                    'explanation': f'{topic} serves as a foundational concept that other ideas build upon.',
                    'difficulty_level': 2,
                    'order_index': 0
                },
                {
                    'question_text': f'To understand {topic}, you need to know the _____ principles.',
                    'type': 'fill_blank',
                    'options': [],
                    'correct_answer': 'basic',
                    'explanation': f'Basic principles are essential for understanding {topic}.',
                    'difficulty_level': 2,
                    'order_index': 1
                },
                {
                    'question_text': f'How is {topic} typically used in practice?',
                    'type': 'short_answer',
                    'options': [],
                    'correct_answer': f'{topic} is used in various practical applications to solve real-world problems',
                    'explanation': f'Understanding how {topic} is applied in practice helps build practical knowledge.',
                    'difficulty_level': 2,
                    'order_index': 2
                },
                {
                    'question_text': f'Why is {topic} considered important in this field?',
                    'type': 'mcq',
                    'options': ['It provides foundational knowledge', 'It enables problem-solving', 'It connects to other concepts', 'All of the above'],
                    'correct_answer': 'All of the above',
                    'explanation': f'{topic} is important because it provides foundational knowledge, enables problem-solving, and connects to other concepts.',
                    'difficulty_level': 2,
                    'order_index': 3
                },
                {
                    'question_text': f'What are the key characteristics of {topic}?',
                    'type': 'short_answer',
                    'options': [],
                    'correct_answer': f'{topic} has several key characteristics that define its nature and application',
                    'explanation': f'Understanding the key characteristics of {topic} helps in recognizing and applying it correctly.',
                    'difficulty_level': 2,
                    'order_index': 4
                }
            ]
        
        elif difficulty_level == 3:  # Intermediate
            return [
                {
                    'question_text': f'How does {topic} relate to other concepts in this field?',
                    'type': 'short_answer',
                    'options': [],
                    'correct_answer': f'{topic} connects to multiple other concepts and serves as a bridge between different areas',
                    'explanation': f'Understanding the relationships between {topic} and other concepts is crucial for deeper learning.',
                    'difficulty_level': 3,
                    'order_index': 0
                },
                {
                    'question_text': f'Which approach is most effective for learning {topic}?',
                    'type': 'mcq',
                    'options': ['Memorization only', 'Practical application', 'Theoretical study', 'Combination of theory and practice'],
                    'correct_answer': 'Combination of theory and practice',
                    'explanation': f'Learning {topic} effectively requires both understanding the theory and applying it practically.',
                    'difficulty_level': 3,
                    'order_index': 1
                },
                {
                    'question_text': f'Case Study: A developer is working on a project that requires implementing {topic}. What factors should they consider when choosing the best approach?',
                    'type': 'short_answer',
                    'options': [],
                    'correct_answer': f'They should consider project requirements, performance needs, maintainability, team expertise, and scalability',
                    'explanation': f'Real-world implementation of {topic} requires considering multiple factors beyond just technical knowledge.',
                    'difficulty_level': 3,
                    'order_index': 2
                },
                {
                    'question_text': f'Scenario: You need to explain {topic} to a colleague who is new to this field. How would you structure your explanation?',
                    'type': 'mcq',
                    'options': ['Start with complex details', 'Begin with basic concepts and build up', 'Use only technical jargon', 'Avoid examples'],
                    'correct_answer': 'Begin with basic concepts and build up',
                    'explanation': f'Effective teaching of {topic} requires starting with fundamentals and progressively building complexity.',
                    'difficulty_level': 3,
                    'order_index': 3
                },
                {
                    'question_text': f'What are the common challenges when working with {topic}?',
                    'type': 'short_answer',
                    'options': [],
                    'correct_answer': f'Common challenges include complexity management, performance optimization, debugging, and maintaining code quality',
                    'explanation': f'Understanding potential challenges with {topic} helps in better preparation and problem-solving.',
                    'difficulty_level': 3,
                    'order_index': 4
                }
            ]
        
        elif difficulty_level == 4:  # Advanced
            return [
                {
                    'question_text': f'Analyze the key challenges in mastering {topic}.',
                    'type': 'short_answer',
                    'options': [],
                    'correct_answer': f'Mastering {topic} requires understanding complex interactions, practical application, and critical thinking',
                    'explanation': f'Advanced understanding of {topic} involves analyzing complex relationships and applying knowledge in sophisticated ways.',
                    'difficulty_level': 4,
                    'order_index': 0
                },
                {
                    'question_text': f'What are the implications of advanced knowledge in {topic}?',
                    'type': 'mcq',
                    'options': ['Limited practical value', 'Enhanced problem-solving ability', 'Increased complexity', 'All of the above'],
                    'correct_answer': 'Enhanced problem-solving ability',
                    'explanation': f'Advanced knowledge in {topic} significantly improves one\'s ability to solve complex problems.',
                    'difficulty_level': 4,
                    'order_index': 1
                },
                {
                    'question_text': f'Case Study: A senior developer needs to architect a system using {topic}. What design patterns and principles should they consider?',
                    'type': 'short_answer',
                    'options': [],
                    'correct_answer': f'They should consider scalability, maintainability, performance, security, and adherence to SOLID principles',
                    'explanation': f'Advanced system design with {topic} requires considering multiple architectural patterns and principles.',
                    'difficulty_level': 4,
                    'order_index': 2
                },
                {
                    'question_text': f'Scenario: You\'re debugging a complex issue involving {topic}. What systematic approach would you take?',
                    'type': 'mcq',
                    'options': ['Guess and check', 'Systematic analysis and testing', 'Ignore the problem', 'Rewrite everything'],
                    'correct_answer': 'Systematic analysis and testing',
                    'explanation': f'Advanced debugging of {topic} requires systematic analysis, hypothesis testing, and methodical problem-solving.',
                    'difficulty_level': 4,
                    'order_index': 3
                },
                {
                    'question_text': f'How would you optimize the performance of a system heavily using {topic}?',
                    'type': 'short_answer',
                    'options': [],
                    'correct_answer': f'Performance optimization involves profiling, identifying bottlenecks, implementing caching, and algorithmic improvements',
                    'explanation': f'Advanced performance optimization with {topic} requires deep understanding of system behavior and optimization techniques.',
                    'difficulty_level': 4,
                    'order_index': 4
                }
            ]
        
        else:  # Expert (5)
            return [
                {
                    'question_text': f'Critically evaluate the role of {topic} in modern applications.',
                    'type': 'short_answer',
                    'options': [],
                    'correct_answer': f'{topic} plays a crucial role in modern applications, requiring expert-level understanding and innovative thinking',
                    'explanation': f'Expert-level understanding of {topic} involves critical analysis and innovative application in complex scenarios.',
                    'difficulty_level': 5,
                    'order_index': 0
                },
                {
                    'question_text': f'What innovative approaches can be developed for {topic}?',
                    'type': 'mcq',
                    'options': ['Traditional methods only', 'Combination of existing techniques', 'Novel methodologies', 'All approaches have equal value'],
                    'correct_answer': 'Novel methodologies',
                    'explanation': f'Expert-level work in {topic} often involves developing innovative approaches and methodologies.',
                    'difficulty_level': 5,
                    'order_index': 1
                },
                {
                    'question_text': f'Case Study: You\'re leading a team to build a cutting-edge system using {topic}. What are the key architectural decisions and trade-offs you must consider?',
                    'type': 'short_answer',
                    'options': [],
                    'correct_answer': f'Key considerations include scalability vs complexity, performance vs maintainability, innovation vs risk, and team expertise vs learning curve',
                    'explanation': f'Expert-level system design with {topic} requires balancing multiple competing factors and making informed architectural decisions.',
                    'difficulty_level': 5,
                    'order_index': 2
                },
                {
                    'question_text': f'Scenario: A critical production system using {topic} is experiencing performance degradation. How would you approach this crisis?',
                    'type': 'mcq',
                    'options': ['Panic and restart everything', 'Systematic diagnosis and targeted fixes', 'Blame the infrastructure', 'Ignore until it gets worse'],
                    'correct_answer': 'Systematic diagnosis and targeted fixes',
                    'explanation': f'Expert-level crisis management with {topic} requires calm analysis, systematic diagnosis, and precise intervention.',
                    'difficulty_level': 5,
                    'order_index': 3
                },
                {
                    'question_text': f'How would you design a research project to advance the state-of-the-art in {topic}?',
                    'type': 'short_answer',
                    'options': [],
                    'correct_answer': f'Research design should include literature review, hypothesis formulation, experimental design, data collection, analysis, and peer review',
                    'explanation': f'Expert-level research in {topic} requires rigorous methodology, innovative thinking, and contribution to the field\'s knowledge base.',
                    'difficulty_level': 5,
                    'order_index': 4
                }
            ]
    
    async def generate_explanation(self, question: str, user_answer: str, 
                                correct_answer: str) -> str:
        """Generate explanation for a question answer."""
        if not self.model:
            return f"The correct answer is: {correct_answer}. This explanation is generated when AI service is not available."
        
        prompt = f"""
        Provide a clear and educational explanation for this quiz question:

        Question: {question}
        User's Answer: {user_answer}
        Correct Answer: {correct_answer}

        Please provide:
        1. Whether the user's answer is correct or incorrect
        2. A clear explanation of the correct answer
        3. Why the correct answer is right
        4. If the user was wrong, explain the misconception

        Keep the explanation concise but educational (2-3 sentences).
        """
        
        try:
            response = self.model.generate_content(prompt)
            return response.text.strip()
        except Exception as e:
            print(f"Error generating explanation: {e}")
            return f"The correct answer is: {correct_answer}. Please review the material to understand why this is correct."
    
    async def generate_recommendations(self, user_performance: Dict[str, Any]) -> List[str]:
        """Generate personalized learning recommendations."""
        if not self.model:
            return ["Keep practicing to improve your skills!", "Try different topics to broaden your knowledge."]
        
        prompt = f"""
        Based on this user's quiz performance data, provide 3-5 personalized learning recommendations:

        Performance Data:
        - Total Quizzes: {user_performance.get('total_quizzes', 0)}
        - Average Score: {user_performance.get('average_score', 0):.1f}%
        - Strong Topics: {', '.join(user_performance.get('strong_topics', []))}
        - Weak Topics: {', '.join(user_performance.get('weak_topics', []))}
        - Recent Performance Trend: {user_performance.get('trend', 'stable')}

        Provide specific, actionable recommendations that will help the user improve their learning.
        Each recommendation should be 1-2 sentences and focus on concrete next steps.
        """
        
        try:
            response = self.model.generate_content(prompt)
            # Parse response into list of recommendations
            recommendations = [line.strip() for line in response.text.split('\n') if line.strip()]
            return recommendations[:5]  # Limit to 5 recommendations
        except Exception as e:
            print(f"Error generating recommendations: {e}")
            return ["Keep practicing to improve your skills!", "Try different topics to broaden your knowledge."]
    
    def extract_text_from_pdf(self, pdf_bytes: bytes) -> str:
        """Extract text from PDF using PyMuPDF."""
        try:
            doc = fitz.open(stream=pdf_bytes, filetype="pdf")
            text = ""
            
            for page_num in range(doc.page_count):
                page = doc.load_page(page_num)
                text += page.get_text()
            
            doc.close()
            return text.strip()
        except Exception as e:
            print(f"Error extracting PDF text: {e}")
            return ""
    
    def extract_text_from_file(self, file_bytes: bytes, filename: str) -> str:
        """Extract text from various file types."""
        if filename.lower().endswith('.pdf'):
            return self.extract_text_from_pdf(file_bytes)
        elif filename.lower().endswith('.txt'):
            try:
                return file_bytes.decode('utf-8')
            except UnicodeDecodeError:
                return file_bytes.decode('latin-1')
        else:
            # Try to decode as text
            try:
                return file_bytes.decode('utf-8')
            except UnicodeDecodeError:
                return "Unable to extract text from this file type."
