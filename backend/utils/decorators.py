from functools import wraps
from flask import request, jsonify

def validate_json(required_fields):
    """Decorator to validate that the request has a JSON body containing required fields.
    
    Args:
        required_fields (list): List of strings representing fields that must exist in the JSON.
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not request.is_json:
                return jsonify({'error': 'Content-Type must be application/json'}), 415
                
            data = request.get_json() or {}
            missing_fields = [field for field in required_fields if field not in data or data.get(field) is None]
            
            if missing_fields:
                return jsonify({
                    'error': 'Missing required fields',
                    'missing': missing_fields
                }), 400
                
            return f(*args, **kwargs)
        return decorated_function
    return decorator
