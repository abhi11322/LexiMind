from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

from backend.services.auth_service import AuthService
from backend.utils.decorators import validate_json

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/signup', methods=['POST'])
@validate_json(['email', 'password'])
def signup():
    """Register a new user."""
    data = request.get_json()
    email = data.get('email')
    password = data.get('password')

    try:
        result = AuthService.register_user(email, password)
        return jsonify(result), 201
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': f'Registration failed: {str(e)}'}), 500


@auth_bp.route('/login', methods=['POST'])
@validate_json(['email', 'password'])
def login():
    """Log in an existing user."""
    data = request.get_json()
    email = data.get('email')
    password = data.get('password')

    try:
        result = AuthService.authenticate_user(email, password)
        return jsonify(result), 200
    except ValueError as e:
        return jsonify({'error': str(e)}), 401
    except Exception as e:
        return jsonify({'error': f'Authentication failed: {str(e)}'}), 500


@auth_bp.route('/me', methods=['GET'])
@jwt_required()
def get_current_user():
    """Get the current authenticated user's details."""
    current_user_id = get_jwt_identity()
    user_json = AuthService.get_user_by_id(current_user_id)
    
    if not user_json:
        return jsonify({'error': 'User session not found'}), 404
        
    return jsonify({
        'user': user_json
    }), 200


@auth_bp.route('/logout', methods=['POST'])
@jwt_required()
def logout():
    """Placeholder endpoint for logout.
    
    Since we are using stateless JWTs, frontend clears the token.
    For production, token blocklisting would be implemented here.
    """
    return jsonify({'message': 'Logged out successfully'}), 200
