import json
import unittest
from datetime import datetime
from backend.app import create_app
from backend.models import db, User, Document, DocumentChunk
from backend.services.vector_service import VectorDBService

class TestQdrantWorkflow(unittest.TestCase):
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
            self.test_user = User(email='qdrant_test@leximind.ai', password='SecurePassword123')
            db.session.add(self.test_user)
            db.session.commit()
            self.user_id = self.test_user.id
            
            # Authenticate
            response = self.client.post(
                '/api/auth/login',
                data=json.dumps({'email': 'qdrant_test@leximind.ai', 'password': 'SecurePassword123'}),
                content_type='application/json'
            )
            data = json.loads(response.data.decode('utf-8'))
            self.token = data['access_token']
            self.auth_headers = {'Authorization': f'Bearer {self.token}'}

            # Create document
            self.doc = Document(
                user_id=self.user_id,
                name='legal_deed.pdf',
                file_path='mock/path/deed.pdf',
                file_type='pdf',
                size_bytes=1500,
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
                content='The lease term shall commence on June 1, 2026 and continue for a period of three years.'
            )
            self.chunk2 = DocumentChunk(
                document_id=self.doc_id,
                chunk_index=1,
                page_number=1,
                section_title='2. SECURITY DEPOSIT',
                token_count=110,
                content='Tenant shall deposit with Landlord the sum of five thousand dollars as security for performance.'
            )
            db.session.add_all([self.chunk1, self.chunk2])
            db.session.commit()
            self.chunk1_id = self.chunk1.id
            self.chunk2_id = self.chunk2.id

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()

    def test_qdrant_service_and_collections(self):
        print("\n--- 1. Testing Qdrant client initialization & collection creation ---")
        client = VectorDBService.initialize_client()
        self.assertIsNotNone(client)
        self.assertEqual(VectorDBService._client_mode, "in-memory")

        # Verify collection creation safety
        VectorDBService.create_collection_if_not_exists()
        collections = client.get_collections().collections
        self.assertTrue(any(c.name == self.app.config.get('QDRANT_COLLECTION', 'leximind_chunks') for c in collections))

    def test_document_indexing_pipeline(self):
        print("\n--- 2. Testing Qdrant upserts and sync check ---")
        with self.app.app_context():
            res = VectorDBService.upsert_document_chunks(self.doc_id)
            print(f"Upsert result: {res}")
            self.assertEqual(res['status'], 'COMPLETED')
            self.assertEqual(res['indexed_count'], 2)

            # Check status syncing
            status = VectorDBService.get_indexing_status(self.doc_id)
            print(f"Index status: {status}")
            self.assertEqual(status['status'], 'COMPLETED')
            self.assertEqual(status['indexed_vectors'], 2)
            self.assertEqual(status['total_chunks'], 2)
            self.assertEqual(status['sync_percent'], 100)

            # Assert DB column sync
            chunks = DocumentChunk.query.filter_by(document_id=self.doc_id).all()
            for chunk in chunks:
                self.assertEqual(chunk.embedding_status, 'COMPLETED')
                self.assertIsNotNone(chunk.vector_id)
                self.assertEqual(chunk.embedding_dimension, 1024)

    def test_semantic_search_functionality(self):
        print("\n--- 3. Testing Qdrant semantic query search ---")
        with self.app.app_context():
            # First index document
            VectorDBService.upsert_document_chunks(self.doc_id)
            
            # Perform query search
            query = "lease commencement date"
            search_res = VectorDBService.semantic_search(
                query=query,
                document_id=self.doc_id,
                top_k=2,
                threshold=0.0
            )
            print(f"Search results: {search_res}")
            self.assertEqual(search_res['query'], query)
            self.assertIn('debugging', search_res)
            self.assertIn('search_engine', search_res['debugging'])
            
            results = search_res['results']
            self.assertGreater(len(results), 0)
            
            # Verify score normalization range [0, 1]
            for hit in results:
                self.assertTrue(0.0 <= hit['score'] <= 1.0)
                self.assertIn('metadata', hit)
                self.assertIn('page_number', hit['metadata'])
                self.assertIn('section_title', hit['metadata'])
                self.assertIn('token_count', hit['metadata'])
                self.assertIn('embedding_model', hit['metadata'])
                self.assertIn('content', hit)
                self.assertIsNotNone(hit['content'])

    def test_vector_deletion_cleanup(self):
        print("\n--- 4. Testing document vectors purging from collection ---")
        with self.app.app_context():
            VectorDBService.upsert_document_chunks(self.doc_id)
            
            # Purge vectors
            del_res = VectorDBService.delete_document_vectors(self.doc_id)
            print(f"Delete result: {del_res}")
            self.assertEqual(del_res['status'], 'DELETED')

            # Verify Qdrant vector counts
            status = VectorDBService.get_indexing_status(self.doc_id)
            self.assertEqual(status['status'], 'NOT_INDEXED')
            self.assertEqual(status['indexed_vectors'], 0)

            # Verify DB reset states
            doc = db.session.get(Document, self.doc_id)
            self.assertEqual(doc.embedding_status, 'PENDING')
            chunks = DocumentChunk.query.filter_by(document_id=self.doc_id).all()
            for chunk in chunks:
                self.assertEqual(chunk.embedding_status, 'PENDING')
                self.assertIsNone(chunk.vector_id)

    def test_api_integration_routes(self):
        print("\n--- 5. Testing index trigger API endpoints ---")
        # Trigger index via POST API
        response = self.client.post(f'/api/documents/{self.doc_id}/index', headers=self.auth_headers)
        data = json.loads(response.data.decode('utf-8'))
        print(f"Index POST Status: {response.status_code}")
        print(f"Response: {data}")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(data['status'], 'COMPLETED')
        self.assertEqual(data['indexed_count'], 2)

        # Retrieve status via GET API
        response = self.client.get(f'/api/documents/{self.doc_id}/vector-status', headers=self.auth_headers)
        data = json.loads(response.data.decode('utf-8'))
        print(f"Status GET Status: {response.status_code}")
        print(f"Response: {data}")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(data['status'], 'COMPLETED')
        self.assertEqual(data['sync_percent'], 100)

        # Query semantic search via POST API
        search_payload = {
            "query": "security deposit sum",
            "document_id": self.doc_id,
            "top_k": 1,
            "threshold": 0.1
        }
        response = self.client.post('/api/search/semantic', data=json.dumps(search_payload), content_type='application/json', headers=self.auth_headers)
        data = json.loads(response.data.decode('utf-8'))
        print(f"Search POST Status: {response.status_code}")
        print(f"Response: {data}")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(data['query'], "security deposit sum")
        self.assertEqual(len(data['results']), 1)
        self.assertTrue(data['results'][0]['score'] > 0.0)

        # Delete vectors via DELETE API
        response = self.client.delete(f'/api/documents/{self.doc_id}/vectors', headers=self.auth_headers)
        data = json.loads(response.data.decode('utf-8'))
        print(f"Delete DELETE Status: {response.status_code}")
        print(f"Response: {data}")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(data['status'], 'DELETED')

if __name__ == '__main__':
    unittest.main()
