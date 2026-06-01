import uuid
from datetime import datetime
from backend.models import db

class ChatHistory(db.Model):
    """ChatHistory Model storing user queries, assistant responses, and grounding citations."""
    __tablename__ = 'chat_history'

    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = db.Column(db.String(36), db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    document_id = db.Column(db.String(36), db.ForeignKey('documents.id', ondelete='CASCADE'), nullable=False)
    sender = db.Column(db.String(50), nullable=False)  # 'user' or 'assistant'
    message = db.Column(db.Text, nullable=False)
    citations = db.Column(db.JSON, nullable=True)  # References to document chunks (index, text, page number)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    def to_json(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'document_id': self.document_id,
            'sender': self.sender,
            'message': self.message,
            'citations': self.citations,
            'created_at': self.created_at.isoformat()
        }
