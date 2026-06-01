import io
import json
import os
import unittest
from backend.app import create_app
from backend.models import db, User, Document

class TestDocumentWorkflow(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.app.config['TESTING'] = True
        self.app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        
        # Override upload folder for test isolated run
        self.test_upload_dir = os.path.join(os.path.abspath(os.path.dirname(__file__)), 'test_uploads')
        self.app.config['UPLOAD_FOLDER'] = self.test_upload_dir
        
        self.client = self.app.test_client()
        
        with self.app.app_context():
            db.create_all()
            
            # Setup a default test user
            self.test_user = User(email='uploader@leximind.ai', password='SecurePassword123')
            db.session.add(self.test_user)
            db.session.commit()
            
            # Authenticate test user and store access token
            response = self.client.post(
                '/api/auth/login',
                data=json.dumps({'email': 'uploader@leximind.ai', 'password': 'SecurePassword123'}),
                content_type='application/json'
            )
            data = json.loads(response.data.decode('utf-8'))
            self.token = data['access_token']
            self.auth_headers = {'Authorization': f'Bearer {self.token}'}

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()
            
        # Clean up test upload files/directory
        if os.path.exists(self.test_upload_dir):
            for file in os.listdir(self.test_upload_dir):
                os.remove(os.path.join(self.test_upload_dir, file))
            os.rmdir(self.test_upload_dir)

    def test_complete_upload_flow(self):
        # Create a mock PDF file in memory
        mock_pdf = io.BytesIO(b"%PDF-1.4 Mock PDF Content")
        mock_pdf_name = 'sample_contract.pdf'

        # 1. Test authorized upload
        print("\n--- 1. Testing authorized file upload (PDF) ---")
        response = self.client.post(
            '/api/documents/upload',
            headers=self.auth_headers,
            data={'file': (mock_pdf, mock_pdf_name)},
            content_type='multipart/form-data'
        )
        data = json.loads(response.data.decode('utf-8'))
        print(f"Status: {response.status_code}")
        print(f"Response: {data}")
        self.assertEqual(response.status_code, 201)
        self.assertIn('document', data)
        doc_id = data['document']['id']
        self.assertEqual(data['document']['name'], mock_pdf_name)
        self.assertEqual(data['document']['file_type'], 'pdf')
        
        # Verify file exists on disk by query from database context
        with self.app.app_context():
            db_doc = db.session.get(Document, doc_id)
            saved_path = db_doc.file_path
        self.assertTrue(os.path.exists(saved_path))

        # 2. Test list user documents
        print("\n--- 2. Testing list documents ---")
        response = self.client.get('/api/documents', headers=self.auth_headers)
        data = json.loads(response.data.decode('utf-8'))
        print(f"Status: {response.status_code}")
        print(f"Response (Count): {len(data)}")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]['id'], doc_id)

        # 3. Test fetch metadata
        print("\n--- 3. Testing fetch document metadata ---")
        response = self.client.get(f'/api/documents/{doc_id}', headers=self.auth_headers)
        data = json.loads(response.data.decode('utf-8'))
        print(f"Status: {response.status_code}")
        print(f"Response: {data}")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(data['id'], doc_id)

        # 4. Test uploading unsupported file (should fail)
        print("\n--- 4. Testing upload validation for unsupported extension ---")
        mock_exe = io.BytesIO(b"binary content")
        response = self.client.post(
            '/api/documents/upload',
            headers=self.auth_headers,
            data={'file': (mock_exe, 'exploit.exe')},
            content_type='multipart/form-data'
        )
        data = json.loads(response.data.decode('utf-8'))
        print(f"Status: {response.status_code}")
        print(f"Response: {data}")
        self.assertEqual(response.status_code, 400)
        self.assertIn('error', data)

        # 5. Test delete document workflow
        print("\n--- 5. Testing document delete workflow ---")
        response = self.client.delete(f'/api/documents/{doc_id}', headers=self.auth_headers)
        data = json.loads(response.data.decode('utf-8'))
        print(f"Status: {response.status_code}")
        print(f"Response: {data}")
        self.assertEqual(response.status_code, 200)

        # Verify file is deleted on disk
        self.assertFalse(os.path.exists(saved_path))
        
        # Verify db record is deleted
        response = self.client.get(f'/api/documents/{doc_id}', headers=self.auth_headers)
        self.assertEqual(response.status_code, 404)

if __name__ == '__main__':
    unittest.main()
