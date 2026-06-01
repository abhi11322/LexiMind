import json
import unittest
from backend.app import create_app
from backend.models import db, User

class TestAuthWorkflow(unittest.TestCase):
    def setUp(self):
        # Configure app for testing
        self.app = create_app()
        self.app.config['TESTING'] = True
        # Use an in-memory SQLite database for testing, so we don't mess up development db
        self.app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        self.client = self.app.test_client()
        
        # Create all tables
        with self.app.app_context():
            db.create_all()

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()

    def test_complete_auth_flow(self):
        # Setup payload
        test_payload = {
            'email': 'testuser@leximind.ai',
            'password': 'SecurePassword123'
        }

        # 1. Test registration
        print("\n--- 1. Testing user registration ---")
        response = self.client.post(
            '/api/auth/signup',
            data=json.dumps(test_payload),
            content_type='application/json'
        )
        data = json.loads(response.data.decode('utf-8'))
        print(f"Status: {response.status_code}")
        print(f"Response: {data}")
        self.assertEqual(response.status_code, 201)
        self.assertIn('access_token', data)
        self.assertIn('user', data)
        self.assertEqual(data['user']['email'], test_payload['email'])

        # 2. Test duplicate registration (should fail)
        print("\n--- 2. Testing duplicate registration ---")
        response = self.client.post(
            '/api/auth/signup',
            data=json.dumps(test_payload),
            content_type='application/json'
        )
        data = json.loads(response.data.decode('utf-8'))
        print(f"Status: {response.status_code}")
        print(f"Response: {data}")
        self.assertEqual(response.status_code, 400)
        self.assertIn('error', data)

        # 3. Test login with correct credentials
        print("\n--- 3. Testing login with valid credentials ---")
        response = self.client.post(
            '/api/auth/login',
            data=json.dumps(test_payload),
            content_type='application/json'
        )
        data = json.loads(response.data.decode('utf-8'))
        print(f"Status: {response.status_code}")
        print(f"Response: {data}")
        self.assertEqual(response.status_code, 200)
        self.assertIn('access_token', data)
        access_token = data['access_token']

        # 4. Test login with incorrect credentials
        print("\n--- 4. Testing login with invalid password ---")
        bad_payload = test_payload.copy()
        bad_payload['password'] = 'WrongPassword'
        response = self.client.post(
            '/api/auth/login',
            data=json.dumps(bad_payload),
            content_type='application/json'
        )
        data = json.loads(response.data.decode('utf-8'))
        print(f"Status: {response.status_code}")
        print(f"Response: {data}")
        self.assertEqual(response.status_code, 401)
        self.assertIn('error', data)

        # 5. Test protected /me endpoint without token
        print("\n--- 5. Testing protected /me route without token ---")
        response = self.client.get('/api/auth/me')
        data = json.loads(response.data.decode('utf-8'))
        print(f"Status: {response.status_code}")
        print(f"Response: {data}")
        self.assertEqual(response.status_code, 401)

        # 6. Test protected /me endpoint with token
        print("\n--- 6. Testing protected /me route with valid token ---")
        response = self.client.get(
            '/api/auth/me',
            headers={'Authorization': f'Bearer {access_token}'}
        )
        data = json.loads(response.data.decode('utf-8'))
        print(f"Status: {response.status_code}")
        print(f"Response: {data}")
        self.assertEqual(response.status_code, 200)
        self.assertIn('user', data)
        self.assertEqual(data['user']['email'], test_payload['email'])

        # 7. Test missing fields validation
        print("\n--- 7. Testing missing validation ---")
        response = self.client.post(
            '/api/auth/signup',
            data=json.dumps({'email': 'no-password@leximind.ai'}),
            content_type='application/json'
        )
        data = json.loads(response.data.decode('utf-8'))
        print(f"Status: {response.status_code}")
        print(f"Response: {data}")
        self.assertEqual(response.status_code, 400)
        self.assertIn('missing', data)

if __name__ == '__main__':
    unittest.main()
