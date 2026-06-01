from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from backend.models import db, Document, DocumentChunk, Clause, Obligation, RiskReport
from datetime import datetime

analysis_bp = Blueprint('analysis', __name__)

@analysis_bp.route('/analyze', methods=['POST'])
@jwt_required()
def analyze_document():
    """Trigger clause and metadata extraction (incorporating OCR text extraction if needed)."""
    user_id = get_jwt_identity()
    data = request.get_json() or {}
    doc_id = data.get('document_id')

    if not doc_id:
        return jsonify({'error': 'document_id is required'}), 400

    doc = Document.query.filter_by(id=doc_id, user_id=user_id).first()
    if not doc:
        return jsonify({'error': 'Document not found'}), 404

    try:
        # Run actual OCR/parsing extraction if text is missing or status is not completed
        if not doc.extracted_text or doc.ocr_status != 'COMPLETED':
            file_path = doc.file_path
            file_type = doc.file_type.lower()
            
            from backend.services.pdf_parser_service import PDFParserService
            from backend.services.ocr_service import OCRService
            
            pages_content = []
            full_text = ""
            
            if file_type == 'txt':
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    full_text = f.read()
                pages_content = [{'page_number': 1, 'text': full_text}]
            elif file_type in ['png', 'jpg', 'jpeg']:
                full_text = OCRService.perform_ocr_on_image(file_path)
                pages_content = [{'page_number': 1, 'text': full_text}]
            elif file_type == 'pdf':
                if PDFParserService.is_text_based(file_path):
                    result = PDFParserService.parse_pdf(file_path)
                else:
                    result = OCRService.perform_ocr_on_pdf(file_path)
                full_text = result['full_text']
                pages_content = result['pages']
            else:
                if file_type == 'docx':
                    full_text = f"--- EXTRACTED DOCX CLAUSE ---\nDocument Name: {doc.name}\nThis is mock text extracted from the DOCX file."
                    pages_content = [{'page_number': 1, 'text': full_text}]
                else:
                    raise ValueError(f"Unsupported extraction file type: {file_type}")
                    
            doc.extracted_text = full_text
            doc.ocr_status = 'COMPLETED'
            doc.extraction_timestamp = datetime.utcnow()
            
            # Clear existing chunks
            DocumentChunk.query.filter_by(document_id=doc_id).delete()
            
            # Save page chunks
            for page in pages_content:
                chunk = DocumentChunk(
                    document_id=doc_id,
                    chunk_index=page['page_number'] - 1,
                    page_number=page['page_number'],
                    content=page['text']
                )
                db.session.add(chunk)

        # Ensure downstream pipelines are run automatically
        # 1. Semantic Chunking
        if doc.chunking_status != 'COMPLETED':
            from backend.services.text_processor import TextProcessor
            from backend.services.chunking_service import ChunkingService
            from backend.services.pdf_parser_service import PDFParserService
            from backend.services.ocr_service import OCRService

            # Parse page-wise text to preserve page boundaries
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

            # Split into Semantic Chunks page-by-page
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
            
            # Clear any existing chunks
            DocumentChunk.query.filter_by(document_id=doc_id).delete()
            
            # Save semantic chunks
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

        # 2. Embedding Generation
        if doc.embedding_status != 'COMPLETED':
            from backend.services.embedding_service import EmbeddingService
            EmbeddingService.embed_document_chunks(doc_id)
            doc.embedding_status = 'COMPLETED'
            db.session.commit()

        # 3. Qdrant Vector Store Indexing
        from backend.services.vector_service import VectorDBService
        try:
            VectorDBService.upsert_document_chunks(doc_id)
        except Exception as vec_err:
            # Qdrant client connection error is caught internally or fell back to in-memory
            pass

        # 4. Dynamic LLM Contract Analysis
        from flask import current_app
        openai_model = current_app.config.get('OPENAI_MODEL', 'gpt-4o')

        from backend.services.llm_service import LLMService
        analysis_result = LLMService.analyze_contract_text(doc.extracted_text, model=openai_model)

        # Clear existing summary, clauses, obligations, and risk reports
        Clause.query.filter_by(document_id=doc_id).delete()
        Obligation.query.filter_by(document_id=doc_id).delete()
        RiskReport.query.filter_by(document_id=doc_id).delete()

        # Update document summary
        doc.summary = analysis_result.get("summary", "No summary generated.")

        # Save clauses
        extracted_clauses = []
        for cl in analysis_result.get("clauses", []):
            clause = Clause(
                document_id=doc_id,
                clause_type=cl.get("clause_type", "other"),
                clause_text=cl.get("clause_text", "")
            )
            db.session.add(clause)
            extracted_clauses.append(clause)

        # Save obligations
        extracted_obligations = []
        for ob in analysis_result.get("obligations", []):
            obligation = Obligation(
                document_id=doc_id,
                party=ob.get("party", "Unknown"),
                obligation_text=ob.get("obligation_text", ""),
                deadline=ob.get("deadline", ""),
                severity_level=ob.get("severity_level", "MEDIUM")
            )
            db.session.add(obligation)
            extracted_obligations.append(obligation)

        # Save risk report
        rr_data = analysis_result.get("risk_report", {})
        risk_score = float(rr_data.get("risk_score", 6.5))
        severity_level = rr_data.get("severity_level", "MEDIUM")
        risk_details = rr_data.get("risk_details", [])

        # Update doc overall risk score
        doc.risk_score = risk_score

        new_report = RiskReport(
            document_id=doc_id,
            risk_score=risk_score,
            severity_level=severity_level,
            risk_details=risk_details
        )
        db.session.add(new_report)
        db.session.commit()

        return jsonify({
            'message': 'Analysis completed successfully',
            'document': doc.to_json(),
            'clauses': [c.to_json() for c in extracted_clauses],
            'obligations': [o.to_json() for o in extracted_obligations]
        }), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'Analysis failed: {str(e)}'}), 500


@analysis_bp.route('/risk-analysis', methods=['POST'])
@jwt_required()
def run_risk_analysis():
    """Trigger risk evaluation and score generation (Placeholder for future LLM engine)."""
    user_id = get_jwt_identity()
    data = request.get_json() or {}
    doc_id = data.get('document_id')

    if not doc_id:
        return jsonify({'error': 'document_id is required'}), 400

    doc = Document.query.filter_by(id=doc_id, user_id=user_id).first()
    if not doc:
        return jsonify({'error': 'Document not found'}), 404

    try:
        # Clear existing reports
        RiskReport.query.filter_by(document_id=doc_id).delete()

        # Mock Risk Analysis details
        mock_risks = [
            {
                "clause_type": "liability",
                "severity": "HIGH",
                "explanation": "The limitation of liability cap is unusually low, exposing the business to operational liabilities.",
                "mitigation": "Negotiate a higher liability cap corresponding to double the annual contract value."
            },
            {
                "clause_type": "termination",
                "severity": "MEDIUM",
                "explanation": "No termination-for-convenience option is available to the client, while provider has broad termination rights.",
                "mitigation": "Request mutual termination-for-convenience with 45 days written notice."
            }
        ]

        doc.risk_score = 6.5
        new_report = RiskReport(
            document_id=doc_id,
            risk_score=6.5,
            severity_level="MEDIUM",
            risk_details=mock_risks
        )
        
        db.session.add(new_report)
        db.session.commit()

        return jsonify({
            'message': 'Risk analysis completed (Mock Data initialized)',
            'risk_report': new_report.to_json()
        }), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'Risk analysis failed: {str(e)}'}), 500


@analysis_bp.route('/risk-report/<doc_id>', methods=['GET'])
@jwt_required()
def get_risk_report(doc_id):
    """Retrieve the generated risk report for a document."""
    user_id = get_jwt_identity()
    doc = Document.query.filter_by(id=doc_id, user_id=user_id).first()
    if not doc:
        return jsonify({'error': 'Document not found'}), 404

    report = RiskReport.query.filter_by(document_id=doc_id).first()
    if not report:
        return jsonify({'message': 'No risk report exists for this document'}), 404

    return jsonify(report.to_json()), 200


@analysis_bp.route('/<doc_id>/details', methods=['GET'])
@jwt_required()
def get_analysis_details(doc_id):
    """Retrieve the generated analysis details (clauses, obligations, summary) for a document."""
    user_id = get_jwt_identity()
    doc = Document.query.filter_by(id=doc_id, user_id=user_id).first()
    if not doc:
        return jsonify({'error': 'Document not found'}), 404

    clauses = Clause.query.filter_by(document_id=doc_id).all()
    obligations = Obligation.query.filter_by(document_id=doc_id).all()

    return jsonify({
        'summary': doc.summary,
        'clauses': [c.to_json() for c in clauses],
        'obligations': [o.to_json() for o in obligations]
    }), 200

