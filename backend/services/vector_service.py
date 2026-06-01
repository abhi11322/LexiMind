import os
import uuid
import time
import logging
from datetime import datetime

from qdrant_client import QdrantClient
from qdrant_client.http.models import Distance, VectorParams, PointStruct, Filter, FieldCondition, MatchValue
from backend.models import db, DocumentChunk, Document
from backend.config import get_config

logger = logging.getLogger(__name__)
config = get_config()

class VectorDBService:
    _client = None
    _client_mode = "remote"  # "remote" or "in-memory"

    @classmethod
    def initialize_client(cls):
        """Initializes the Qdrant Client.
        
        Tries to connect to a configured host/url, falling back to a local in-memory
        Qdrant Client if the server is offline or unavailable.
        """
        if cls._client is not None:
            return cls._client

        qdrant_url = config.QDRANT_URL
        host = config.QDRANT_HOST
        port = config.QDRANT_PORT
        api_key = config.QDRANT_API_KEY

        try:
            if qdrant_url:
                logger.info(f"Attempting to connect to Qdrant server at: {qdrant_url}")
                cls._client = QdrantClient(url=qdrant_url, api_key=api_key, timeout=5.0)
            else:
                logger.info(f"Attempting to connect to Qdrant server at host: {host}, port: {port}")
                cls._client = QdrantClient(host=host, port=port, api_key=api_key, timeout=5.0)
            
            # Ping Qdrant server to verify connection
            cls._client.get_collections()
            cls._client_mode = "remote"
            logger.info("Successfully connected to Qdrant server.")
        except Exception as e:
            logger.warning(
                f"Could not connect to Qdrant server: {str(e)}. "
                "Falling back to local in-memory client (QdrantClient(':memory:'))."
            )
            cls._client = QdrantClient(":memory:")
            cls._client_mode = "in-memory"

        # Initialize the collection structure
        cls.create_collection_if_not_exists()
        return cls._client

    @classmethod
    def create_collection_if_not_exists(cls):
        """Checks if collection exists first. Reuses safely, avoiding blind re-creation."""
        client = cls._client
        collection_name = config.QDRANT_COLLECTION
        try:
            collections_res = client.get_collections()
            exists = any(c.name == collection_name for c in collections_res.collections)
            if not exists:
                logger.info(f"Collection '{collection_name}' does not exist. Initializing...")
                client.create_collection(
                    collection_name=collection_name,
                    vectors_config=VectorParams(size=1024, distance=Distance.COSINE)
                )
                logger.info(f"Collection '{collection_name}' initialized successfully.")
            else:
                logger.info(f"Collection '{collection_name}' exists. Reusing existing vector index.")
        except Exception as e:
            logger.error(f"Error validating Qdrant collection: {str(e)}")

    @classmethod
    def upsert_document_chunks(cls, doc_id: str) -> dict:
        """Generates vectors and performs safe batch upserts for a document's chunks.
        
        Splits upserts into batches of 50 to prevent payload limit bottlenecks.
        """
        doc = db.session.get(Document, doc_id)
        if not doc:
            raise ValueError("Document not found")

        chunks = DocumentChunk.query.filter_by(document_id=doc_id).order_by(DocumentChunk.chunk_index.asc()).all()
        if not chunks:
            raise ValueError("No chunks found for document. Run semantic chunking first.")

        # Ensure embedding vectors are generated (on-the-fly generation if metadata is missing)
        from backend.services.embedding_service import EmbeddingService
        
        texts = [chunk.content for chunk in chunks]
        embeddings = EmbeddingService.generate_embeddings_batch(texts)
        
        client = cls.initialize_client()
        collection_name = config.QDRANT_COLLECTION
        points = []

        from backend.services.embedding_service import EmbeddingService as emb_service
        emb_service.initialize_model()
        model_name = emb_service._model_name if emb_service._model else f"simulated-{emb_service._model_name}"

        # Setup vector points structure
        for i, (chunk, vector) in enumerate(zip(chunks, embeddings)):
            v_id = chunk.vector_id or str(uuid.uuid4())
            
            # Sync back to chunk model
            chunk.vector_id = v_id
            chunk.embedding_model = model_name
            chunk.embedding_dimension = 1024
            chunk.embedding_status = 'COMPLETED'
            chunk.embedding_created_at = datetime.utcnow()

            payload = {
                "document_id": doc_id,
                "chunk_id": chunk.id,
                "section_title": chunk.section_title or "General",
                "page_number": chunk.page_number,
                "chunk_index": chunk.chunk_index,
                "token_count": chunk.token_count or 0,
                "embedding_model": model_name,
                "content": chunk.content
            }
            
            points.append(PointStruct(
                id=v_id,
                vector=vector,
                payload=payload
            ))

        # Safe batch upserting (chunking by 50 points)
        batch_size = 50
        for offset in range(0, len(points), batch_size):
            sub_batch = points[offset:offset + batch_size]
            try:
                client.upsert(
                    collection_name=collection_name,
                    points=sub_batch,
                    wait=True
                )
            except Exception as e:
                logger.error(f"Error during points upsert in Qdrant: {str(e)}")
                raise RuntimeError(f"Qdrant vector upload failed: {str(e)}")

        # Mark document embedding status as COMPLETED
        doc.embedding_status = 'COMPLETED'
        db.session.commit()

        return {
            "status": "COMPLETED",
            "indexed_count": len(points),
            "collection": collection_name,
            "engine": cls._client_mode
        }

    @classmethod
    def delete_document_vectors(cls, doc_id: str) -> dict:
        """Purges all vectors corresponding to the specified document ID."""
        client = cls.initialize_client()
        collection_name = config.QDRANT_COLLECTION

        try:
            client.delete(
                collection_name=collection_name,
                points_selector=Filter(
                    must=[
                        FieldCondition(
                            key="document_id",
                            match=MatchValue(value=doc_id)
                        )
                    ]
                )
            )
            
            # Update database status
            doc = db.session.get(Document, doc_id)
            if doc:
                doc.embedding_status = 'PENDING'
                
            chunks = DocumentChunk.query.filter_by(document_id=doc_id).all()
            for chunk in chunks:
                chunk.embedding_status = 'PENDING'
                chunk.vector_id = None
            db.session.commit()
            
            return {
                "status": "DELETED",
                "document_id": doc_id,
                "collection": collection_name
            }
        except Exception as e:
            logger.error(f"Failed to delete Qdrant vectors for doc {doc_id}: {str(e)}")
            raise RuntimeError(f"Vector deletion failed: {str(e)}")

    @classmethod
    def get_indexing_status(cls, doc_id: str) -> dict:
        """Checks the indexing synchronization ratio between PostgreSQL and Qdrant."""
        client = cls.initialize_client()
        collection_name = config.QDRANT_COLLECTION

        # Fetch local chunk counts
        local_chunks = DocumentChunk.query.filter_by(document_id=doc_id).all()
        total_chunks = len(local_chunks)

        if total_chunks == 0:
            return {
                "document_id": doc_id,
                "status": "NOT_CHUNKED",
                "indexed_vectors": 0,
                "total_chunks": 0,
                "sync_percent": 0
            }

        # Query Qdrant vector counts matching doc_id filter
        indexed_count = 0
        try:
            scroll_res = client.scroll(
                collection_name=collection_name,
                scroll_filter=Filter(
                    must=[
                        FieldCondition(
                            key="document_id",
                            match=MatchValue(value=doc_id)
                        )
                    ]
                ),
                limit=total_chunks + 10, # Retrieve enough to count all
                with_payload=False,
                with_vectors=False
            )
            # scroll_res returns (points, next_page_offset)
            indexed_count = len(scroll_res[0])
        except Exception as e:
            logger.error(f"Error counting vectors in Qdrant: {str(e)}")
            # Fall back to checking DB statuses if connection is disabled
            indexed_count = sum(1 for c in local_chunks if c.embedding_status == 'COMPLETED')

        status = "PENDING"
        if indexed_count == 0:
            status = "NOT_INDEXED"
        elif indexed_count >= total_chunks:
            status = "COMPLETED"
        else:
            status = "PROCESSING"

        return {
            "document_id": doc_id,
            "status": status,
            "indexed_vectors": indexed_count,
            "total_chunks": total_chunks,
            "sync_percent": int((indexed_count / total_chunks) * 100) if total_chunks > 0 else 0,
            "engine": cls._client_mode,
            "collection": collection_name
        }

    @classmethod
    def semantic_search(cls, query: str, document_id: str = None, top_k: int = 4, threshold: float = 0.0) -> dict:
        """Runs a semantic similarity retrieval search across document chunks.
        
        Calculates cosine score normalization and outputs retrieval debugging logs.
        """
        start_time = time.time()
        
        # 1. Generate Query Vector
        from backend.services.embedding_service import EmbeddingService
        query_vector = EmbeddingService.generate_embedding(query)
        
        # Validate query vector norm
        query_norm = sum(x**2 for x in query_vector) ** 0.5

        # 2. Build Filter
        filter_cond = None
        if document_id:
            filter_cond = Filter(
                must=[
                    FieldCondition(
                        key="document_id",
                        match=MatchValue(value=document_id)
                    )
                ]
            )

        client = cls.initialize_client()
        collection_name = config.QDRANT_COLLECTION

        # 3. Query Qdrant index
        hits = client.search(
            collection_name=collection_name,
            query_vector=query_vector,
            query_filter=filter_cond,
            limit=top_k
        )

        latency_ms = (time.time() - start_time) * 1000.0

        results = []
        for hit in hits:
            raw_score = hit.score
            # Score normalization: maps [-1, 1] to [0, 1] range
            normalized_score = max(0.0, min(1.0, (raw_score + 1.0) / 2.0))

            if normalized_score < threshold:
                continue

            results.append({
                "chunk_id": hit.payload.get("chunk_id"),
                "document_id": hit.payload.get("document_id"),
                "content": hit.payload.get("content", ""),
                "score": normalized_score,
                "metadata": {
                    "section_title": hit.payload.get("section_title"),
                    "page_number": hit.payload.get("page_number"),
                    "chunk_index": hit.payload.get("chunk_index"),
                    "token_count": hit.payload.get("token_count"),
                    "embedding_model": hit.payload.get("embedding_model")
                },
                "debugging": {
                    "raw_score": raw_score,
                    "point_id": hit.id
                }
            })

        debugging_metadata = {
            "search_engine": cls._client_mode,
            "collection_name": collection_name,
            "query_vector_norm": query_norm,
            "retrieval_latency_ms": latency_ms,
            "top_k": top_k,
            "threshold": threshold,
            "document_filter": document_id
        }

        return {
            "query": query,
            "results": results,
            "debugging": debugging_metadata
        }
