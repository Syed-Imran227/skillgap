from flask import Flask, render_template, request, jsonify, redirect, url_for, flash, session, send_from_directory, make_response
from flask_cors import CORS
from flask_pymongo import PyMongo
from dotenv import load_dotenv
from werkzeug.security import generate_password_hash, check_password_hash
from bson import ObjectId
import os
import logging
from datetime import datetime
from flask_wtf.csrf import CSRFProtect, generate_csrf
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField
from wtforms.validators import DataRequired, Email
import re

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

# Initialize Flask app
app = Flask(__name__)

# Configure app
app.config["MONGO_URI"] = os.getenv("MONGODB_URI", "mongodb://localhost:27017/skillgap")
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "your-secret-key-here")
app.config["WTF_CSRF_SECRET_KEY"] = os.getenv("WTF_CSRF_SECRET_KEY", "csrf-secret-key")
app.config['WTF_CSRF_ENABLED'] = True
app.config['WTF_CSRF_CHECK_DEFAULT'] = True

# Initialize CSRF protection
csrf = CSRFProtect(app)

# Add CSRF token to all responses
@app.after_request
def add_csrf_token(response):
    response.headers['X-CSRF-Token'] = generate_csrf()
    return response

# Configure CORS with specific settings
CORS(app, resources={
    r"/*": {
        "origins": ["http://localhost:3000", "http://localhost:5000", "http://127.0.0.1:5000"],
        "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        "allow_headers": ["Content-Type", "X-CSRF-TOKEN", "Authorization"],
        "expose_headers": ["Content-Type", "X-CSRF-TOKEN"],
        "supports_credentials": True
    }
})

# Add response headers middleware
@app.after_request
def after_request(response):
    origin = request.headers.get('Origin')
    if origin in ["http://localhost:3000", "http://localhost:5000", "http://127.0.0.1:5000"]:
        response.headers['Access-Control-Allow-Origin'] = origin
    response.headers['Access-Control-Allow-Headers'] = 'Content-Type,X-CSRF-TOKEN'
    response.headers['Access-Control-Allow-Methods'] = 'GET,PUT,POST,DELETE,OPTIONS'
    response.headers['Access-Control-Allow-Credentials'] = 'true'
    return response

# Serve favicon.ico
@app.route('/favicon.ico')
def favicon():
    try:
        return send_from_directory(os.path.join(app.root_path, 'static'),
                                 'favicon.ico', mimetype='image/vnd.microsoft.icon')
    except:
        # Return a 204 No Content response if favicon is not found
        return '', 204

# Initialize MongoDB with error handling
try:
    mongo = PyMongo(app)
    # Test the connection
    mongo.db.command('ping')
    logger.info("Successfully connected to MongoDB")

    # Create indexes for users collection
    mongo.db.users.create_index('email', unique=True)
    mongo.db.users.create_index([('department', 1), ('role', 1)])
    mongo.db.users.create_index('skills')

    # Create indexes for projects collection
    mongo.db.projects.create_index([('department', 1), ('status', 1)])
    mongo.db.projects.create_index('requiredSkills')
    mongo.db.projects.create_index([('start_date', 1), ('end_date', 1)])
    mongo.db.projects.create_index('created_by')
    mongo.db.projects.create_index('team_members')

    logger.info("MongoDB indexes created successfully")
except Exception as e:
    logger.error(f"Failed to connect to MongoDB or create indexes: {e}")
    # Create a dummy mongo object to prevent errors
    class DummyMongo:
        def __init__(self):
            self.db = None
        def __getattr__(self, name):
            return self
    mongo = DummyMongo()

# Import routes
from routes.user_routes import user_routes
from routes.project_routes import project_routes

# Register blueprints
app.register_blueprint(user_routes, url_prefix='/api/users')
app.register_blueprint(project_routes, url_prefix='/api')

def create_test_user():
    try:
        # Check if test user exists
        test_user = mongo.db.users.find_one({'email': 'test@example.com'})
        if not test_user:
            user_data = {
                'name': 'Test User',
                'email': 'test@example.com',
                'password': generate_password_hash('password123'),
                'department': 'Engineering',
                'role': 'admin',
                'location': 'New York',
                'availability': 'Full-time',
                'skills': ['Python', 'React', 'MongoDB'],
                'certifications': ['AWS Certified', 'Google Cloud'],
                'bio': 'Test user for development',
                'currentProjects': []
            }
            mongo.db.users.insert_one(user_data)
            logger.info("Test user created successfully!")
    except Exception as e:
        logger.error(f"Failed to create test user: {e}")

# Create test user on startup
create_test_user()

# Routes
@app.route('/')
def index():
    return render_template('index.html')

class LoginForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired()])

class RegistrationForm(FlaskForm):
    name = StringField('Name', validators=[DataRequired()])
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired()])
    department = StringField('Department', validators=[DataRequired()])
    role = StringField('Role', validators=[DataRequired()])
    location = StringField('Location', validators=[DataRequired()])
    availability = StringField('Availability', validators=[DataRequired()])
    skills = StringField('Skills')
    certifications = StringField('Certifications')
    bio = StringField('Bio')

class ProfileForm(FlaskForm):
    name = StringField('Name', validators=[DataRequired()])
    department = StringField('Department', validators=[DataRequired()])
    location = StringField('Location', validators=[DataRequired()])
    availability = StringField('Availability', validators=[DataRequired()])
    skills = StringField('Skills')
    certifications = StringField('Certifications')
    bio = StringField('Bio')

class EditUserForm(FlaskForm):
    name = StringField('Name', validators=[DataRequired()])
    department = StringField('Department', validators=[DataRequired()])
    role = StringField('Role', validators=[DataRequired()])
    location = StringField('Location', validators=[DataRequired()])
    availability = StringField('Availability', validators=[DataRequired()])
    skills = StringField('Skills')
    certifications = StringField('Certifications')
    bio = StringField('Bio')

class ProjectForm(FlaskForm):
    name = StringField('Name', validators=[DataRequired()])
    description = StringField('Description', validators=[DataRequired()])
    department = StringField('Department', validators=[DataRequired()])
    start_date = StringField('Start Date', validators=[DataRequired()])
    end_date = StringField('End Date', validators=[DataRequired()])
    status = StringField('Status', validators=[DataRequired()])
    requiredSkills = StringField('Required Skills')

class EditProjectForm(FlaskForm):
    name = StringField('Name', validators=[DataRequired()])
    description = StringField('Description', validators=[DataRequired()])
    department = StringField('Department', validators=[DataRequired()])
    start_date = StringField('Start Date', validators=[DataRequired()])
    end_date = StringField('End Date', validators=[DataRequired()])
    status = StringField('Status', validators=[DataRequired()])
    requiredSkills = StringField('Required Skills')

@app.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    if request.method == 'POST':
        if form.validate_on_submit():
            email = form.email.data
            password = form.password.data
            
            try:
                # Find user by email
                user = mongo.db.users.find_one({'email': email})
                
                if user and check_password_hash(user['password'], password):
                    # Convert ObjectId to string for session
                    session['user_id'] = str(user['_id'])
                    session['user_role'] = user.get('role', 'employee')
                    flash('Login successful!', 'success')
                    return redirect(url_for('dashboard'))
                
                flash('Invalid email or password', 'error')
            except Exception as e:
                logger.error(f"Login error: {e}")
                flash('An error occurred during login. Please try again.', 'error')
    
    return render_template('login.html', form=form)

@app.route('/register', methods=['GET', 'POST'])
def register():
    form = RegistrationForm()
    if request.method == 'POST':
        if form.validate_on_submit():
            try:
                # Get form data
                user_data = {
                    'name': form.name.data,
                    'email': form.email.data,
                    'password': generate_password_hash(form.password.data),
                    'department': form.department.data,
                    'role': form.role.data,
                    'location': form.location.data,
                    'availability': form.availability.data,
                    'skills': [skill.strip() for skill in form.skills.data.split(',') if skill.strip()],
                    'certifications': [cert.strip() for cert in form.certifications.data.split(',') if cert.strip()],
                    'bio': form.bio.data,
                    'currentProjects': []
                }
                
                # Check if email already exists
                if mongo.db.users.find_one({'email': user_data['email']}):
                    flash('Email already registered', 'error')
                    return redirect(url_for('register'))
                
                # Insert new user
                mongo.db.users.insert_one(user_data)
                flash('Registration successful! Please login.', 'success')
                return redirect(url_for('login'))
            except Exception as e:
                logger.error(f"Registration error: {e}")
                flash('An error occurred during registration. Please try again.', 'error')
    
    return render_template('register.html', form=form)

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out successfully.', 'success')
    return redirect(url_for('index'))

@app.route('/profile', methods=['GET', 'POST'])
def profile():
    if 'user_id' not in session:
        flash('Please login to access your profile', 'error')
        return redirect(url_for('login'))
    
    try:
        # Fetch user data from MongoDB
        user_id = session.get('user_id')
        if not ObjectId.is_valid(user_id):
            session.clear()
            flash('Invalid user session. Please login again.', 'error')
            return redirect(url_for('login'))
            
        user = mongo.db.users.find_one({'_id': ObjectId(user_id)})
        if not user:
            session.clear()
            flash('User not found. Please login again.', 'error')
            return redirect(url_for('login'))
        
        # Convert ObjectId to string
        user['_id'] = str(user['_id'])
        
        # Ensure all required fields exist
        user.setdefault('skills', [])
        user.setdefault('certifications', [])
        user.setdefault('current_projects', [])
        user.setdefault('bio', '')
        user.setdefault('availability', 'Full-time')
        
        form = ProfileForm()
        if request.method == 'POST' and form.validate_on_submit():
            try:
                # Handle skills input
                if isinstance(form.skills.data, str):
                    skills = [skill.strip() for skill in form.skills.data.split(',') if skill.strip()]
                else:
                    skills = form.skills.data if isinstance(form.skills.data, list) else []
                
                # Handle certifications input
                if isinstance(form.certifications.data, str):
                    certifications = [cert.strip() for cert in form.certifications.data.split(',') if cert.strip()]
                else:
                    certifications = form.certifications.data if isinstance(form.certifications.data, list) else []
                
                # Get form data with safe defaults
                updates = {
                    'name': form.name.data.strip() if form.name.data else '',
                    'department': form.department.data.strip() if form.department.data else '',
                    'location': form.location.data.strip() if form.location.data else '',
                    'availability': form.availability.data.strip() if form.availability.data else 'Full-time',
                    'skills': skills,
                    'certifications': certifications,
                    'bio': form.bio.data.strip() if form.bio.data else ''
                }
                
                # Update user in database
                result = mongo.db.users.update_one(
                    {'_id': ObjectId(user_id)},
                    {'$set': updates}
                )
                
                if result.modified_count > 0:
                    flash('Profile updated successfully!', 'success')
                    # Refresh user data
                    user = mongo.db.users.find_one({'_id': ObjectId(user_id)})
                    user['_id'] = str(user['_id'])
                else:
                    flash('No changes were made to your profile.', 'info')
                
                return redirect(url_for('profile'))
            except Exception as e:
                logger.error(f"Profile update error: {str(e)}")
                flash('An error occurred while updating your profile. Please try again.', 'error')
        
        # Pre-populate form with user data
        if request.method == 'GET':
            form.name.data = user.get('name', '')
            form.department.data = user.get('department', '')
            form.location.data = user.get('location', '')
            form.availability.data = user.get('availability', '')
            form.skills.data = ', '.join(user.get('skills', []))
            form.certifications.data = ', '.join(user.get('certifications', []))
            form.bio.data = user.get('bio', '')
        
        return render_template('profile.html', user=user, form=form)
    except Exception as e:
        logger.error(f"Profile error: {str(e)}")
        flash('An error occurred while loading your profile. Please try again.', 'error')
        return redirect(url_for('dashboard'))

@app.route('/manager')
def manager():
    if 'user_id' not in session or session['user_role'] not in ['manager', 'admin']:
        flash('Access denied', 'error')
        return redirect(url_for('dashboard'))
    
    try:
        # Fetch all users for managers/admins
        users = list(mongo.db.users.find())
        for user in users:
            user['_id'] = str(user['_id'])
        
        # Fetch all projects
        projects = list(mongo.db.projects.find())
        for project in projects:
            project['_id'] = str(project['_id'])
            # Format dates for display
            if 'start_date' in project:
                project['start_date'] = project['start_date'].split('T')[0] if 'T' in project['start_date'] else project['start_date']
            if 'end_date' in project:
                project['end_date'] = project['end_date'].split('T')[0] if 'T' in project['end_date'] else project['end_date']
        
        return render_template('manager.html', users=users, projects=projects)
    except Exception as e:
        logger.error(f"Manager view error: {e}")
        flash('An error occurred while loading the manager view.', 'error')
        return redirect(url_for('dashboard'))

@app.route('/profile/<user_id>')
def view_user_profile(user_id):
    if 'user_id' not in session or session['user_role'] not in ['manager', 'admin']:
        flash('Access denied', 'error')
        return redirect(url_for('dashboard'))
    
    try:
        # Validate user_id format
        if not ObjectId.is_valid(user_id):
            flash('Invalid user ID format', 'error')
            return redirect(url_for('manager'))
            
        # Fetch user data from MongoDB
        user = mongo.db.users.find_one({'_id': ObjectId(user_id)})
        if not user:
            flash('User not found', 'error')
            return redirect(url_for('manager'))
        
        # Convert ObjectId to string and ensure all fields exist
        user['_id'] = str(user['_id'])
        user.setdefault('skills', [])
        user.setdefault('certifications', [])
        user.setdefault('current_projects', [])
        user.setdefault('bio', '')
        user.setdefault('availability', 'Full-time')
        user.setdefault('role', 'user')
        user.setdefault('department', '')
        user.setdefault('location', '')
        
        # Get user's projects
        user_projects = []
        if user.get('current_projects'):
            project_ids = [ObjectId(pid) if isinstance(pid, str) else pid 
                          for pid in user['current_projects']]
            user_projects = list(mongo.db.projects.find({'_id': {'$in': project_ids}}))
            
            # Convert ObjectIds to strings in projects
            for project in user_projects:
                project['_id'] = str(project['_id'])
                if 'created_by' in project:
                    project['created_by'] = str(project['created_by'])
                project.setdefault('requiredSkills', [])
                project.setdefault('status', 'open')
        
        # Get available projects that match user's skills
        available_projects = list(mongo.db.projects.find({'status': 'open'}))
        recommendations = []
        user_skills = set(user.get('skills', []))
        
        # Calculate skill matches for available projects
        for project in available_projects:
            project['_id'] = str(project['_id'])
            if 'created_by' in project:
                project['created_by'] = str(project['created_by'])
            
            # Ensure project has required fields
            project.setdefault('requiredSkills', [])
            project.setdefault('department', '')
            project.setdefault('status', 'open')
            
            # Calculate skill match
            required_skills = set(project.get('requiredSkills', []))
            if required_skills:  # Only calculate if project has required skills
                matching_skills = user_skills.intersection(required_skills)
                if matching_skills:
                    match_percentage = (len(matching_skills) / len(required_skills)) * 100
                    if match_percentage >= 50:  # Only show projects with >50% match
                        recommendations.append({
                            'project': project,
                            'matching_skills': list(matching_skills),
                            'match_percentage': round(match_percentage, 1)
                        })
        
        # Sort recommendations by match percentage
        recommendations.sort(key=lambda x: x['match_percentage'], reverse=True)
        
        # Get team members for collaboration suggestions
        team_members = []
        if user.get('current_projects'):
            # Get users who share projects with the current user
            team_members = list(mongo.db.users.find({
                '_id': {'$ne': ObjectId(user_id)},
                'current_projects': {'$in': user.get('current_projects', [])}
            }))
            
            # Convert ObjectIds and ensure fields exist
            for member in team_members:
                member['_id'] = str(member['_id'])
                member.setdefault('skills', [])
                member.setdefault('department', '')
                member.setdefault('role', 'user')
        
        return render_template('user_profile.html', 
                               user=user,
                               current_projects=user_projects,
                               recommendations=recommendations[:5],  # Show top 5
                               team_members=team_members)
    except Exception as e:
        logger.error(f"View user profile error: {e}")
        flash('An error occurred while loading the user profile.', 'error')
        return redirect(url_for('manager'))

@app.route('/profile/<user_id>/edit', methods=['GET', 'POST'])
def edit_user_profile(user_id):
    if 'user_id' not in session or session['user_role'] not in ['manager', 'admin']:
        flash('Access denied', 'error')
        return redirect(url_for('dashboard'))
    
    try:
        # Fetch user data from MongoDB
        user = mongo.db.users.find_one({'_id': ObjectId(user_id)})
        if not user:
            flash('User not found', 'error')
            return redirect(url_for('manager'))
        
        form = EditUserForm()
        if request.method == 'POST':
            if form.validate_on_submit():
                updates = {
                    'name': form.name.data,
                    'department': form.department.data,
                    'role': form.role.data,
                    'location': form.location.data,
                    'availability': form.availability.data,
                    'skills': [skill.strip() for skill in form.skills.data.split(',') if skill.strip()],
                    'certifications': [cert.strip() for cert in form.certifications.data.split(',') if cert.strip()],
                    'bio': form.bio.data
                }
                
                mongo.db.users.update_one(
                    {'_id': ObjectId(user_id)},
                    {'$set': updates}
                )
                flash('User profile updated successfully!', 'success')
                return redirect(url_for('view_user_profile', user_id=user_id))
        else:
            # Pre-populate form with user data
            form.name.data = user.get('name', '')
            form.department.data = user.get('department', '')
            form.role.data = user.get('role', '')
            form.location.data = user.get('location', '')
            form.availability.data = user.get('availability', '')
            form.skills.data = ', '.join(user.get('skills', []))
            form.certifications.data = ', '.join(user.get('certifications', []))
            form.bio.data = user.get('bio', '')
        
        return render_template('edit_user.html', user=user, form=form)
    except Exception as e:
        logger.error(f"Edit user profile error: {e}")
        flash('An error occurred while loading the user profile.', 'error')
        return redirect(url_for('manager'))

@app.route('/project/create', methods=['GET', 'POST'])
def create_project():
    if 'user_id' not in session or session['user_role'] not in ['manager', 'admin']:
        flash('Access denied', 'error')
        return redirect(url_for('dashboard'))
    
    try:
        form = ProjectForm()
        if request.method == 'POST':
            if form.validate_on_submit():
                project_data = {
                    'name': form.name.data,
                    'description': form.description.data,
                    'department': form.department.data,
                    'start_date': form.start_date.data,
                    'end_date': form.end_date.data,
                    'status': form.status.data,
                    'created_by': ObjectId(session['user_id']),
                    'requiredSkills': [skill.strip() for skill in form.requiredSkills.data.split(',') if skill.strip()],
                    'team_members': [],
                    'created_at': datetime.utcnow(),
                    'updated_at': datetime.utcnow()
                }
                
                # Insert new project
                result = mongo.db.projects.insert_one(project_data)
                
                if result.inserted_id:
                    flash('Project created successfully!', 'success')
                    return redirect(url_for('manager'))
                else:
                    flash('Failed to create project', 'error')
        
        return render_template('create_project.html', form=form)
    except Exception as e:
        logger.error(f"Create project error: {e}")
        flash('An error occurred while creating the project.', 'error')
        return redirect(url_for('manager'))

@app.route('/project/<project_id>/edit', methods=['GET', 'POST'])
def edit_project(project_id):
    if 'user_id' not in session or session['user_role'] not in ['manager', 'admin']:
        flash('Access denied', 'error')
        return redirect(url_for('dashboard'))
    
    try:
        project = mongo.db.projects.find_one({'_id': ObjectId(project_id)})
        if not project:
            flash('Project not found', 'error')
            return redirect(url_for('manager'))
        
        form = EditProjectForm()
        if request.method == 'POST':
            if form.validate_on_submit():
                update_data = {
                    'name': form.name.data,
                    'description': form.description.data,
                    'department': form.department.data,
                    'start_date': form.start_date.data,
                    'end_date': form.end_date.data,
                    'status': form.status.data,
                    'requiredSkills': [skill.strip() for skill in form.requiredSkills.data.split(',') if skill.strip()],
                    'updated_at': datetime.utcnow()
                }
                
                # Update project
                mongo.db.projects.update_one(
                    {'_id': ObjectId(project_id)},
                    {'$set': update_data}
                )
                
                flash('Project updated successfully!', 'success')
                return redirect(url_for('manager'))
        else:
            # Pre-populate form with project data
            form.name.data = project.get('name', '')
            form.description.data = project.get('description', '')
            form.department.data = project.get('department', '')
            form.start_date.data = project.get('start_date', '')
            form.end_date.data = project.get('end_date', '')
            form.status.data = project.get('status', '')
            form.requiredSkills.data = ', '.join(project.get('requiredSkills', []))
        
        return render_template('edit_project.html', project=project, form=form)
    except Exception as e:
        logger.error(f"Edit project error: {e}")
        flash('An error occurred while editing the project.', 'error')
        return redirect(url_for('manager'))

@app.route('/project/<project_id>')
def view_project(project_id):
    if 'user_id' not in session:
        flash('Please login to view project details', 'error')
        return redirect(url_for('login'))
    
    try:
        project = mongo.db.projects.find_one({'_id': ObjectId(project_id)})
        if not project:
            flash('Project not found', 'error')
            return redirect(url_for('dashboard'))
        
        # Convert ObjectId to string for template
        project['_id'] = str(project['_id'])
        if 'created_by' in project:
            project['created_by'] = str(project['created_by'])
        
        # Ensure requiredSkills is always a list
        if 'requiredSkills' not in project:
            project['requiredSkills'] = []
        
        # Get project manager details
        if 'manager_id' in project:
            try:
                manager = mongo.db.users.find_one({'_id': ObjectId(project['manager_id'])})
                if manager:
                    project['manager'] = {
                        'id': str(manager['_id']),
                        'name': manager.get('name'),
                        'email': manager.get('email'),
                        'department': manager.get('department')
                    }
            except Exception as e:
                logger.error(f"Error fetching manager details: {e}")
                project['manager'] = None
        
        # Get team members details
        team_members = []
        if 'team_members' in project and isinstance(project['team_members'], list):
            for member_id in project['team_members']:
                try:
                    member = mongo.db.users.find_one({'_id': ObjectId(member_id)})
                    if member:
                        team_members.append({
                            'id': str(member['_id']),
                            'name': member.get('name'),
                            'email': member.get('email'),
                            'skills': member.get('skills', []),
                            'department': member.get('department'),
                            'role': member.get('role')
                        })
                except Exception as e:
                    logger.error(f"Error fetching team member details for {member_id}: {e}")
                    continue
        
        project['team_members'] = team_members
        
        # Get matching employees (only for managers and admins)
        matching_employees = []
        if session['user_role'] in ['manager', 'admin'] and project.get('requiredSkills'):
            # Get all users with skills
            all_users = list(mongo.db.users.find({'skills': {'$exists': True}}))
            
            for user in all_users:
                # Skip users who are already team members
                if any(member.get('id') == str(user['_id']) for member in team_members):
                    continue
                    
                # Skip if user has no skills
                if not user.get('skills'):
                    continue
                    
                # Calculate skill match
                user_skills = set(skill.lower() for skill in user.get('skills', []))
                required_skills = set(skill.lower() for skill in project.get('requiredSkills', []))
                
                if required_skills:  # Avoid division by zero
                    matching_skills = user_skills.intersection(required_skills)
                    match_percentage = (len(matching_skills) / len(required_skills)) * 100
                    
                    # Only include users with at least 50% skill match
                    if match_percentage >= 50:
                        # Get original case of matching skills
                        original_matching_skills = [
                            skill for skill in user.get('skills', [])
                            if skill.lower() in matching_skills
                        ]
                        
                        matching_employees.append({
                            'id': str(user['_id']),
                            'name': user.get('name', ''),
                            'email': user.get('email', ''),
                            'department': user.get('department', ''),
                            'role': user.get('role', 'user'),
                            'availability': user.get('availability', 'Unknown'),
                            'matching_skills': original_matching_skills,
                            'match_percentage': round(match_percentage, 1)
                        })
            
            # Sort by match percentage (highest first)
            matching_employees.sort(key=lambda x: x['match_percentage'], reverse=True)
        
        return render_template('view_project.html', project=project, matching_employees=matching_employees)
    except Exception as e:
        logger.error(f"View project error: {e}")
        flash('An error occurred while loading the project.', 'error')
        return redirect(url_for('dashboard'))

@app.route('/api/projects/filter')
def filter_projects():
    try:
        # Get filter parameters from request
        department = request.args.get('department')
        status = request.args.get('status')
        skills = request.args.get('skills')
        
        # Build query based on filters
        query = {}
        if department:
            query['department'] = department
        if status:
            query['status'] = status
        if skills:
            # Split skills by comma and create a case-insensitive regex pattern
            skills_list = [skill.strip() for skill in skills.split(',')]
            query['requiredSkills'] = {
                '$in': [re.compile(f'^{skill}$', re.IGNORECASE) for skill in skills_list]
            }
        
        # Fetch filtered projects
        projects = list(mongo.db.projects.find(query))
        
        # Convert ObjectId to string for JSON serialization
        for project in projects:
            project['_id'] = str(project['_id'])
            project['start_date'] = project['start_date'].isoformat()
            project['end_date'] = project['end_date'].isoformat()
        
        return jsonify({
            'success': True,
            'projects': projects
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/projects/<project_id>/matching-employees')
def get_matching_employees(project_id):
    try:
        # Get project details
        project = mongo.db.projects.find_one({'_id': ObjectId(project_id)})
        if not project:
            return jsonify({
                'success': False,
                'error': 'Project not found'
            }), 404
        
        # Get all employees with skills
        employees = list(mongo.db.users.find({
            'skills': {'$exists': True}
        }))
        
        # Calculate matching employees
        matching_employees = []
        for employee in employees:
            # Skip if employee has no skills or project has no required skills
            if not employee.get('skills') or not project.get('requiredSkills'):
                continue
                
            # Convert skills to lowercase for case-insensitive comparison
            employee_skills = [skill.lower() for skill in employee['skills']]
            required_skills = [skill.lower() for skill in project['requiredSkills']]
            
            # Calculate skill match percentage
            matching_skills = set(employee_skills) & set(required_skills)
            if required_skills:  # Avoid division by zero
                match_percentage = (len(matching_skills) / len(required_skills)) * 100
            else:
                match_percentage = 0
            
            # Only include employees with at least 50% skill match
            if match_percentage >= 50:
                # Get the original case of matching skills from employee's skills
                original_matching_skills = [
                    skill for skill in employee['skills']
                    if skill.lower() in matching_skills
                ]
                
                matching_employees.append({
                    'name': employee['name'],
                    'department': employee['department'],
                    'role': employee.get('role', 'employee'),
                    'availability': employee['availability'],
                    'skills': original_matching_skills,
                    'matchPercentage': round(match_percentage, 2)
                })
        
        # Sort by match percentage (highest first)
        matching_employees.sort(key=lambda x: x['matchPercentage'], reverse=True)
        
        return jsonify({
            'success': True,
            'employees': matching_employees
        })
        
    except Exception as e:
        logger.error(f"Error finding matching employees: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/projects')
def get_projects():
    try:
        # Fetch all projects without any status filter
        projects = list(mongo.db.projects.find())
        
        # Convert ObjectId to string for JSON serialization
        for project in projects:
            project['_id'] = str(project['_id'])
            project['start_date'] = project['start_date'].isoformat()
            project['end_date'] = project['end_date'].isoformat()
        
        return jsonify({
            'success': True,
            'projects': projects
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/export/employees')
def export_employees():
    if 'user_id' not in session or session['user_role'] not in ['manager', 'admin']:
        return jsonify({'error': 'Access denied'}), 403
    
    try:
        # Get form parameters
        format = request.args.get('format', 'csv')
        include_basic = request.args.get('includeBasic', 'true').lower() == 'true'
        include_skills = request.args.get('includeSkills', 'true').lower() == 'true'
        include_projects = request.args.get('includeProjects', 'true').lower() == 'true'
        
        # Get all users from the database
        users = list(mongo.db.users.find())
        
        # Create CSV content
        headers = []
        if include_basic:
            headers.extend(['Name', 'Email', 'Department', 'Role', 'Location', 'Availability'])
        if include_skills:
            headers.append('Skills')
        if include_projects:
            headers.append('Projects')
        if include_basic:
            headers.append('Bio')
            
        csv_content = ','.join(headers) + '\n'
        
        for user in users:
            row = []
            if include_basic:
                row.extend([
                    user.get('name', ''),
                    user.get('email', ''),
                    user.get('department', ''),
                    user.get('role', ''),
                    user.get('location', ''),
                    user.get('availability', '')
                ])
            if include_skills:
                row.append('|'.join(user.get('skills', [])))
            if include_projects:
                row.append('|'.join(user.get('currentProjects', [])))
            if include_basic:
                row.append(user.get('bio', '').replace(',', ';'))
            
            # Escape fields and join with commas
            escaped_row = [f'"{field}"' for field in row]
            csv_content += ','.join(escaped_row) + '\n'
        
        # Create response with CSV file
        response = make_response(csv_content)
        response.headers['Content-Type'] = 'text/csv'
        response.headers['Content-Disposition'] = 'attachment; filename=employees.csv'
        return response
        
    except Exception as e:
        logger.error(f"Export employees error: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/projects/<project_id>/accept', methods=['POST'])
def accept_project(project_id):
    if 'user_id' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    
    try:
        # Get the project
        project = mongo.db.projects.find_one({'_id': ObjectId(project_id)})
        if not project:
            return jsonify({'error': 'Project not found'}), 404
        
        # Get the user
        user = mongo.db.users.find_one({'_id': ObjectId(session['user_id'])})
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        # Check if user already accepted this project
        if any(str(proj) == project_id for proj in user.get('current_projects', [])):
            return jsonify({'error': 'Project already accepted'}), 400
        
        # Add project to user's current projects
        mongo.db.users.update_one(
            {'_id': ObjectId(session['user_id'])},
            {'$push': {'current_projects': ObjectId(project_id)}}
        )
        
        # Add user to project's team members
        mongo.db.projects.update_one(
            {'_id': ObjectId(project_id)},
            {'$push': {'team_members': {
                '_id': ObjectId(session['user_id']),
                'name': user['name'],
                'email': user['email'],
                'skills': user.get('skills', [])
            }}}
        )
        
        # Send notification to project manager
        project_manager_id = project.get('created_by')
        if project_manager_id:
            notification = {
                'recipient_id': project_manager_id,
                'sender_id': ObjectId(session['user_id']),
                'message': f"{user['name']} has accepted the project '{project['name']}'",
                'notification_type': 'project_acceptance',
                'project_id': ObjectId(project_id),
                'read': False,
                'created_at': datetime.utcnow()
            }
            mongo.db.notifications.insert_one(notification)
            logger.info(f"Notification sent to manager {project_manager_id} for project acceptance")
        
        return jsonify({'success': True, 'message': 'Project accepted successfully'})
        
    except Exception as e:
        logger.error(f"Error accepting project: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/notifications', methods=['GET'])
def get_notifications():
    if 'user_id' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    
    try:
        # Get notifications for the user
        notifications = list(mongo.db.notifications.find(
            {'recipient_id': ObjectId(session['user_id'])}
        ).sort('created_at', -1))
        
        # Convert ObjectId to string for JSON serialization
        for notification in notifications:
            notification['_id'] = str(notification['_id'])
            notification['recipient_id'] = str(notification['recipient_id'])
            notification['sender_id'] = str(notification['sender_id'])
            if notification.get('project_id'):
                notification['project_id'] = str(notification['project_id'])
            if isinstance(notification['created_at'], datetime):
                notification['created_at'] = notification['created_at'].isoformat()
        
        return jsonify({'notifications': notifications})
        
    except Exception as e:
        logger.error(f"Error getting notifications: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/notifications/<notification_id>/read', methods=['PUT'])
def mark_notification_read(notification_id):
    if 'user_id' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    
    try:
        # Mark notification as read
        result = mongo.db.notifications.update_one(
            {'_id': ObjectId(notification_id), 'recipient_id': ObjectId(session['user_id'])},
            {'$set': {'read': True}}
        )
        
        if result.modified_count == 0:
            return jsonify({'error': 'Notification not found or already read'}), 404
        
        return jsonify({'success': True, 'message': 'Notification marked as read'})
        
    except Exception as e:
        logger.error(f"Error marking notification as read: {e}")
        return jsonify({'error': str(e)}), 500

@app.errorhandler(404)
def not_found(error):
    return jsonify({'message': 'Resource not found'}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({'message': 'Internal server error'}), 500

@app.errorhandler(401)
def unauthorized(error):
    return jsonify({'message': 'Unauthorized access'}), 401

@app.errorhandler(400)
def bad_request(error):
    return jsonify({'message': 'Bad request', 'details': str(error)}), 400

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        flash('Please login to access the dashboard', 'error')
        return redirect(url_for('login'))

    try:
        user = mongo.db.users.find_one({'_id': ObjectId(session['user_id'])})
        if not user:
            flash('User not found', 'error')
            return redirect(url_for('login'))

        user['_id'] = str(user['_id'])

        projects = list(mongo.db.projects.find())
        for project in projects:
            project['_id'] = str(project['_id'])
            if 'start_date' in project:
                project['start_date'] = project['start_date'].split('T')[0] if 'T' in project['start_date'] else project['start_date']
            if 'end_date' in project:
                project['end_date'] = project['end_date'].split('T')[0] if 'T' in project['end_date'] else project['end_date']

        return render_template('dashboard.html', user=user, projects=projects)
    except Exception as e:
        logger.error(f"Dashboard load error: {e}")
        flash('Error loading dashboard.', 'error')
        return redirect(url_for('login'))

@app.route('/api/projects/<project_id>/add-team-member', methods=['POST'])
def add_team_member(project_id):
    if 'user_id' not in session or session['user_role'] not in ['manager', 'admin']:
        return jsonify({'success': False, 'error': 'Access denied'}), 403
    
    try:
        # Get request data
        data = request.get_json()
        if not data or 'user_id' not in data:
            return jsonify({'success': False, 'error': 'User ID is required'}), 400
            
        user_id = data['user_id']
        
        # Validate IDs
        if not ObjectId.is_valid(project_id) or not ObjectId.is_valid(user_id):
            return jsonify({'success': False, 'error': 'Invalid ID format'}), 400
            
        # Get project and user
        project = mongo.db.projects.find_one({'_id': ObjectId(project_id)})
        user = mongo.db.users.find_one({'_id': ObjectId(user_id)})
        
        if not project:
            return jsonify({'success': False, 'error': 'Project not found'}), 404
            
        if not user:
            return jsonify({'success': False, 'error': 'User not found'}), 404
            
        # Check if user is already in team
        if 'team_members' in project and any(str(member_id) == user_id for member_id in project['team_members']):
            return jsonify({'success': False, 'error': 'User is already in the team'}), 400
            
        # Add user to project's team members
        mongo.db.projects.update_one(
            {'_id': ObjectId(project_id)},
            {'$push': {'team_members': ObjectId(user_id)}}
        )
        
        # Add project to user's current projects
        mongo.db.users.update_one(
            {'_id': ObjectId(user_id)},
            {'$push': {'current_projects': ObjectId(project_id)}}
        )
        
        return jsonify({
            'success': True,
            'message': f'User {user.get("name")} added to project team'
        })
        
    except Exception as e:
        logger.error(f"Error adding team member: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, use_reloader=False, threaded=True) 