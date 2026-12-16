#!/usr/bin/env python3
"""
Script to create question bank tables in the database.
Run this script to add the new question bank functionality.
"""

import asyncio
import sys
import os

# Add the backend directory to the Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.core.database import engine, Base
from app.models.question_bank import QuestionBank
from app.models import User, RefreshToken, Quiz, Question, UserAnswer, TopicMastery, Badge, LeaderboardCache, ConceptNode


async def create_question_bank_tables():
    """Create the question bank tables."""
    print("Creating question bank tables...")
    
    try:
        # Create all tables including the new question bank tables
        async with engine.begin() as conn:
            # Drop existing tables if they exist (be careful in production!)
            await conn.run_sync(Base.metadata.drop_all)
            
            # Create all tables
            await conn.run_sync(Base.metadata.create_all)
        
        print("✅ Question bank tables created successfully!")
        
        # Create some sample concept nodes
        await create_sample_concepts()
        
    except Exception as e:
        print(f"❌ Error creating tables: {e}")
        raise


async def create_sample_concepts():
    """Create some sample concept nodes for testing."""
    from app.core.database import get_db
    from app.services.question_bank_service import QuestionBankService
    
    print("Creating sample concept hierarchy...")
    
    try:
        async for db in get_db():
            qb_service = QuestionBankService()
            
            # Create concept hierarchy for Programming
            await qb_service.create_concept_hierarchy(
                db=db,
                topic="Programming",
                subtopics=["Python", "JavaScript", "Java", "C++", "Data Structures", "Algorithms"]
            )
            
            # Create concept hierarchy for Machine Learning
            await qb_service.create_concept_hierarchy(
                db=db,
                topic="Machine Learning",
                subtopics=["Supervised Learning", "Unsupervised Learning", "Deep Learning", "Neural Networks", "Data Preprocessing"]
            )
            
            # Create concept hierarchy for Web Development
            await qb_service.create_concept_hierarchy(
                db=db,
                topic="Web Development",
                subtopics=["Frontend", "Backend", "Full Stack", "React", "Node.js", "Databases"]
            )
            
            print("✅ Sample concept hierarchy created!")
            break
            
    except Exception as e:
        print(f"❌ Error creating sample concepts: {e}")


if __name__ == "__main__":
    asyncio.run(create_question_bank_tables())
