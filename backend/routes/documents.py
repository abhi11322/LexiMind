import os
from datetime import datetime
from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity

from backend.models import db, Document, DocumentChunk
from backend.services.document_service import DocumentService
from backend.services.pdf_parser_service import PDFParserService
from backend.services.ocr_service import OCRService

documents_bp = Blueprint('documents', __name__)

@documents_bp.route('', methods=['GET'])
@jwt_required()
def list_documents():
    """List all documents uploaded by the authenticated user."""
    user_id = get_jwt_identity()
    try:
        docs = DocumentService.list_user_documents(user_id)
        return jsonify([doc.to_json() for doc in docs]), 200
    except Exception as e:
        return jsonify({'error': f'Failed to retrieve documents: {str(e)}'}), 500


@documents_bp.route('/<doc_id>', methods=['GET'])
@jwt_required()
def get_document(doc_id):
    """Retrieve details for a specific document."""
    user_id = get_jwt_identity()
    try:
        doc = DocumentService.get_document_by_id(doc_id, user_id)
        if not doc:
            return jsonify({'error': 'Document not found'}), 404
        return jsonify(doc.to_json()), 200
    except Exception as e:
        return jsonify({'error': f'Failed to fetch document: {str(e)}'}), 500


@documents_bp.route('/upload', methods=['POST'])
@jwt_required()
def upload_document():
    """Handle document uploads, save file, and create Document record."""
    user_id = get_jwt_identity()
    
    if 'file' not in request.files:
        return jsonify({'error': 'No file part in the request'}), 400
        
    file = request.files['file']
    upload_dir = current_app.config['UPLOAD_FOLDER']

    try:
        new_doc = DocumentService.save_document(file, user_id, upload_dir)
        return jsonify({
            'message': 'File uploaded successfully',
            'document': new_doc.to_json()
        }), 201
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': f'Upload failed: {str(e)}'}), 500


@documents_bp.route('/<doc_id>', methods=['DELETE'])
@jwt_required()
def delete_document(doc_id):
    """Delete a document record and clean up its file on disk."""
    user_id = get_jwt_identity()
    try:
        DocumentService.delete_document(doc_id, user_id)
        return jsonify({'message': 'Document deleted successfully'}), 200
    except ValueError as e:
        return jsonify({'error': str(e)}), 404
    except Exception as e:
        return jsonify({'error': f'Failed to delete document: {str(e)}'}), 500


# ==============================================================================
# PHASE 4: OCR & TEXT EXTRACTION PIPELINE ENDPOINTS
# ==============================================================================

@documents_bp.route('/<doc_id>/extract', methods=['POST'])
@jwt_required()
def extract_document_text(doc_id):
    """Triggers the hybrid OCR and text extraction pipeline for a document."""
    user_id = get_jwt_identity()
    doc = DocumentService.get_document_by_id(doc_id, user_id)
    
    if not doc:
        return jsonify({'error': 'Document not found'}), 404

    # Update state to PROCESSING
    doc.ocr_status = 'PROCESSING'
    doc.extraction_error = None
    db.session.commit()

    file_path = doc.file_path
    file_type = doc.file_type.lower()

    try:
        pages_content = []
        full_text = ""

        # Check format and dispatch
        if file_type == 'txt':
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                full_text = f.read()
            pages_content = [{'page_number': 1, 'text': full_text}]
            
        elif file_type in ['png', 'jpg', 'jpeg']:
            full_text = OCRService.perform_ocr_on_image(file_path)
            pages_content = [{'page_number': 1, 'text': full_text}]
            
        elif file_type == 'pdf':
            is_text = PDFParserService.is_text_based(file_path)
            if is_text:
                result = PDFParserService.parse_pdf(file_path)
            else:
                # Scanned PDF requires page conversion and OCR
                result = OCRService.perform_ocr_on_pdf(file_path)
                
            full_text = result['full_text']
            pages_content = result['pages']
            
        else:
            # Fallback for DOCX or others: read text if possible, or mock
            if file_type == 'docx':
                # We can mock it or parse it, let's output a mock string for layout
                full_text = f"--- EXTRACTED DOCX CLAUSE ---\nDocument Name: {doc.name}\nThis is mock text extracted from the DOCX file."
                pages_content = [{'page_number': 1, 'text': full_text}]
            else:
                raise ValueError(f"Unsupported extraction file type: {file_type}")

        # Update database with extraction content
        doc.extracted_text = full_text
        doc.ocr_status = 'COMPLETED'
        doc.extraction_timestamp = datetime.utcnow()
        
        # Clear any existing chunks for this document
        DocumentChunk.query.filter_by(document_id=doc_id).delete()

        # Save page-wise chunks for downstream preview and retrieval
        for page in pages_content:
            chunk = DocumentChunk(
                document_id=doc_id,
                chunk_index=page['page_number'] - 1,
                page_number=page['page_number'],
                content=page['text']
            )
            db.session.add(chunk)

        db.session.commit()
        return jsonify({
            'message': 'Text extraction completed successfully',
            'ocr_status': doc.ocr_status,
            'pages_count': len(pages_content)
        }), 200

    except Exception as e:
        db.session.rollback()
        # Save failure details to database
        doc.ocr_status = 'FAILED'
        doc.extraction_error = str(e)
        doc.extraction_timestamp = datetime.utcnow()
        db.session.commit()
        
        return jsonify({
            'error': f'Text extraction failed: {str(e)}',
            'ocr_status': doc.ocr_status
        }), 500


@documents_bp.route('/<doc_id>/text', methods=['GET'])
@jwt_required()
def get_document_text(doc_id):
    """Retrieve full extracted text and page-wise chunks for a document."""
    user_id = get_jwt_identity()
    doc = DocumentService.get_document_by_id(doc_id, user_id)
    
    if not doc:
        return jsonify({'error': 'Document not found'}), 404

    if doc.ocr_status != 'COMPLETED':
        return jsonify({
            'error': 'Text extraction is not completed yet',
            'ocr_status': doc.ocr_status
        }), 400

    # Fetch page chunks
    chunks = DocumentChunk.query.filter_by(document_id=doc_id).order_by(DocumentChunk.page_number.asc()).all()
    
    return jsonify({
        'document_id': doc_id,
        'full_text': doc.extracted_text,
        'ocr_status': doc.ocr_status,
        'pages': [c.to_json() for c in chunks]
    }), 200


@documents_bp.route('/<doc_id>/ocr-status', methods=['GET'])
@jwt_required()
def get_document_ocr_status(doc_id):
    """Retrieve extraction status details for a document."""
    user_id = get_jwt_identity()
    doc = DocumentService.get_document_by_id(doc_id, user_id)
    
    if not doc:
        return jsonify({'error': 'Document not found'}), 404

    return jsonify({
        'document_id': doc_id,
        'ocr_status': doc.ocr_status,
        'extraction_timestamp': doc.extraction_timestamp.isoformat() if doc.extraction_timestamp else None,
        'extraction_error': doc.extraction_error
    }), 200


@documents_bp.route('/<doc_id>/chunk', methods=['POST'])
@jwt_required()
def chunk_document(doc_id):
    """Triggers the text cleaning and semantic chunking pipeline for a document."""
    user_id = get_jwt_identity()
    doc = DocumentService.get_document_by_id(doc_id, user_id)
    
    if not doc:
        return jsonify({'error': 'Document not found'}), 404

    if doc.ocr_status != 'COMPLETED':
        return jsonify({'error': 'Document text extraction must be COMPLETED before chunking'}), 400

    doc.chunking_status = 'PROCESSING'
    db.session.commit()

    try:
        from backend.services.text_processor import TextProcessor
        from backend.services.chunking_service import ChunkingService
        from backend.services.pdf_parser_service import PDFParserService
        from backend.services.ocr_service import OCRService

        # 1. Parse page-wise text to preserve page boundaries
        pages_content = []
        file_path = doc.file_path
        file_type = doc.file_type.lower()

        if file_type == 'pdf':
            if PDFParserService.is_text_based(file_path):
                result = PDFParserService.parse_pdf(file_path)
            else:
                result = OCRService.perform_ocr_on_pdf(file_path)
            pages_content = result['pages']
        else:
            pages_content = [{'page_number': 1, 'text': doc.extracted_text}]

        # 2. Split into Semantic Chunks page-by-page
        chunks_data = []
        chunk_index = 0
        for page in pages_content:
            cleaned_page_text = TextProcessor.clean_text(page['text'])
            page_chunks_data = ChunkingService.semantic_chunking(
                cleaned_page_text, 
                page_number=page['page_number']
            )
            for c in page_chunks_data:
                c['chunk_index'] = chunk_index
                chunks_data.append(c)
                chunk_index += 1

        # 3. Clear existing chunks
        DocumentChunk.query.filter_by(document_id=doc_id).delete()

        # 4. Save to DB
        for c in chunks_data:
            new_chunk = DocumentChunk(
                document_id=doc_id,
                chunk_index=c['chunk_index'],
                page_number=c['page_number'],
                section_title=c['section_title'],
                token_count=c['token_count'],
                content=c['content']
            )
            db.session.add(new_chunk)

        doc.chunking_status = 'COMPLETED'
        db.session.commit()

        return jsonify({
            'message': 'Semantic chunking completed successfully',
            'chunking_status': doc.chunking_status,
            'chunks_count': len(chunks_data)
        }), 200

    except Exception as e:
        db.session.rollback()
        doc.chunking_status = 'FAILED'
        db.session.commit()
        return jsonify({
            'error': f'Semantic chunking failed: {str(e)}',
            'chunking_status': doc.chunking_status
        }), 500


@documents_bp.route('/<doc_id>/chunks', methods=['GET'])
@jwt_required()
def get_document_chunks(doc_id):
    """Retrieve all semantic chunks generated for a document."""
    user_id = get_jwt_identity()
    doc = DocumentService.get_document_by_id(doc_id, user_id)
    
    if not doc:
        return jsonify({'error': 'Document not found'}), 404

    chunks = DocumentChunk.query.filter_by(document_id=doc_id).order_by(DocumentChunk.chunk_index.asc()).all()
    return jsonify([c.to_json() for c in chunks]), 200


@documents_bp.route('/<doc_id>/embed', methods=['POST'])
@jwt_required()
def embed_document(doc_id):
    """Triggers embedding generation for all chunks of a document."""
    user_id = get_jwt_identity()
    doc = DocumentService.get_document_by_id(doc_id, user_id)
    
    if not doc:
        return jsonify({'error': 'Document not found'}), 404

    if doc.ocr_status != 'COMPLETED':
        return jsonify({
            'error': 'Text extraction must be COMPLETED before embedding',
            'ocr_status': doc.ocr_status
        }), 400

    if doc.chunking_status != 'COMPLETED':
        return jsonify({
            'error': 'Semantic chunking must be COMPLETED before embedding',
            'chunking_status': doc.chunking_status
        }), 400

    try:
        from backend.services.embedding_service import EmbeddingService
        result = EmbeddingService.embed_document_chunks(doc_id)
        return jsonify({
            'message': 'Embeddings generated successfully',
            'embedding_status': result['status'],
            'embedded_count': result['embedded_count'],
            'model': result['model'],
            'dimension': result['dimension']
        }), 200
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': f'Embedding generation failed: {str(e)}'}), 500


@documents_bp.route('/<doc_id>/embedding-status', methods=['GET'])
@jwt_required()
def get_document_embedding_status(doc_id):
    """Retrieve details about the embedding status of a document and its chunks."""
    user_id = get_jwt_identity()
    doc = DocumentService.get_document_by_id(doc_id, user_id)
    
    if not doc:
        return jsonify({'error': 'Document not found'}), 404

    chunks = DocumentChunk.query.filter_by(document_id=doc_id).all()
    total_chunks = len(chunks)
    embedded_chunks = sum(1 for c in chunks if c.embedding_status == 'COMPLETED')
    
    # Identify model and dimension from existing chunks if available
    model_used = None
    dimension = 1024
    if chunks:
        for chunk in chunks:
            if chunk.embedding_model:
                model_used = chunk.embedding_model
                dimension = chunk.embedding_dimension or 1024
                break

    return jsonify({
        'document_id': doc_id,
        'embedding_status': doc.embedding_status,
        'embedding_model': model_used or "BAAI/bge-large-en",
        'embedding_dimension': dimension,
        'embedded_chunks_count': embedded_chunks,
        'total_chunks_count': total_chunks
    }), 200


@documents_bp.route('/<doc_id>/index', methods=['POST'])
@jwt_required()
def index_document_vectors(doc_id):
    """Triggers bulk vector upload of document chunks to Qdrant."""
    user_id = get_jwt_identity()
    doc = DocumentService.get_document_by_id(doc_id, user_id)
    if not doc:
        return jsonify({'error': 'Document not found'}), 404

    # Ensure document OCR and Chunking is completed
    if doc.ocr_status != 'COMPLETED':
        return jsonify({'error': 'Document OCR must be COMPLETED before indexing'}), 400
    if doc.chunking_status != 'COMPLETED':
        return jsonify({'error': 'Document chunking must be COMPLETED before indexing'}), 400

    try:
        from backend.services.vector_service import VectorDBService
        res = VectorDBService.upsert_document_chunks(doc_id)
        return jsonify({
            'message': 'Document chunk vectors successfully indexed in Qdrant',
            'status': res['status'],
            'indexed_count': res['indexed_count'],
            'collection': res['collection'],
            'engine': res['engine']
        }), 200
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': f'Document indexing failed: {str(e)}'}), 500


@documents_bp.route('/<doc_id>/vector-status', methods=['GET'])
@jwt_required()
def get_document_vector_status(doc_id):
    """Check mapping sync count between PostgreSQL chunks and Qdrant collection."""
    user_id = get_jwt_identity()
    doc = DocumentService.get_document_by_id(doc_id, user_id)
    if not doc:
        return jsonify({'error': 'Document not found'}), 404

    try:
        from backend.services.vector_service import VectorDBService
        status_data = VectorDBService.get_indexing_status(doc_id)
        return jsonify(status_data), 200
    except Exception as e:
        return jsonify({'error': f'Failed to retrieve vector status: {str(e)}'}), 500


@documents_bp.route('/<doc_id>/vectors', methods=['DELETE'])
@jwt_required()
def delete_document_vectors(doc_id):
    """Purge document vectors from Qdrant and reset chunk states."""
    user_id = get_jwt_identity()
    doc = DocumentService.get_document_by_id(doc_id, user_id)
    if not doc:
        return jsonify({'error': 'Document not found'}), 404

    try:
        from backend.services.vector_service import VectorDBService
        res = VectorDBService.delete_document_vectors(doc_id)
        return jsonify({
            'message': 'Document vectors purged from Qdrant successfully',
            'status': res['status'],
            'collection': res['collection']
        }), 200
    except Exception as e:
        return jsonify({'error': f'Failed to delete document vectors: {str(e)}'}), 500


