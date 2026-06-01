import uuid
from datetime import datetime
from backend.models import db

class Document(db.Model):
    """Document Model containing metadata and analytical summaries of uploaded contracts."""
    __tablename__ = 'documents'

    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = db.Column(db.String(36), db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    name = db.Column(db.String(255), nullable=False)
    file_path = db.Column(db.String(512), nullable=False)
    file_type = db.Column(db.String(50), nullable=False)
    size_bytes = db.Column(db.Integer, nullable=False)
    ocr_status = db.Column(db.String(50), default='PENDING', nullable=False)  # PENDING, PROCESSING, COMPLETED, FAILED
    chunking_status = db.Column(db.String(50), default='PENDING', nullable=False)  # PENDING, PROCESSING, COMPLETED, FAILED
    embedding_status = db.Column(db.String(50), default='PENDING', nullable=False)  # PENDING, PROCESSING, COMPLETED, FAILED
    extracted_text = db.Column(db.Text, nullable=True)
    extraction_timestamp = db.Column(db.DateTime, nullable=True)
    extraction_error = db.Column(db.Text, nullable=True)
    summary = db.Column(db.Text, nullable=True)
    risk_score = db.Column(db.Float, default=0.0, nullable=False)
    metadata_json = db.Column(db.JSON, nullable=True)  # Key metadata like parties, execution date, etc.
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    chunks = db.relationship('DocumentChunk', backref='document', lazy=True, cascade="all, delete-orphan")
    clauses = db.relationship('Clause', backref='document', lazy=True, cascade="all, delete-orphan")
    obligations = db.relationship('Obligation', backref='document', lazy=True, cascade="all, delete-orphan")
    risk_reports = db.relationship('RiskReport', backref='document', lazy=True, cascade="all, delete-orphan")

    def to_json(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'name': self.name,
            'file_type': self.file_type,
            'size_bytes': self.size_bytes,
            'ocr_status': self.ocr_status,
            'chunking_status': self.chunking_status,
            'embedding_status': self.embedding_status,
            'extraction_timestamp': self.extraction_timestamp.isoformat() if self.extraction_timestamp else None,
            'extraction_error': self.extraction_error,
            'summary': self.summary,
            'risk_score': self.risk_score,
            'metadata': self.metadata_json,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }


class DocumentChunk(db.Model):
    """DocumentChunk Model containing split sections of a contract for embeddings & retrieval."""
    __tablename__ = 'document_chunks'

    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    document_id = db.Column(db.String(36), db.ForeignKey('documents.id', ondelete='CASCADE'), nullable=False)
    chunk_index = db.Column(db.Integer, nullable=False)
    page_number = db.Column(db.Integer, nullable=False)
    section_title = db.Column(db.String(255), nullable=True)
    token_count = db.Column(db.Integer, nullable=True)
    content = db.Column(db.Text, nullable=False)
    vector_id = db.Column(db.String(36), nullable=True)  # Key reference to vector database entry
    embedding_model = db.Column(db.String(255), nullable=True)
    embedding_dimension = db.Column(db.Integer, nullable=True)
    embedding_status = db.Column(db.String(50), default='PENDING', nullable=False)  # PENDING, PROCESSING, COMPLETED, FAILED
    embedding_created_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    def to_json(self):
        return {
            'id': self.id,
            'document_id': self.document_id,
            'chunk_index': self.chunk_index,
            'page_number': self.page_number,
            'section_title': self.section_title,
            'token_count': self.token_count,
            'content': self.content,
            'vector_id': self.vector_id,
            'embedding_model': self.embedding_model,
            'embedding_dimension': self.embedding_dimension,
            'embedding_status': self.embedding_status,
            'embedding_created_at': self.embedding_created_at.isoformat() if self.embedding_created_at else None,
            'embedding_timestamp': self.embedding_created_at.isoformat() if self.embedding_created_at else None,
            'created_at': self.created_at.isoformat()
        }


class Clause(db.Model):
    """Clause Model storing specific extracted sections from the contract (e.g. Termination, Liability)."""
    __tablename__ = 'clauses'

    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    document_id = db.Column(db.String(36), db.ForeignKey('documents.id', ondelete='CASCADE'), nullable=False)
    clause_type = db.Column(db.String(100), nullable=False)  # e.g., termination, liability, ip
    clause_text = db.Column(db.Text, nullable=False)
    start_char = db.Column(db.Integer, nullable=True)
    end_char = db.Column(db.Integer, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    def to_json(self):
        return {
            'id': self.id,
            'document_id': self.document_id,
            'clause_type': self.clause_type,
            'clause_text': self.clause_text,
            'start_char': self.start_char,
            'end_char': self.end_char,
            'created_at': self.created_at.isoformat()
        }


class Obligation(db.Model):
    """Obligation Model storing active actionable responsibilities and deadlines."""
    __tablename__ = 'obligations'

    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    document_id = db.Column(db.String(36), db.ForeignKey('documents.id', ondelete='CASCADE'), nullable=False)
    party = db.Column(db.String(255), nullable=False)  # e.g., "Employer", "Contractor", "Both"
    obligation_text = db.Column(db.Text, nullable=False)
    deadline = db.Column(db.String(255), nullable=True)  # e.g., "Monthly on 1st", "14 days from termination"
    severity_level = db.Column(db.String(50), default='MEDIUM', nullable=False)  # LOW, MEDIUM, HIGH
    status = db.Column(db.String(50), default='PENDING', nullable=False)  # PENDING, COMPLETED, BREACHED
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    def to_json(self):
        return {
            'id': self.id,
            'document_id': self.document_id,
            'party': self.party,
            'obligation_text': self.obligation_text,
            'deadline': self.deadline,
            'severity_level': self.severity_level,
            'status': self.status,
            'created_at': self.created_at.isoformat()
        }
