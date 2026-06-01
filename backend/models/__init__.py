from flask_sqlalchemy import SQLAlchemy

# Initialize SQLAlchemy
db = SQLAlchemy()

# Import models to make them available under the models package
from backend.models.user import User
from backend.models.document import Document, DocumentChunk, Clause, Obligation
from backend.models.analysis import RiskReport, Comparison
from backend.models.chat import ChatHistory

__all__ = [
    'db',
    'User',
    'Document',
    'DocumentChunk',
    'Clause',
    'Obligation',
    'RiskReport',
    'Comparison',
    'ChatHistory'
]
