from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

from backend.services.vector_service import VectorDBService

search_bp = Blueprint('search', __name__)

@search_bp.route('/semantic', methods=['POST'])
@jwt_required()
def semantic_search():
    """Executes a semantic similarity search across chunk vectors.
    
    Request payload options:
    - query (str, required): the query string
    - document_id (str, optional): filter search to a specific document
    - top_k (int, optional, default: 4): maximum hits to return
    - threshold (float, optional, default: 0.0): minimum similarity threshold in [0, 1]
    """
    user_id = get_jwt_identity()
    data = request.get_json() or {}

    query = data.get('query')
    if not query or not isinstance(query, str) or not query.strip():
        return jsonify({'error': 'Parameter "query" is required and must be a non-empty string'}), 400

    document_id = data.get('document_id')
    if document_id and not isinstance(document_id, str):
        return jsonify({'error': 'Parameter "document_id" must be a string UUID'}), 400

    top_k = data.get('top_k', 4)
    if not isinstance(top_k, int) or top_k < 1:
        return jsonify({'error': 'Parameter "top_k" must be a positive integer'}), 400

    threshold = data.get('threshold', 0.0)
    try:
        threshold = float(threshold)
        if not (0.0 <= threshold <= 1.0):
            raise ValueError()
    except (TypeError, ValueError):
        return jsonify({'error': 'Parameter "threshold" must be a float between 0.0 and 1.0'}), 400

    # Ensure document_id ownership check (if filtering by a specific document)
    if document_id:
        from backend.models import db, Document
        doc = db.session.get(Document, document_id)
        if not doc or doc.user_id != user_id:
            return jsonify({'error': 'Document not found or access denied'}), 403

    try:
        # Run search query
        results_data = VectorDBService.semantic_search(
            query=query.strip(),
            document_id=document_id,
            top_k=top_k,
            threshold=threshold
        )
        return jsonify(results_data), 200
    except Exception as e:
        return jsonify({'error': f'Semantic search failed: {str(e)}'}), 500
