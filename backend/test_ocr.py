import io
import json
import os
import unittest
from backend.app import create_app
from backend.models import db, User, Document, DocumentChunk

class TestOCRWorkflow(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.app.config['TESTING'] = True
        self.app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        
        self.test_upload_dir = os.path.join(os.path.abspath(os.path.dirname(__file__)), 'test_uploads_ocr')
        self.app.config['UPLOAD_FOLDER'] = self.test_upload_dir
        
        self.client = self.app.test_client()
        
        with self.app.app_context():
            db.create_all()
            
            self.test_user = User(email='ocr_tester@leximind.ai', password='SecurePassword123')
            db.session.add(self.test_user)
            db.session.commit()
            
            response = self.client.post(
                '/api/auth/login',
                data=json.dumps({'email': 'ocr_tester@leximind.ai', 'password': 'SecurePassword123'}),
                content_type='application/json'
            )
            data = json.loads(response.data.decode('utf-8'))
            self.token = data['access_token']
            self.auth_headers = {'Authorization': f'Bearer {self.token}'}

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()
            
        if os.path.exists(self.test_upload_dir):
            for file in os.listdir(self.test_upload_dir):
                os.remove(os.path.join(self.test_upload_dir, file))
            os.rmdir(self.test_upload_dir)

    def test_ocr_and_text_extraction(self):
        # 1. Upload a mock text document
        print("\n--- 1. Uploading test text document ---")
        mock_txt = io.BytesIO(b"Agreement details: This is page one. Specific clause data.")
        response = self.client.post(
            '/api/documents/upload',
            headers=self.auth_headers,
            data={'file': (mock_txt, 'agreement.txt')},
            content_type='multipart/form-data'
        )
        data = json.loads(response.data.decode('utf-8'))
        doc_id = data['document']['id']
        self.assertEqual(response.status_code, 201)

        # Verify initial OCR status is PENDING
        print("\n--- 2. Checking initial status (PENDING) ---")
        response = self.client.get(f'/api/documents/{doc_id}/ocr-status', headers=self.auth_headers)
        data = json.loads(response.data.decode('utf-8'))
        print(f"Response: {data}")
        self.assertEqual(data['ocr_status'], 'PENDING')

        # 3. Trigger extraction
        print("\n--- 3. Triggering extraction ---")
        response = self.client.post(f'/api/documents/{doc_id}/extract', headers=self.auth_headers)
        data = json.loads(response.data.decode('utf-8'))
        print(f"Status: {response.status_code}")
        print(f"Response: {data}")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(data['ocr_status'], 'COMPLETED')
        self.assertEqual(data['pages_count'], 1)

        # 4. Fetch extracted text
        print("\n--- 4. Fetching extracted text and pages ---")
        response = self.client.get(f'/api/documents/{doc_id}/text', headers=self.auth_headers)
        data = json.loads(response.data.decode('utf-8'))
        print(f"Status: {response.status_code}")
        print(f"Full Text: {data['full_text']}")
        print(f"Pages: {data['pages']}")
        self.assertEqual(response.status_code, 200)
        self.assertIn("Agreement details", data['full_text'])
        self.assertEqual(len(data['pages']), 1)
        self.assertEqual(data['pages'][0]['page_number'], 1)

        # 5. Test extraction failure (Delete physical file on disk first)
        print("\n--- 5. Testing error/failure status path ---")
        # Upload another document
        mock_pdf = io.BytesIO(b"Scanned block content")
        response = self.client.post(
            '/api/documents/upload',
            headers=self.auth_headers,
            data={'file': (mock_pdf, 'contract_scanned.pdf')},
            content_type='multipart/form-data'
        )
        data = json.loads(response.data.decode('utf-8'))
        doc_b_id = data['document']['id']
        
        # Change file_type in DB to an unsupported type to trigger ValueError
        with self.app.app_context():
            doc = db.session.get(Document, doc_b_id)
            doc.file_type = 'invalid_format'
            db.session.commit()

        # Call extract
        response = self.client.post(f'/api/documents/{doc_b_id}/extract', headers=self.auth_headers)
        data = json.loads(response.data.decode('utf-8'))
        print(f"Status: {response.status_code}")
        print(f"Response: {data}")
        self.assertEqual(response.status_code, 500)
        self.assertEqual(data['ocr_status'], 'FAILED')

        # Check status details endpoint returns errors
        response = self.client.get(f'/api/documents/{doc_b_id}/ocr-status', headers=self.auth_headers)
        data = json.loads(response.data.decode('utf-8'))
        print(f"OCR Status Check: {data}")
        self.assertEqual(data['ocr_status'], 'FAILED')
        self.assertIsNotNone(data['extraction_error'])

if __name__ == '__main__':
    unittest.main()
