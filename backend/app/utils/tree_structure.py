from typing import List, Optional, Dict, Any
from dataclasses import dataclass
from uuid import UUID


@dataclass
class ConceptNode:
    """Represents a concept node in the hierarchical tree structure."""
    id: UUID
    topic: str
    difficulty_level: int
    parent_id: Optional[UUID] = None
    description: Optional[str] = None
    children: List['ConceptNode'] = None
    questions: List[Dict[str, Any]] = None
    
    def __post_init__(self):
        if self.children is None:
            self.children = []
        if self.questions is None:
            self.questions = []


class ConceptTree:
    """Manages the hierarchical concept tree for organizing questions."""
    
    def __init__(self):
        self.nodes: Dict[UUID, ConceptNode] = {}
        self.root_nodes: List[ConceptNode] = []
    
    def add_node(self, node: ConceptNode) -> None:
        """Add a concept node to the tree."""
        self.nodes[node.id] = node
        
        if node.parent_id is None:
            self.root_nodes.append(node)
        else:
            parent = self.nodes.get(node.parent_id)
            if parent:
                parent.children.append(node)
    
    def get_node(self, node_id: UUID) -> Optional[ConceptNode]:
        """Get a concept node by ID."""
        return self.nodes.get(node_id)
    
    def get_children(self, node_id: UUID) -> List[ConceptNode]:
        """Get all children of a concept node."""
        node = self.get_node(node_id)
        return node.children if node else []
    
    def get_ancestors(self, node_id: UUID) -> List[ConceptNode]:
        """Get all ancestors of a concept node."""
        ancestors = []
        node = self.get_node(node_id)
        
        while node and node.parent_id:
            parent = self.get_node(node.parent_id)
            if parent:
                ancestors.append(parent)
                node = parent
            else:
                break
        
        return ancestors
    
    def get_descendants(self, node_id: UUID) -> List[ConceptNode]:
        """Get all descendants of a concept node."""
        descendants = []
        node = self.get_node(node_id)
        
        if node:
            self._collect_descendants(node, descendants)
        
        return descendants
    
    def _collect_descendants(self, node: ConceptNode, descendants: List[ConceptNode]) -> None:
        """Recursively collect all descendants."""
        for child in node.children:
            descendants.append(child)
            self._collect_descendants(child, descendants)
    
    def find_nodes_by_topic(self, topic: str) -> List[ConceptNode]:
        """Find all nodes with a specific topic."""
        return [node for node in self.nodes.values() if topic.lower() in node.topic.lower()]
    
    def get_questions_for_concept(self, node_id: UUID, difficulty_range: tuple = (1, 5)) -> List[Dict[str, Any]]:
        """Get questions for a specific concept within difficulty range."""
        node = self.get_node(node_id)
        if not node:
            return []
        
        min_difficulty, max_difficulty = difficulty_range
        return [
            q for q in node.questions 
            if min_difficulty <= q.get('difficulty_level', 1) <= max_difficulty
        ]
    
    def get_related_concepts(self, node_id: UUID, max_depth: int = 2) -> List[ConceptNode]:
        """Get related concepts within a certain depth."""
        related = []
        node = self.get_node(node_id)
        
        if node:
            # Add siblings
            if node.parent_id:
                parent = self.get_node(node.parent_id)
                if parent:
                    related.extend([child for child in parent.children if child.id != node_id])
            
            # Add children up to max_depth
            if max_depth > 0:
                for child in node.children:
                    related.append(child)
                    related.extend(self.get_related_concepts(child.id, max_depth - 1))
        
        return related
    
    def build_from_database(self, db_nodes: List[Dict[str, Any]]) -> None:
        """Build the tree from database records."""
        # First pass: create all nodes
        for db_node in db_nodes:
            node = ConceptNode(
                id=db_node['id'],
                topic=db_node['topic'],
                difficulty_level=db_node['difficulty_level'],
                parent_id=db_node.get('parent_id'),
                description=db_node.get('description')
            )
            self.add_node(node)
        
        # Second pass: organize parent-child relationships
        for node in self.nodes.values():
            if node.parent_id:
                parent = self.nodes.get(node.parent_id)
                if parent and node not in parent.children:
                    parent.children.append(node)
                    if node in self.root_nodes:
                        self.root_nodes.remove(node)
