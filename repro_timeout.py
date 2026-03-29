
import unittest
import os
import json
import time
from app import app, db, User

class TimeoutReproTestCase(unittest.TestCase):
    def setUp(self):
        app.config['TESTING'] = True
        app.config['SECRET_KEY'] = 'test_secret'
        self.client = app.test_client()
        with app.app_context():
            db.drop_all()
            db.create_all()
            # Register test user
            from werkzeug.security import generate_password_hash
            hashed_pw = generate_password_hash('Password123!', method='pbkdf2:sha256')
            u = User(email='test@example.com', password=hashed_pw, recovery_key='RECOVERY123', is_verified=True)
            db.session.add(u)
            db.session.commit()

    def test_global_timeout_impact(self):
        # 1. Login as User A
        res = self.client.post('/login', json={'email': 'test@example.com', 'password': 'Password123!'})
        self.assertEqual(res.status_code, 200)
        
        # 2. Check if authorized
        res = self.client.get('/api/insights')
        self.assertEqual(res.status_code, 200)
        
        # 3. Change timeout to 1 second (simulating another user or just this user)
        # Note: In the app, it's minutes, but for repro we want it fast.
        # Actually the app uses timedelta(minutes=minutes).
        # We'll set it to 1 minute, but we can't wait that long in a test easily.
        # Let's just see if it changes app.config.
        
        res = self.client.post('/api/settings/timeout', json={'minutes': 1})
        self.assertEqual(res.status_code, 200)
        
        import datetime
        self.assertEqual(app.config['PERMANENT_SESSION_LIFETIME'], datetime.timedelta(minutes=1))
        
        print("Confirmed: PERMANENT_SESSION_LIFETIME changed globally to 1 minute.")

if __name__ == '__main__':
    unittest.main()
