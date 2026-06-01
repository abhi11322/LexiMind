from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from backend.models import db, Document, Comparison

comparisons_bp = Blueprint('comparisons', __name__)

@comparisons_bp.route('', methods=['GET'])
@jwt_required()
def list_comparisons():
    """List all comparisons made by the user."""
    user_id = get_jwt_identity()
    comps = Comparison.query.filter_by(user_id=user_id).order_by(Comparison.created_at.desc()).all()
    return jsonify([c.to_json() for c in comps]), 200


@comparisons_bp.route('/<comp_id>', methods=['GET'])
@jwt_required()
def get_comparison(comp_id):
    """Retrieve details of a specific comparison."""
    user_id = get_jwt_identity()
    comp = Comparison.query.filter_by(id=comp_id, user_id=user_id).first()
    if not comp:
        return jsonify({'error': 'Comparison not found'}), 404
    return jsonify(comp.to_json()), 200


@comparisons_bp.route('/compare', methods=['POST'])
@jwt_required()
def compare_documents():
    """Compare two documents (Placeholder for future comparison engine)."""
    user_id = get_jwt_identity()
    data = request.get_json() or {}
    doc_a_id = data.get('doc_a_id')
    doc_b_id = data.get('doc_b_id')

    if not doc_a_id or not doc_b_id:
        return jsonify({'error': 'Both doc_a_id and doc_b_id are required'}), 400

    doc_a = Document.query.filter_by(id=doc_a_id, user_id=user_id).first()
    doc_b = Document.query.filter_by(id=doc_b_id, user_id=user_id).first()

    if not doc_a or not doc_b:
        return jsonify({'error': 'One or both documents not found'}), 404

    try:
        # Mock Comparison Results
        mock_comparison = {
            "summary": f"Comparison between {doc_a.name} and {doc_b.name}.",
            "discrepancies": [
                {
                    "topic": "Governing Law",
                    "doc_a_value": "State of New York",
                    "doc_b_value": "State of California",
                    "difference_level": "MEDIUM",
                    "notes": "Different jurisdictions will apply different contract interpretations."
                },
                {
                    "topic": "Payment Cycle",
                    "doc_a_value": "Net 15 days",
                    "doc_b_value": "Net 45 days",
                    "difference_level": "HIGH",
                    "notes": "Document B extends the payment timeline significantly."
                }
            ]
        }

        new_comp = Comparison(
            user_id=user_id,
            doc_a_id=doc_a_id,
            doc_b_id=doc_b_id,
            comparison_results=mock_comparison
        )

        db.session.add(new_comp)
        db.session.commit()

        return jsonify({
            'message': 'Comparison completed (Mock Data initialized)',
            'comparison': new_comp.to_json()
        }), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'Comparison failed: {str(e)}'}), 500
