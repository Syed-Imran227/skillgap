from flask import Blueprint, request, jsonify, current_app, make_response
from bson import ObjectId
from datetime import datetime
from functools import wraps
import jwt
from pymongo import MongoClient
from dotenv import load_dotenv
import os
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

load_dotenv()

# Initialize MongoDB connection
try:
    client = MongoClient(os.getenv('MONGODB_URI'))
    mongo = client.skillgap
    logger.info("Successfully connected to MongoDB")
except Exception as e:
    logger.error(f"Failed to connect to MongoDB: {str(e)}")
    raise

project_routes = Blueprint('project_routes', __name__)

def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get('Authorization')
        if not token:
            return make_response(jsonify({'message': 'Token is missing'}), 401)
        try:
            token = token.split(' ')[1]  # Remove 'Bearer ' prefix
            data = jwt.decode(token, current_app.config['SECRET_KEY'], algorithms=["HS256"])
            current_user = mongo.db.users.find_one({'_id': ObjectId(data['user_id'])})
            if not current_user:
                return make_response(jsonify({'message': 'Invalid token'}), 401)
        except Exception as e:
            return make_response(jsonify({'message': f'Invalid token: {str(e)}'}), 401)
        return f(current_user, *args, **kwargs)
    return decorated

@project_routes.route('/projects', methods=['GET'])
@token_required
def get_projects(current_user):
    try:
        # Get user role from session
        user_role = current_user.get('role')
        user_id = current_user.get('_id')
        
        if not user_id:
            return jsonify({'error': 'User not authenticated'}), 401
            
        # Convert user_id to ObjectId
        user_id = ObjectId(user_id)
        
        # Get projects based on user role
        if user_role == 'manager':
            # Managers can see all projects they created
            projects = list(mongo.db.projects.find({'created_by': user_id}))
        elif user_role == 'employee':
            # Employees can see all available projects
            projects = list(mongo.db.projects.find({'status': 'Available'}))
        else:
            # Admins can see all projects
            projects = list(mongo.db.projects.find())
            
        # Convert ObjectId to string for JSON serialization
        for project in projects:
            project['_id'] = str(project['_id'])
            project['created_by'] = str(project.get('created_by', ''))
            if 'team_members' in project:
                project['team_members'] = [str(member) for member in project['team_members']]
            # Ensure requiredSkills is always a list
            if 'requiredSkills' not in project:
                project['requiredSkills'] = []
            # Ensure status is set
            if 'status' not in project:
                project['status'] = 'open'
        
        return jsonify(projects)
        
    except Exception as e:
        logger.error(f"Error getting projects: {str(e)}")
        return jsonify({'error': 'Failed to fetch projects'}), 500

@project_routes.route('/projects', methods=['POST'])
@token_required
def create_project(current_user):
    try:
        data = request.get_json()
        
        # Validate required fields
        required_fields = ['name', 'description', 'requiredSkills', 'department']
        for field in required_fields:
            if field not in data:
                return jsonify({'message': f'Missing required field: {field}'}), 400
        
        # Get required skills as a list
        required_skills = [skill.strip() for skill in data['requiredSkills'].split(',') if skill.strip()]
        
        # Find matching employees based on skills and department
        matching_employees = list(mongo.db.users.find({
            '$and': [
                {'department': data['department']},
                {'skills': {'$in': required_skills}},
                {'role': {'$ne': 'manager'}}  # Exclude managers
            ]
        }))
        
        # Calculate skill match percentage for each employee
        for employee in matching_employees:
            matching_skills = set(employee['skills']) & set(required_skills)
            employee['skill_match_percentage'] = (len(matching_skills) / len(required_skills)) * 100
        
        # Sort employees by skill match percentage
        matching_employees.sort(key=lambda x: x['skill_match_percentage'], reverse=True)
        
        project = {
            'name': data['name'],
            'description': data['description'],
            'requiredSkills': required_skills,
            'department': data['department'],
            'location': data.get('location'),
            'duration': data.get('duration'),
            'start_date': data.get('start_date'),
            'end_date': data.get('end_date'),
            'status': 'open',
            'created_by': current_user['_id'],
            'created_at': datetime.utcnow(),
            'applications': [],
            'matching_employees': [{
                'user_id': str(emp['_id']),
                'name': emp['name'],
                'skill_match_percentage': emp['skill_match_percentage'],
                'matching_skills': list(set(emp['skills']) & set(required_skills))
            } for emp in matching_employees[:5]]  # Store top 5 matches
        }
        
        result = mongo.db.projects.insert_one(project)
        project['_id'] = str(result.inserted_id)
        
        return jsonify({
            'message': 'Project created successfully',
            'project': project,
            'matching_employees': [{
                'user_id': str(emp['_id']),
                'name': emp['name'],
                'skill_match_percentage': emp['skill_match_percentage'],
                'matching_skills': list(set(emp['skills']) & set(required_skills))
            } for emp in matching_employees]
        }), 201
    except Exception as e:
        logger.error(f"Error creating project: {str(e)}")
        return jsonify({'message': f'Error creating project: {str(e)}'}), 500

@project_routes.route('/projects/<project_id>', methods=['GET'])
@token_required
def get_project(current_user, project_id):
    try:
        if not ObjectId.is_valid(project_id):
            return make_response(jsonify({'message': 'Invalid project ID format'}), 400)
            
        project = mongo.db.projects.find_one({'_id': ObjectId(project_id)})
        if not project:
            return make_response(jsonify({'message': 'Project not found'}), 404)
        
        # Check if user has access to this project
        if current_user.get('role') not in ['admin', 'manager']:
            if project['department'] != current_user['department'] and \
               not any(skill in current_user.get('skills', []) for skill in project.get('requiredSkills', [])):
                return make_response(jsonify({'message': 'Access denied'}), 403)
        
        # Convert ObjectId to string for JSON serialization
        project['_id'] = str(project['_id'])
        if 'created_by' in project:
            project['created_by'] = str(project['created_by'])
        
        response = make_response(jsonify(project))
        response.headers['Content-Type'] = 'application/json'
        return response
    except Exception as e:
        logger.error(f"Error fetching project: {str(e)}")
        return make_response(jsonify({'message': f'Error fetching project: {str(e)}'}), 500)

@project_routes.route('/projects/<project_id>', methods=['PUT'])
@token_required
def update_project(current_user, project_id):
    data = request.get_json()
    
    project = mongo.db.projects.find_one({'_id': ObjectId(project_id)})
    if not project:
        return jsonify({'message': 'Project not found'}), 404
    
    if str(project['created_by']) != str(current_user['_id']):
        return jsonify({'message': 'Unauthorized'}), 403
    
    update_data = {}
    if 'name' in data:
        update_data['name'] = data['name']
    if 'description' in data:
        update_data['description'] = data['description']
    if 'requiredSkills' in data:
        update_data['requiredSkills'] = data['requiredSkills']
    if 'department' in data:
        update_data['department'] = data['department']
    if 'location' in data:
        update_data['location'] = data['location']
    if 'duration' in data:
        update_data['duration'] = data['duration']
    if 'start_date' in data:
        update_data['start_date'] = data['start_date']
    if 'end_date' in data:
        update_data['end_date'] = data['end_date']
    if 'status' in data:
        update_data['status'] = data['status']
    
    mongo.db.projects.update_one(
        {'_id': ObjectId(project_id)},
        {'$set': update_data}
    )
    
    updated_project = mongo.db.projects.find_one({'_id': ObjectId(project_id)})
    updated_project['_id'] = str(updated_project['_id'])
    
    return jsonify({
        'message': 'Project updated successfully',
        'project': updated_project
    })

@project_routes.route('/projects/<project_id>', methods=['DELETE'])
@token_required
def delete_project(current_user, project_id):
    project = mongo.db.projects.find_one({'_id': ObjectId(project_id)})
    if not project:
        return jsonify({'message': 'Project not found'}), 404
    
    if str(project['created_by']) != str(current_user['_id']):
        return jsonify({'message': 'Unauthorized'}), 403
    
    mongo.db.projects.delete_one({'_id': ObjectId(project_id)})
    return jsonify({'message': 'Project deleted successfully'})

@project_routes.route('/projects/<project_id>/apply', methods=['POST'])
@token_required
def apply_to_project(current_user, project_id):
    try:
        if not ObjectId.is_valid(project_id):
            return jsonify({'message': 'Invalid project ID format'}), 400
            
        project = mongo.db.projects.find_one({'_id': ObjectId(project_id)})
        if not project:
            return jsonify({'message': 'Project not found'}), 404
        
        if project['status'] != 'open':
            return jsonify({'message': 'Project is not open for applications'}), 400
        
        # Check if user has already applied
        if any(str(app['user_id']) == str(current_user['_id']) for app in project.get('applications', [])):
            return jsonify({'message': 'You have already applied to this project'}), 400
        
        application = {
            'user_id': current_user['_id'],
            'applied_at': datetime.utcnow(),
            'status': 'pending'
        }
        
        mongo.db.projects.update_one(
            {'_id': ObjectId(project_id)},
            {'$push': {'applications': application}}
        )
        
        return jsonify({'message': 'Application submitted successfully'})
    except Exception as e:
        return jsonify({'message': f'Error applying to project: {str(e)}'}), 500

@project_routes.route('/recommendations', methods=['GET'])
@token_required
def get_recommendations(current_user):
    # Get projects that match user's skills and department
    recommended_projects = list(mongo.db.projects.find({
        'department': current_user['department'],
        'requiredSkills': {'$in': current_user.get('skills', [])},
        'status': 'Open'
    }))
    
    for project in recommended_projects:
        project['_id'] = str(project['_id'])
        project['owner'] = str(project['owner'])
    
    return jsonify(recommended_projects)

@project_routes.route('/<project_id>/matches', methods=['GET'])
@token_required
def get_project_matches(current_user, project_id):
    try:
        if not ObjectId.is_valid(project_id):
            return jsonify({'message': 'Invalid project ID format'}), 400
            
        project = mongo.db.projects.find_one({'_id': ObjectId(project_id)})
        if not project:
            return jsonify({'message': 'Project not found'}), 404
        
        # Find matching employees based on skills and department
        matching_employees = list(mongo.db.users.find({
            '$and': [
                {'department': project['department']},
                {'skills': {'$in': project['requiredSkills']}},
                {'role': {'$ne': 'manager'}}  # Exclude managers
            ]
        }))
        
        # Calculate skill match percentage for each employee
        for employee in matching_employees:
            matching_skills = set(employee['skills']) & set(project['requiredSkills'])
            employee['skill_match_percentage'] = (len(matching_skills) / len(project['requiredSkills'])) * 100
            employee['matching_skills'] = list(matching_skills)
        
        # Sort employees by skill match percentage
        matching_employees.sort(key=lambda x: x['skill_match_percentage'], reverse=True)
        
        return jsonify({
            'matching_employees': [{
                'user_id': str(emp['_id']),
                'name': emp['name'],
                'skill_match_percentage': emp['skill_match_percentage'],
                'matching_skills': emp['matching_skills']
            } for emp in matching_employees]
        })
    except Exception as e:
        return jsonify({'message': f'Error fetching matches: {str(e)}'}), 500 