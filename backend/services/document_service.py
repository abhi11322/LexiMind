import os
import uuid
from werkzeug.utils import secure_filename
from backend.models import db, Document

class DocumentService:
    """Service class for managing document lifecycle: validation, storage, and persistence."""

    ALLOWED_EXTENSIONS = {'pdf', 'docx', 'txt', 'png', 'jpg', 'jpeg'}
    MAX_FILE_SIZE = 16 * 1024 * 1024  # 16 MB

    @classmethod
    def allowed_file(cls, filename):
        """Checks if a file extension is in the whitelisted set."""
        return '.' in filename and filename.rsplit('.', 1)[1].lower() in cls.ALLOWED_EXTENSIONS

    @classmethod
    def validate_file(cls, file):
        """Validates file properties (existence, size, extension).
        
        Raises:
            ValueError: If file fails validation criteria.
        """
        if not file or file.filename == '':
            raise ValueError('No file selected for uploading')

        if not cls.allowed_file(file.filename):
            raise ValueError(
                f"Unsupported file type. Supported types: {', '.join(cls.ALLOWED_EXTENSIONS).upper()}"
            )

        # Seek to end to check size, then seek back
        file.seek(0, os.SEEK_END)
        size = file.tell()
        file.seek(0)  # Reset pointer back to beginning

        if size > cls.MAX_FILE_SIZE:
            raise ValueError('File size exceeds the maximum limit of 16MB')

    @classmethod
    def save_document(cls, file, user_id, upload_dir):
        """Processes file upload, saves file, and commits database record.
        
        Args:
            file (FileStorage): Flask file object from request.
            user_id (str): ID of user who uploaded the file.
            upload_dir (str): Host directory path for saving file.
            
        Returns:
            Document: The persisted document database instance.
        """
        cls.validate_file(file)

        if not os.path.exists(upload_dir):
            os.makedirs(upload_dir, exist_ok=True)

        original_filename = secure_filename(file.filename)
        file_ext = original_filename.rsplit('.', 1)[1].lower()
        
        # Generate a unique path to prevent name collision and path traversal
        unique_id = str(uuid.uuid4())
        unique_filename = f"{user_id}_{unique_id}_{original_filename}"
        file_path = os.path.join(upload_dir, unique_filename)

        # Save to disk
        file.save(file_path)
        file_size = os.path.getsize(file_path)

        try:
            new_doc = Document(
                user_id=user_id,
                name=original_filename,
                file_path=file_path,
                file_type=file_ext,
                size_bytes=file_size,
                ocr_status='PENDING'
            )
            db.session.add(new_doc)
            db.session.commit()
            return new_doc
        except Exception as e:
            db.session.rollback()
            # Cleanup saved file on database transaction failure
            if os.path.exists(file_path):
                os.remove(file_path)
            raise RuntimeError(f"Database write failure: {str(e)}")

    @staticmethod
    def list_user_documents(user_id):
        """Retrieves list of documents belonging to user."""
        return Document.query.filter_by(user_id=user_id).order_by(Document.created_at.desc()).all()

    @staticmethod
    def get_document_by_id(doc_id, user_id):
        """Retrieves details of a specific document if it belongs to user."""
        return Document.query.filter_by(id=doc_id, user_id=user_id).first()

    @classmethod
    def delete_document(cls, doc_id, user_id):
        """Deletes document record from database and cleans up stored file on disk."""
        doc = cls.get_document_by_id(doc_id, user_id)
        if not doc:
            raise ValueError('Document not found or access denied')

        file_path = doc.file_path

        try:
            # Remove from DB first
            db.session.delete(doc)
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            raise RuntimeError(f"Database delete failure: {str(e)}")

        # Delete from disk (if db commit succeeds)
        if os.path.exists(file_path):
            try:
                os.remove(file_path)
            except Exception as e:
                # Log disk failure but do not roll back DB transaction since DB record is deleted
                pass

        return True
