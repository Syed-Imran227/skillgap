from flask import Blueprint, request, jsonify, current_app
from werkzeug.security import generate_password_hash, check_password_hash
import jwt
from datetime import datetime, timedelta
from functools import wraps
from bson import ObjectId
from models.user import User

user_routes = Blueprint('user_routes', __name__)

def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get('Authorization')
        if not token:
            return jsonify({'message': 'Token is missing'}), 401
        try:
            token = token.split(' ')[1]  # Remove 'Bearer ' prefix
            data = jwt.decode(token, current_app.config['SECRET_KEY'], algorithms=["HS256"])
            current_user = mongo.db.users.find_one({'_id': ObjectId(data['user_id'])})
            if not current_user:
                return jsonify({'message': 'Invalid token'}), 401
        except:
            return jsonify({'message': 'Invalid token'}), 401
        return f(current_user, *args, **kwargs)
    return decorated

@user_routes.route('/register', methods=['POST'])
def register():
    data = request.get_json()
    
    # Check if user already exists
    if mongo.db.users.find_one({'email': data['email'].lower()}):
        return jsonify({'message': 'Email already registered'}), 400
    
    # Create new user
    user = User(
        name=data['name'],
        email=data['email'],
        password=data['password'],
        department=data.get('department'),
        location=data.get('location')
    )
    
    # Insert user into database
    result = mongo.db.users.insert_one(user.to_dict())
    user._id = result.inserted_id
    
    return jsonify({
        'message': 'User registered successfully',
        'user': user.to_dict()
    }), 201

@user_routes.route('/login', methods=['POST'])
def login():
    data = request.get_json()
    user = mongo.db.users.find_one({'email': data['email'].lower()})
    
    if not user or not check_password_hash(user['password_hash'], data['password']):
        return jsonify({'message': 'Invalid email or password'}), 401
    
    # Generate token
    token = jwt.encode({
        'user_id': str(user['_id']),
        'exp': datetime.utcnow() + timedelta(days=1)
    }, current_app.config['SECRET_KEY'])
    
    return jsonify({
        'token': token,
        'user': User.from_dict(user).to_dict()
    })

@user_routes.route('/profile', methods=['GET'])
@token_required
def get_profile(current_user):
    return jsonify(User.from_dict(current_user).to_dict())

@user_routes.route('/profile', methods=['PUT'])
@token_required
def update_profile(current_user):
    data = request.get_json()
    user = User.from_dict(current_user)
    user.update(data)
    
    mongo.db.users.update_one(
        {'_id': user._id},
        {'$set': user.to_dict()}
    )
    
    return jsonify({
        'message': 'Profile updated successfully',
        'user': user.to_dict()
    }) 