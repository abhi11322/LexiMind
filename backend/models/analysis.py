import uuid
from datetime import datetime
from backend.models import db

class RiskReport(db.Model):
    """RiskReport Model containing detailed risk scoring and severity levels for a document."""
    __tablename__ = 'risk_reports'

    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    document_id = db.Column(db.String(36), db.ForeignKey('documents.id', ondelete='CASCADE'), nullable=False)
    risk_score = db.Column(db.Float, default=0.0, nullable=False)
    severity_level = db.Column(db.String(50), default='LOW', nullable=False)  # LOW, MEDIUM, HIGH, CRITICAL
    risk_details = db.Column(db.JSON, nullable=True)  # List of identified risk items with clauses, explanations
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    def to_json(self):
        return {
            'id': self.id,
            'document_id': self.document_id,
            'risk_score': self.risk_score,
            'severity_level': self.severity_level,
            'risk_details': self.risk_details,
            'created_at': self.created_at.isoformat()
        }


class Comparison(db.Model):
    """Comparison Model for comparing clauses and terms between two legal contracts."""
    __tablename__ = 'comparisons'

    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = db.Column(db.String(36), db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    doc_a_id = db.Column(db.String(36), db.ForeignKey('documents.id', ondelete='CASCADE'), nullable=False)
    doc_b_id = db.Column(db.String(36), db.ForeignKey('documents.id', ondelete='CASCADE'), nullable=False)
    comparison_results = db.Column(db.JSON, nullable=True)  # Structured analysis of similarities & discrepancies
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    # Explicit relationships to get document details easily
    doc_a = db.relationship('Document', foreign_keys=[doc_a_id], lazy=True)
    doc_b = db.relationship('Document', foreign_keys=[doc_b_id], lazy=True)

    def to_json(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'doc_a_id': self.doc_a_id,
            'doc_b_id': self.doc_b_id,
            'doc_a_name': self.doc_a.name if self.doc_a else 'Unknown',
            'doc_b_name': self.doc_b.name if self.doc_b else 'Unknown',
            'comparison_results': self.comparison_results,
            'created_at': self.created_at.isoformat()
        }
