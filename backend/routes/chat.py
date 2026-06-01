from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from backend.models import db, Document, ChatHistory
from backend.services.rag_service import RAGService

chat_bp = Blueprint('chat', __name__)

@chat_bp.route('/query', methods=['POST'])
@jwt_required()
def query_document():
    """
    RAG Query Endpoint.
    Payload: { "query": "...", "document_id": "...", "top_k": 4 }
    """
    user_id = get_jwt_identity()
    data = request.get_json() or {}
    
    query_text = data.get('query')
    doc_id = data.get('document_id')
    top_k = data.get('top_k', 4)

    if not query_text or not doc_id:
        return jsonify({'error': 'Both query and document_id are required'}), 400

    try:
        # Check if top_k is an integer
        top_k = int(top_k)
    except ValueError:
        return jsonify({'error': 'top_k must be an integer'}), 400

    try:
        response_data = RAGService.orchestrate_query(
            query=query_text,
            doc_id=doc_id,
            user_id=user_id,
            top_k=top_k
        )
        return jsonify(response_data), 200
    except ValueError as ve:
        return jsonify({'error': str(ve)}), 404
    except Exception as e:
        return jsonify({'error': f'RAG processing failed: {str(e)}'}), 500


@chat_bp.route('/followup', methods=['POST'])
@jwt_required()
def followup_query():
    """
    RAG Follow-up Endpoint.
    Payload: { "query": "...", "document_id": "...", "top_k": 4 }
    """
    # Follow-up behaves identically to query since history is automatically included in RAGService
    return query_document()


@chat_bp.route('/history/<document_id>', methods=['GET'])
@jwt_required()
def get_document_chat_history(document_id):
    """
    Retrieve conversational history for a specific document and authenticated user.
    """
    user_id = get_jwt_identity()
    
    # Check document existence & auth
    doc = Document.query.filter_by(id=document_id, user_id=user_id).first()
    if not doc:
        return jsonify({'error': 'Document not found or unauthorized access'}), 404

    try:
        chats = ChatHistory.query.filter_by(
            user_id=user_id, 
            document_id=document_id
        ).order_by(ChatHistory.created_at.asc()).all()
        
        return jsonify([c.to_json() for c in chats]), 200
    except Exception as e:
        return jsonify({'error': f'Failed to retrieve history: {str(e)}'}), 500
