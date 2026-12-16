from sqlalchemy import Column, String, DateTime, Integer, ForeignKey, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import uuid
from ..core.database import Base


class ConceptNode(Base):
    __tablename__ = "concept_nodes"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    topic = Column(String(255), nullable=False, index=True)
    parent_id = Column(UUID(as_uuid=True), ForeignKey("concept_nodes.id"), nullable=True)
    difficulty_level = Column(Integer, default=1)
    description = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    parent = relationship("ConceptNode", remote_side=[id], back_populates="children")
    children = relationship("ConceptNode", back_populates="parent")
    questions = relationship("Question", back_populates="concept_node")
