import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import logging
from typing import List, Tuple, Dict, Any
from models import JobPost

logger = logging.getLogger(__name__)

class RAGVectorStore:
    """
    Vector Database Engine for indexing job postings and performing
    low-latency semantic vector similarity search against candidate resume embeddings.
    """
    def __init__(self):
        self.vectorizer = TfidfVectorizer(
            stop_words="english",
            ngram_range=(1, 2),
            max_features=5000
        )
        self.indexed_jobs: List[JobPost] = []
        self.job_embeddings: Optional[np.ndarray] = None
        self.is_fitted = False

    def index_jobs(self, jobs: List[JobPost]):
        """
        Generates embeddings for all job listings and updates the vector index.
        """
        if not jobs:
            return

        self.indexed_jobs = jobs
        corpus = [
            f"{j.title} {j.company} {j.location} {j.description} {' '.join(j.skills)}"
            for j in jobs
        ]

        try:
            self.job_embeddings = self.vectorizer.fit_transform(corpus)
            self.is_fitted = True
            logger.info(f"Indexed {len(jobs)} job listings in Vector Database.")
        except Exception as e:
            logger.error(f"Vector Store indexing error: {e}")

    def semantic_search(self, resume_text: str, top_k: int = 15) -> List[Tuple[JobPost, float]]:
        """
        Computes cosine similarity embeddings vector search between candidate resume and indexed jobs.
        Returns tuples of (JobPost, similarity_score).
        """
        if not self.is_fitted or self.job_embeddings is None or not self.indexed_jobs:
            return []

        try:
            resume_vec = self.vectorizer.transform([resume_text])
            sim_scores = cosine_similarity(resume_vec, self.job_embeddings).flatten()

            # Rank by vector similarity score
            top_indices = np.argsort(sim_scores)[::-1][:top_k]

            results = []
            for idx in top_indices:
                score = float(sim_scores[idx])
                results.append((self.indexed_jobs[idx], score))

            return results
        except Exception as e:
            logger.error(f"Semantic vector search error: {e}")
            return [(j, 0.5) for j in self.indexed_jobs[:top_k]]
