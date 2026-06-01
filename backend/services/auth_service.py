from flask_jwt_extended import create_access_token
from backend.models import db, User

class AuthService:
    """Service class for handling authentication business logic."""

    @staticmethod
    def register_user(email, password):
        """Registers a new user in the system.
        
        Args:
            email (str): The email address of the user.
            password (str): The plain-text password.
            
        Returns:
            dict: Containing message, access_token, and serialized user info.
            
        Raises:
            ValueError: If email is already registered.
        """
        email = email.strip().lower()
        
        # Check if user already exists
        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            raise ValueError('Email already registered')

        new_user = User(email=email, password=password)
        
        try:
            db.session.add(new_user)
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            raise RuntimeError(f'Database registration failure: {str(e)}')

        access_token = create_access_token(identity=new_user.id)
        return {
            'message': 'User registered successfully',
            'access_token': access_token,
            'user': new_user.to_json()
        }

    @staticmethod
    def authenticate_user(email, password):
        """Authenticates a user and generates a JWT.
        
        Args:
            email (str): The email address of the user.
            password (str): The plain-text password.
            
        Returns:
            dict: Containing message, access_token, and serialized user info.
            
        Raises:
            ValueError: If credentials are invalid.
        """
        email = email.strip().lower()
        user = User.query.filter_by(email=email).first()

        if not user or not user.check_password(password):
            raise ValueError('Invalid email or password')

        access_token = create_access_token(identity=user.id)
        return {
            'message': 'Login successful',
            'access_token': access_token,
            'user': user.to_json()
        }

    @staticmethod
    def get_user_by_id(user_id):
        """Resolves a user profile by ID.
        
        Args:
            user_id (str): The user's unique ID.
            
        Returns:
            dict: Serialized user details, or None if user doesn't exist.
        """
        user = db.session.get(User, user_id)
        return user.to_json() if user else None
