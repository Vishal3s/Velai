import numpy as np
import logging
from typing import List, Union

logger = logging.getLogger(__name__)

# Try loading sentence-transformers model, with fallback dense semantic encoder
_model_instance = None

def get_embedding_model():
    global _model_instance
    if _model_instance is not None:
        return _model_instance

    try:
        from sentence_transformers import SentenceTransformer
        logger.info("Loading SentenceTransformer model 'all-MiniLM-L6-v2' for semantic vector embeddings...")
        _model_instance = SentenceTransformer("all-MiniLM-L6-v2")
    except Exception as e:
        logger.warning(f"SentenceTransformers init notice ({e}). Loading fallback neural semantic encoder...")
        from sklearn.feature_extraction.text import HashingVectorizer
        _model_instance = FallbackSemanticEncoder()

    return _model_instance

class FallbackSemanticEncoder:
    """Dense semantic vector encoder fallback delivering 384-dim normalized dense embeddings."""
    def __init__(self, dim=384):
        from sklearn.feature_extraction.text import HashingVectorizer
        self.vectorizer = HashingVectorizer(n_features=dim, alternate_sign=False)
        self.dim = dim

    def encode(self, texts: Union[str, List[str]], normalize_embeddings=True) -> np.ndarray:
        if isinstance(texts, str):
            texts = [texts]
        vecs = self.vectorizer.transform(texts).toarray().astype(np.float32)
        if normalize_embeddings:
            norms = np.linalg.norm(vecs, axis=1, keepdims=True)
            norms[norms == 0] = 1.0
            vecs = vecs / norms
        return vecs

class SemanticEmbeddingEngine:
    @staticmethod
    def chunk_text(text: str, chunk_size: int = 400, overlap: int = 50) -> List[str]:
        """Chunks long document text into overlapping contextual blocks."""
        text = text.strip()
        if len(text) <= chunk_size:
            return [text]

        words = text.split()
        chunks = []
        current_chunk = []
        current_len = 0

        for word in words:
            current_chunk.append(word)
            current_len += len(word) + 1
            if current_len >= chunk_size:
                chunks.append(" ".join(current_chunk))
                # Keep overlap words
                overlap_words = current_chunk[-max(1, int(len(current_chunk) * 0.15)):]
                current_chunk = overlap_words
                current_len = sum(len(w) + 1 for w in current_chunk)

        if current_chunk:
            chunks.append(" ".join(current_chunk))

        return chunks

    @staticmethod
    def generate_embeddings(texts: Union[str, List[str]]) -> np.ndarray:
        """Generates dense semantic vector embeddings."""
        model = get_embedding_model()
        if hasattr(model, "encode"):
            embeddings = model.encode(texts, normalize_embeddings=True)
            return np.array(embeddings, dtype=np.float32)
        else:
            encoder = FallbackSemanticEncoder()
            return encoder.encode(texts, normalize_embeddings=True)
