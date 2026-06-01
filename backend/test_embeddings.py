import json
import unittest
from datetime import datetime
from backend.app import create_app
from backend.models import db, User, Document, DocumentChunk
from backend.services.embedding_service import EmbeddingService

class TestEmbeddingsWorkflow(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.app.config['TESTING'] = True
        self.app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        self.client = self.app.test_client()
        
        with self.app.app_context():
            db.create_all()
            
            # Setup user
            self.test_user = User(email='embed_test@leximind.ai', password='SecurePassword123')
            db.session.add(self.test_user)
            db.session.commit()
            self.user_id = self.test_user.id
            
            # Authenticate
            response = self.client.post(
                '/api/auth/login',
                data=json.dumps({'email': 'embed_test@leximind.ai', 'password': 'SecurePassword123'}),
                content_type='application/json'
            )
            data = json.loads(response.data.decode('utf-8'))
            self.token = data['access_token']
            self.auth_headers = {'Authorization': f'Bearer {self.token}'}

            # Create standard agreement document
            self.doc = Document(
                user_id=self.user_id,
                name='sample_contract.pdf',
                file_path='mock/path/sample.pdf',
                file_type='pdf',
                size_bytes=2000,
                ocr_status='COMPLETED',
                chunking_status='COMPLETED',
                embedding_status='PENDING'
            )
            db.session.add(self.doc)
            db.session.commit()
            self.doc_id = self.doc.id

            # Create document chunks for the agreement
            self.chunk1 = DocumentChunk(
                document_id=self.doc_id,
                chunk_index=0,
                page_number=1,
                section_title='1. GOVERNING LAW',
                token_count=45,
                content='This Agreement shall be governed by laws of New York State.'
            )
            self.chunk2 = DocumentChunk(
                document_id=self.doc_id,
                chunk_index=1,
                page_number=2,
                section_title='2. INDEMNIFICATION',
                token_count=55,
                content='Each party agrees to indemnify the other against third party claims.'
            )
            db.session.add_all([self.chunk1, self.chunk2])
            db.session.commit()
            self.chunk1_id = self.chunk1.id
            self.chunk2_id = self.chunk2.id

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()

    def test_embedding_generation_service(self):
        print("\n--- 1. Testing direct vector generation ---")
        vector = EmbeddingService.generate_embedding("Contract text sample")
        self.assertIsInstance(vector, list)
        self.assertEqual(len(vector), 1024)
        for val in vector:
            self.assertIsInstance(val, float)
            
        print("\n--- 2. Testing deterministic mock generation ---")
        v1 = EmbeddingService.generate_embedding("Indemnification clause")
        v2 = EmbeddingService.generate_embedding("Indemnification clause")
        v3 = EmbeddingService.generate_embedding("Different text block")
        self.assertEqual(v1, v2)
        self.assertNotEqual(v1, v3)

        print("\n--- 3. Testing batch embedding generation ---")
        vectors = EmbeddingService.generate_embeddings_batch([
            "First chunk text data",
            "Second chunk text data"
        ])
        self.assertEqual(len(vectors), 2)
        self.assertEqual(len(vectors[0]), 1024)
        self.assertEqual(len(vectors[1]), 1024)

    def test_db_persistence_service(self):
        print("\n--- 4. Testing document chunks bulk vectorization ---")
        with self.app.app_context():
            result = EmbeddingService.embed_document_chunks(self.doc_id)
            print(f"Service return: {result}")
            self.assertEqual(result['status'], 'COMPLETED')
            self.assertEqual(result['embedded_count'], 2)
            self.assertEqual(result['dimension'], 1024)

            # Assert database persistence
            doc = db.session.get(Document, self.doc_id)
            self.assertEqual(doc.embedding_status, 'COMPLETED')

            chunks = DocumentChunk.query.filter_by(document_id=self.doc_id).all()
            for chunk in chunks:
                self.assertEqual(chunk.embedding_status, 'COMPLETED')
                self.assertEqual(chunk.embedding_dimension, 1024)
                self.assertIsNotNone(chunk.vector_id)
                self.assertIsNotNone(chunk.embedding_model)
                self.assertIsNotNone(chunk.embedding_created_at)

    def test_api_routes(self):
        print("\n--- 5. Triggering document embedding via REST API ---")
        response = self.client.post(f'/api/documents/{self.doc_id}/embed', headers=self.auth_headers)
        data = json.loads(response.data.decode('utf-8'))
        print(f"Status: {response.status_code}")
        print(f"Response: {data}")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(data['embedding_status'], 'COMPLETED')
        self.assertEqual(data['embedded_count'], 2)

        print("\n--- 6. Retrieving document embedding status ---")
        response = self.client.get(f'/api/documents/{self.doc_id}/embedding-status', headers=self.auth_headers)
        data = json.loads(response.data.decode('utf-8'))
        print(f"Status: {response.status_code}")
        print(f"Response: {data}")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(data['embedding_status'], 'COMPLETED')
        self.assertEqual(data['total_chunks_count'], 2)
        self.assertEqual(data['embedded_chunks_count'], 2)

        print("\n--- 7. Retrieving specific chunk embedding metadata ---")
        response = self.client.get(f'/api/chunks/{self.chunk1_id}/embedding', headers=self.auth_headers)
        data = json.loads(response.data.decode('utf-8'))
        print(f"Status: {response.status_code}")
        print(f"Response: {data}")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(data['chunk_id'], self.chunk1_id)
        self.assertEqual(data['embedding_status'], 'COMPLETED')
        self.assertIsNotNone(data['vector_id'])
        self.assertEqual(data['embedding_dimension'], 1024)

    def test_error_handling(self):
        print("\n--- 8. Testing chunk-pending document block ---")
        with self.app.app_context():
            no_chunk_doc = Document(
                user_id=self.user_id,
                name='no_chunk.pdf',
                file_path='mock/path/no_chunk.pdf',
                file_type='pdf',
                size_bytes=100,
                ocr_status='COMPLETED',
                chunking_status='PENDING'
            )
            db.session.add(no_chunk_doc)
            db.session.commit()
            no_chunk_doc_id = no_chunk_doc.id

        response = self.client.post(f'/api/documents/{no_chunk_doc_id}/embed', headers=self.auth_headers)
        data = json.loads(response.data.decode('utf-8'))
        print(f"Status: {response.status_code}")
        print(f"Response: {data}")
        self.assertEqual(response.status_code, 400)
        self.assertIn('error', data)

if __name__ == '__main__':
    unittest.main()
