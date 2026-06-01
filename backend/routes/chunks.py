from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from backend.models import db, DocumentChunk, Document

chunks_bp = Blueprint('chunks', __name__)

@chunks_bp.route('/<chunk_id>', methods=['GET'])
@jwt_required()
def get_chunk_details(chunk_id):
    """Retrieve details for a specific semantic chunk.
    
    Verifies that the document owner matches the current user.
    """
    user_id = get_jwt_identity()
    
    # Query database for the chunk and document context in a single query
    chunk = db.session.get(DocumentChunk, chunk_id)
    if not chunk:
        return jsonify({'error': 'Chunk not found'}), 404
        
    doc = db.session.get(Document, chunk.document_id)
    if not doc or doc.user_id != user_id:
        return jsonify({'error': 'Access denied to document chunk'}), 403
        
    return jsonify(chunk.to_json()), 200


@chunks_bp.route('/<chunk_id>/embedding', methods=['GET'])
@jwt_required()
def get_chunk_embedding(chunk_id):
    """Retrieve embedding metadata for a specific semantic chunk.
    
    Verifies that the document owner matches the current user.
    """
    user_id = get_jwt_identity()
    
    chunk = db.session.get(DocumentChunk, chunk_id)
    if not chunk:
        return jsonify({'error': 'Chunk not found'}), 404
        
    doc = db.session.get(Document, chunk.document_id)
    if not doc or doc.user_id != user_id:
        return jsonify({'error': 'Access denied to document chunk'}), 403
        
    return jsonify({
        'chunk_id': chunk.id,
        'vector_id': chunk.vector_id,
        'embedding_model': chunk.embedding_model,
        'embedding_dimension': chunk.embedding_dimension,
        'embedding_status': chunk.embedding_status,
        'embedding_created_at': chunk.embedding_created_at.isoformat() if chunk.embedding_created_at else None,
        'embedding_timestamp': chunk.embedding_created_at.isoformat() if chunk.embedding_created_at else None
    }), 200

