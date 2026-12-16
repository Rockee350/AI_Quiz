#!/usr/bin/env python3
"""
Script to create database tables using SQLAlchemy models.
Run this script to set up the database schema.
"""

import asyncio
from app.core.database import engine, Base
from app.models import User, RefreshToken, Quiz, Question, UserAnswer, TopicMastery, Badge, LeaderboardCache, ConceptNode


async def create_tables():
    """Create all database tables."""
    print("Creating database tables...")
    
    async with engine.begin() as conn:
        # Drop all tables first (be careful in production!)
        await conn.run_sync(Base.metadata.drop_all)
        print("Dropped existing tables")
        
        # Create all tables
        await conn.run_sync(Base.metadata.create_all)
        print("Created all tables successfully!")
    
    print("Database setup complete!")


if __name__ == "__main__":
    asyncio.run(create_tables())
