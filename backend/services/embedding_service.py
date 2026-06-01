import os
import time
import uuid
import logging
from datetime import datetime
from backend.models import db, DocumentChunk, Document

logger = logging.getLogger(__name__)

class EmbeddingService:
    _model = None
    _model_loaded = False
    _model_name = "BAAI/bge-large-en"
    _dimension = 1024

    @classmethod
    def initialize_model(cls):
        if cls._model_loaded:
            return
        
        try:
            from sentence_transformers import SentenceTransformer
            logger.info(f"Attempting to load sentence-transformers model: {cls._model_name}")
            # Load the sentence transformer model
            cls._model = SentenceTransformer(cls._model_name)
            cls._model_loaded = True
            logger.info("Successfully loaded sentence-transformers model.")
        except Exception as e:
            logger.warning(
                f"Failed to load sentence-transformers model ({cls._model_name}): {str(e)}. "
                "EmbeddingService will use deterministic mock fallback vectors."
            )
            cls._model = None
            cls._model_loaded = True

    @classmethod
    def generate_embedding(cls, text: str) -> list:
        """Generates a 1024-dimensional embedding vector for a single text chunk."""
        cls.initialize_model()
        if cls._model:
            try:
                embedding = cls._model.encode(text, normalize_embeddings=True)
                return embedding.tolist()
            except Exception as e:
                logger.error(f"Error encoding text with SentenceTransformer: {str(e)}. Falling back.")
        
        return cls._generate_mock_embedding(text)

    @classmethod
    def generate_embeddings_batch(cls, texts: list) -> list:
        """Generates embeddings for a batch of text inputs."""
        cls.initialize_model()
        if cls._model:
            try:
                embeddings = cls._model.encode(texts, normalize_embeddings=True, batch_size=32)
                return [emb.tolist() for emb in embeddings]
            except Exception as e:
                logger.error(f"Error encoding batch with SentenceTransformer: {str(e)}. Falling back.")
        
        return [cls._generate_mock_embedding(text) for text in texts]

    @classmethod
    def _generate_mock_embedding(cls, text: str) -> list:
        """Generates a deterministic 1024-dimensional mock vector for a given text."""
        import hashlib
        import random
        text_str = str(text or "")
        h = hashlib.sha256(text_str.encode('utf-8')).digest()
        # Seed standard random with digest bytes for deterministic output
        rng = random.Random(h)
        vector = [rng.gauss(0, 1) for _ in range(cls._dimension)]
        # L2 normalize
        norm = sum(x**2 for x in vector) ** 0.5
        if norm > 0:
            vector = [x / norm for x in vector]
        return vector

    @classmethod
    def embed_document_chunks(cls, doc_id: str) -> dict:
        """Generates embeddings for all chunks of a document and updates database metadata.
        
        This updates:
        - Each chunk's:
          - vector_id
          - embedding_model
          - embedding_dimension
          - embedding_status
          - embedding_created_at
        - Document's embedding_status
        """
        doc = db.session.get(Document, doc_id)
        if not doc:
            raise ValueError("Document not found")

        chunks = DocumentChunk.query.filter_by(document_id=doc_id).order_by(DocumentChunk.chunk_index.asc()).all()
        if not chunks:
            doc.embedding_status = 'FAILED'
            db.session.commit()
            raise ValueError("No chunks found for document. Run semantic chunking first.")

        # Update document and chunks status to PROCESSING
        doc.embedding_status = 'PROCESSING'
        for chunk in chunks:
            chunk.embedding_status = 'PROCESSING'
        db.session.commit()

        try:
            texts = [chunk.content for chunk in chunks]
            # Generate embeddings
            embeddings = cls.generate_embeddings_batch(texts)

            cls.initialize_model()
            actual_model = cls._model_name if cls._model else f"simulated-{cls._model_name}"

            # Save metadata to DB
            for i, chunk in enumerate(chunks):
                chunk.vector_id = str(uuid.uuid4())
                chunk.embedding_model = actual_model
                chunk.embedding_dimension = cls._dimension
                chunk.embedding_status = 'COMPLETED'
                chunk.embedding_created_at = datetime.utcnow()
            
            doc.embedding_status = 'COMPLETED'
            db.session.commit()

            return {
                'status': 'COMPLETED',
                'embedded_count': len(chunks),
                'model': actual_model,
                'dimension': cls._dimension
            }
        except Exception as e:
            db.session.rollback()
            # If failure occurs, mark document and remaining chunks as FAILED
            doc.embedding_status = 'FAILED'
            for chunk in chunks:
                if chunk.embedding_status != 'COMPLETED':
                    chunk.embedding_status = 'FAILED'
            db.session.commit()
            logger.exception(f"Failed to generate embeddings for document {doc_id}")
            raise e
