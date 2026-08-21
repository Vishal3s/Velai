import numpy as np
import logging
from typing import List, Dict, Any, Tuple
from models import JobPost
from services.semantic_embeddings import SemanticEmbeddingEngine

logger = logging.getLogger(__name__)

# Check FAISS availability
try:
    import faiss
    FAISS_AVAILABLE = True
except ImportError:
    FAISS_AVAILABLE = False
    logger.warning("FAISS module not found. Using high-performance NumPy Vector Index fallback.")

class VectorDatabase:
    """
    Production-Grade FAISS Vector Database for Job Embedding Storage & Semantic Search.
    Indexes chunked job descriptions with rich metadata (skills, experience, role, location, seniority).
    """
    def __init__(self, embedding_dim: int = 384):
        self.embedding_dim = embedding_dim
        self.faiss_index = None
        self.metadata_store: List[Dict[str, Any]] = []
        self.raw_vectors: List[np.ndarray] = []
        self._init_index()

    def _init_index(self):
        if FAISS_AVAILABLE:
            # Inner Product Index for Normalized Cosine Similarity Search
            self.faiss_index = faiss.IndexFlatIP(self.embedding_dim)
        else:
            self.faiss_index = None

    def index_jobs(self, jobs: List[JobPost]):
        """
        Parses, chunks, embeds, and stores job listings with metadata incrementally in the Vector Database.
        Skips jobs that are already indexed and only generates embeddings for newly listed jobs.
        """
        if not jobs:
            return

        # Track existing indexed job IDs to avoid duplicate chunking & embedding
        existing_job_ids = set(meta["job_id"] for meta in self.metadata_store)
        new_jobs = [j for j in jobs if j.id not in existing_job_ids]

        if not new_jobs:
            logger.info("All jobs are already indexed in FAISS vector DB. Skipping re-embedding.")
            return

        logger.info(f"Incremental Indexing: {len(new_jobs)} new job offers detected for vector embedding...")

        all_chunks = []
        chunk_metadata = []

        for job in new_jobs:
            # 1. Enrich Metadata
            j_title = job.title or "Untitled Role"
            j_company = job.company or "Unknown Company"
            j_location = job.location or "Remote"
            j_exp = job.experience_required or "Not Specified"
            j_salary = job.salary or "Not Disclosed"
            j_skills = ", ".join(job.skills) if job.skills else "General"
            j_desc = job.description or ""

            title_lower = j_title.lower()
            seniority = "Senior" if any(k in title_lower for k in ["senior", "lead", "principal", "head", "architect"]) else "Mid-Level" if "mid" in title_lower or "3" in j_exp else "Junior / Entry"
            
            # Combine full contextual document representation
            doc_text = f"Role: {j_title}. Company: {j_company}. Location: {j_location}. Seniority: {seniority}. Required Experience: {j_exp}. Salary: {j_salary}. Required Skills: {j_skills}. Description: {j_desc}"

            # 2. Chunking Phase
            chunks = SemanticEmbeddingEngine.chunk_text(doc_text, chunk_size=400, overlap=50)

            for chunk in chunks:
                all_chunks.append(chunk)
                chunk_metadata.append({
                    "job": job,
                    "job_id": job.id,
                    "title": job.title,
                    "company": job.company,
                    "location": job.location,
                    "seniority": seniority,
                    "experience_required": job.experience_required,
                    "skills": job.skills,
                    "chunk_text": chunk
                })

        if not all_chunks:
            return

        # 3. Embedding Generation Phase for NEW chunks only
        logger.info(f"Generating dense semantic vector embeddings for {len(all_chunks)} NEW job chunks...")
        vectors = SemanticEmbeddingEngine.generate_embeddings(all_chunks)

        # 4. Incremental Vector Storage Phase
        if FAISS_AVAILABLE and self.faiss_index is not None:
            self.faiss_index.add(vectors)
        
        self.raw_vectors.extend(list(vectors))
        self.metadata_store.extend(chunk_metadata)
        logger.info(f"Successfully added {len(all_chunks)} new vector embeddings into FAISS Database. Total indexed chunks: {len(self.metadata_store)}.")

    def search(self, query_text: str, top_k: int = 15) -> List[Tuple[JobPost, float, Dict[str, Any]]]:
        """
        Generates semantic embedding for query/resume and performs dense vector search.
        Returns tuples of (JobPost, cosine_similarity_score, metadata).
        """
        if not self.metadata_store:
            return []

        # Generate query vector embedding
        query_vector = SemanticEmbeddingEngine.generate_embeddings([query_text])

        scored_results: List[Tuple[JobPost, float, Dict[str, Any]]] = []
        seen_job_ids = set()

        if FAISS_AVAILABLE and self.faiss_index is not None and self.faiss_index.ntotal > 0:
            k_search = min(top_k * 3, self.faiss_index.ntotal)
            distances, indices = self.faiss_index.search(query_vector, k_search)
            
            for idx, score in zip(indices[0], distances[0]):
                if idx < 0 or idx >= len(self.metadata_store):
                    continue
                meta = self.metadata_store[idx]
                job = meta["job"]
                if job.id not in seen_job_ids:
                    seen_job_ids.add(job.id)
                    scored_results.append((job, float(score), meta))
        else:
            # NumPy Cosine Vector Search Fallback
            matrix = np.array(self.raw_vectors)
            sims = np.dot(matrix, query_vector[0]).flatten()
            top_indices = np.argsort(sims)[::-1][:top_k * 3]

            for idx in top_indices:
                meta = self.metadata_store[idx]
                job = meta["job"]
                if job.id not in seen_job_ids:
                    seen_job_ids.add(job.id)
                    scored_results.append((job, float(sims[idx]), meta))

        return scored_results[:top_k]
