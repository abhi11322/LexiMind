import json
import unittest
from backend.app import create_app
from backend.models import db, User, Document, DocumentChunk, ChatHistory
from backend.services.vector_service import VectorDBService
from backend.services.llm_service import LLMService
from backend.services.rag_service import RAGService

class TestRAGPipeline(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.app.config['TESTING'] = True
        self.app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        # Enforce memory Qdrant collection for test stability
        self.app.config['QDRANT_HOST'] = None
        self.app.config['QDRANT_URL'] = None
        self.client = self.app.test_client()
        
        with self.app.app_context():
            db.create_all()
            
            # Setup user
            self.test_user = User(email='rag_test@leximind.ai', password='SecurePassword123')
            db.session.add(self.test_user)
            db.session.commit()
            self.user_id = self.test_user.id
            
            # Authenticate
            response = self.client.post(
                '/api/auth/login',
                data=json.dumps({'email': 'rag_test@leximind.ai', 'password': 'SecurePassword123'}),
                content_type='application/json'
            )
            data = json.loads(response.data.decode('utf-8'))
            self.token = data['access_token']
            self.auth_headers = {'Authorization': f'Bearer {self.token}'}

            # Create document
            self.doc = Document(
                user_id=self.user_id,
                name='rental_agreement.pdf',
                file_path='mock/path/rental.pdf',
                file_type='pdf',
                size_bytes=2048,
                ocr_status='COMPLETED',
                chunking_status='COMPLETED',
                embedding_status='PENDING'
            )
            db.session.add(self.doc)
            db.session.commit()
            self.doc_id = self.doc.id

            # Create chunks
            self.chunk1 = DocumentChunk(
                document_id=self.doc_id,
                chunk_index=0,
                page_number=1,
                section_title='1. LEASE TERM',
                token_count=120,
                content='The lease term shall commence on June 1, 2026 and continue for a period of three years. Termination requires three months notice.'
            )
            self.chunk2 = DocumentChunk(
                document_id=self.doc_id,
                chunk_index=1,
                page_number=2,
                section_title='2. SECURITY DEPOSIT',
                token_count=110,
                content='Tenant shall deposit with Landlord the sum of five thousand dollars as security for performance. This deposit will be returned within 30 days.'
            )
            self.chunk3 = DocumentChunk(
                document_id=self.doc_id,
                chunk_index=2,
                page_number=3,
                section_title='3. PET POLICY',
                token_count=80,
                content='No pets are allowed on the premises without prior written consent from the landlord.'
            )
            db.session.add_all([self.chunk1, self.chunk2, self.chunk3])
            db.session.commit()

            # Index chunks in memory Qdrant collection
            VectorDBService.upsert_document_chunks(self.doc_id)

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()

    def test_llm_fallback_generator(self):
        print("\n--- Testing LLM service simulated fallback ---")
        chunks_list = [
            {"id": "c1", "section_title": "1. LEASE TERM", "page_number": 1, "content": "The lease term shall commence on June 1, 2026."},
            {"id": "c2", "section_title": "2. SECURITY DEPOSIT", "page_number": 2, "content": "Tenant shall deposit with Landlord the sum of five thousand dollars."}
        ]
        
        # Match case
        res = LLMService.generate_response(
            prompt="Dummy prompt",
            system_instruction="Dummy instruction",
            query="When does the lease term commence?",
            chunks=chunks_list
        )
        print(f"Fallback response: {res['answer']}")
        self.assertEqual(res["model_used"], "simulated-legal-fallback")
        self.assertIn("June 1, 2026", res["answer"])
        self.assertIn("Section 1. LEASE TERM", res["answer"])

        # No match case
        res_no_match = LLMService.generate_response(
            prompt="Dummy prompt",
            system_instruction="Dummy instruction",
            query="What is the capital of France?",
            chunks=chunks_list
        )
        self.assertIn("I am sorry, but the retrieved contract context does not contain information", res_no_match["answer"])

    def test_rag_unsupported_query_detection(self):
        print("\n--- Testing RAG unsupported query detection (low score threshold) ---")
        with self.app.app_context():
            # Ask a completely irrelevant query
            res = RAGService.orchestrate_query(
                query="How do I bake a chocolate cake?",
                doc_id=self.doc_id,
                user_id=self.user_id,
                top_k=2
            )
            print(f"Irrelevant query answer: {res['answer']}")
            self.assertIn("does not contain information", res["answer"])
            self.assertEqual(res["confidence"], "Low")
            self.assertEqual(res["debugging"]["llm_latency_ms"], 0.0) # Bypassed LLM
            self.assertEqual(len(res["retrieved_chunks"]), 0)

    def test_rag_context_truncation_safety(self):
        print("\n--- Testing RAG context truncation safety ---")
        with self.app.app_context():
            # Create a very long chunk content to trigger truncation
            long_content = "Word " * 3000  # 3000 words * ~5 chars = 15,000 characters (exceeds 12k chars budget)
            long_chunk = DocumentChunk(
                document_id=self.doc_id,
                chunk_index=3,
                page_number=4,
                section_title='4. OVERFLOW',
                token_count=3000,
                content=long_content
            )
            db.session.add(long_chunk)
            db.session.commit()
            
            # Reindex
            VectorDBService.upsert_document_chunks(self.doc_id)
            
            # Request search that includes the long chunk
            res = RAGService.orchestrate_query(
                query="overflow word",
                doc_id=self.doc_id,
                user_id=self.user_id,
                top_k=4
            )
            
            # Check combined character length of retrieved chunks
            total_chars = sum(len(c["content"]) for c in res["retrieved_chunks"])
            print(f"Total context character length: {total_chars}")
            self.assertTrue(total_chars <= 12200) # Under threshold + small suffix margin
            self.assertTrue(any("[TRUNCATED]" in c["content"] for c in res["retrieved_chunks"]))

    def test_rag_confidence_classification(self):
        print("\n--- Testing RAG confidence classification ---")
        with self.app.app_context():
            # Query matching chunk 1 closely
            res_high = RAGService.orchestrate_query(
                query="lease commence term June 1, 2026",
                doc_id=self.doc_id,
                user_id=self.user_id,
                top_k=2
            )
            print(f"High match confidence: {res_high['confidence']}")
            # Since it matches exact words, score should be high
            self.assertIn(res_high['confidence'], ["High", "Medium"])

    def test_api_chat_routes(self):
        print("\n--- Testing API endpoints for chat ---")
        # 1. Test POST /api/chat/query
        payload = {
            "query": "What is the security deposit?",
            "document_id": self.doc_id,
            "top_k": 2
        }
        response = self.client.post(
            '/api/chat/query',
            data=json.dumps(payload),
            content_type='application/json',
            headers=self.auth_headers
        )
        data = json.loads(response.data.decode('utf-8'))
        print(f"Query API response: {data}")
        self.assertEqual(response.status_code, 200)
        self.assertIn("five thousand dollars", data["answer"])
        self.assertGreater(len(data["citations"]), 0)
        self.assertIn("SECURITY DEPOSIT", data["citations"][0]["section_title"])
        self.assertEqual(data["citations"][0]["page_number"], 2)

        # 2. Test POST /api/chat/followup
        followup_payload = {
            "query": "Is there a pet policy?",
            "document_id": self.doc_id,
            "top_k": 2
        }
        response_follow = self.client.post(
            '/api/chat/followup',
            data=json.dumps(followup_payload),
            content_type='application/json',
            headers=self.auth_headers
        )
        data_follow = json.loads(response_follow.data.decode('utf-8'))
        print(f"Follow-up API response: {data_follow}")
        self.assertEqual(response_follow.status_code, 200)
        self.assertIn("pets are allowed", data_follow["answer"])

        # 3. Test GET /api/chat/history/<document_id>
        response_hist = self.client.get(
            f'/api/chat/history/{self.doc_id}',
            headers=self.auth_headers
        )
        data_hist = json.loads(response_hist.data.decode('utf-8'))
        print(f"Chat History API response length: {len(data_hist)}")
        self.assertEqual(response_hist.status_code, 200)
        # Should contain at least 4 items (2 user questions, 2 assistant responses)
        self.assertGreaterEqual(len(data_hist), 4)
        self.assertEqual(data_hist[0]["sender"], "user")
        self.assertEqual(data_hist[1]["sender"], "assistant")

if __name__ == '__main__':
    unittest.main()
