import json
import unittest
from backend.app import create_app
from backend.models import db, User, Document, DocumentChunk

class TestChunkingWorkflow(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.app.config['TESTING'] = True
        self.app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        self.client = self.app.test_client()
        
        with self.app.app_context():
            db.create_all()
            
            # Setup user
            self.test_user = User(email='chunker_test@leximind.ai', password='SecurePassword123')
            db.session.add(self.test_user)
            db.session.commit()
            self.user_id = self.test_user.id
            
            # Authenticate
            response = self.client.post(
                '/api/auth/login',
                data=json.dumps({'email': 'chunker_test@leximind.ai', 'password': 'SecurePassword123'}),
                content_type='application/json'
            )
            data = json.loads(response.data.decode('utf-8'))
            self.token = data['access_token']
            self.auth_headers = {'Authorization': f'Bearer {self.token}'}

            # Create an OCR-completed document
            self.doc = Document(
                user_id=self.user_id,
                name='standard_agreement.pdf',
                file_path='mock/path/agreement.pdf',
                file_type='pdf',
                size_bytes=1000,
                ocr_status='COMPLETED',
                extracted_text=(
                    "1. GOVERNING LAW\n"
                    "This Agreement shall be governed, interpreted, and construed by, through, and under "
                    "the laws of the State of New York, without regard to conflict of laws principles.\n\n"
                    "2. LIMITATION OF LIABILITY\n"
                    "Except for gross negligence or willful misconduct, the maximum liability of either party "
                    "under this agreement shall not exceed the total fees paid in the trailing twelve months."
                )
            )
            db.session.add(self.doc)
            db.session.commit()
            self.doc_id = self.doc.id

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()

    def test_complete_chunking_pipeline(self):
        # 1. Trigger chunking
        print("\n--- 1. Triggering semantic chunking ---")
        response = self.client.post(f'/api/documents/{self.doc_id}/chunk', headers=self.auth_headers)
        data = json.loads(response.data.decode('utf-8'))
        print(f"Status: {response.status_code}")
        print(f"Response: {data}")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(data['chunking_status'], 'COMPLETED')
        self.assertGreater(data['chunks_count'], 0)

        # 2. Get document chunks list
        print("\n--- 2. Fetching document chunks list ---")
        response = self.client.get(f'/api/documents/{self.doc_id}/chunks', headers=self.auth_headers)
        chunks_list = json.loads(response.data.decode('utf-8'))
        print(f"Status: {response.status_code}")
        print(f"Chunks Count: {len(chunks_list)}")
        print(f"First Chunk Data: {chunks_list[0]}")
        self.assertEqual(response.status_code, 200)
        self.assertGreater(len(chunks_list), 0)
        
        # Verify custom fields exist in serialization
        self.assertIn('section_title', chunks_list[0])
        self.assertIn('token_count', chunks_list[0])
        self.assertGreater(chunks_list[0]['token_count'], 0)
        first_chunk_id = chunks_list[0]['id']

        # 3. Get single chunk details
        print("\n--- 3. Fetching single chunk details ---")
        response = self.client.get(f'/api/chunks/{first_chunk_id}', headers=self.auth_headers)
        chunk_detail = json.loads(response.data.decode('utf-8'))
        print(f"Status: {response.status_code}")
        print(f"Response Content: {chunk_detail}")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(chunk_detail['id'], first_chunk_id)
        self.assertEqual(chunk_detail['document_id'], self.doc_id)

        # 4. Trigger chunking on non-completed document (should fail)
        print("\n--- 4. Testing chunking on PENDING document ---")
        # Add another pending document
        with self.app.app_context():
            pending_doc = Document(
                user_id=self.user_id,
                name='pending.pdf',
                file_path='mock/path/pending.pdf',
                file_type='pdf',
                size_bytes=1000,
                ocr_status='PENDING'
            )
            db.session.add(pending_doc)
            db.session.commit()
            pending_doc_id = pending_doc.id

        response = self.client.post(f'/api/documents/{pending_doc_id}/chunk', headers=self.auth_headers)
        data = json.loads(response.data.decode('utf-8'))
        print(f"Status: {response.status_code}")
        print(f"Response: {data}")
        self.assertEqual(response.status_code, 400)
        self.assertIn('error', data)

if __name__ == '__main__':
    unittest.main()
