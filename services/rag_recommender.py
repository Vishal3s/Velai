import logging
from typing import List, Dict, Any
from models import JobPost
from services.vector_database import VectorDatabase
from services.llm_reasoner import LLMContextualReasoner

logger = logging.getLogger(__name__)

class RAGRecommender:
    """
    Production-Grade Semantic RAG Pipeline:
    Ingestion -> Parsing -> Chunking -> Embedding -> FAISS Vector DB -> Vector Retrieval -> LLM Reasoning -> Match Score & Fit Explanation
    """
    def __init__(self, vector_db: VectorDatabase):
        self.vector_db = vector_db

    def recommend_jobs_for_resume(self, candidate_profile: Dict[str, Any], top_k: int = 10) -> List[Dict[str, Any]]:
        raw_text = candidate_profile.get("raw_text", "")
        
        # 1. Dense Semantic Vector Search in FAISS Vector DB
        retrieved_vector_matches = self.vector_db.search(raw_text, top_k=20)

        # 2. LLM Contextual Reasoning & Role Compatibility Evaluation
        recommendations = LLMContextualReasoner.evaluate_candidate_fit(
            candidate_profile=candidate_profile,
            retrieved_jobs=retrieved_vector_matches,
            top_k=top_k
        )

        return recommendations
