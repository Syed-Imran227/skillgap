from datetime import datetime
from bson import ObjectId
from werkzeug.security import generate_password_hash, check_password_hash

class User:
    def __init__(self, name, email, password, department=None, location=None, skills=None, 
                 certifications=None, availability="Full-time", current_projects=None, 
                 bio=None, role="user"):
        self.name = name
        self.email = email.lower()
        self.password_hash = generate_password_hash(password)
        self.department = department
        self.location = location
        self.skills = skills or []
        self.certifications = certifications or []
        self.availability = availability
        self.current_projects = current_projects or []
        self.bio = bio
        self.role = role
        self.created_at = datetime.utcnow()

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        return {
            "_id": str(self._id) if hasattr(self, '_id') else None,
            "name": self.name,
            "email": self.email,
            "department": self.department,
            "location": self.location,
            "skills": self.skills,
            "certifications": self.certifications,
            "availability": self.availability,
            "current_projects": [str(p) for p in self.current_projects],
            "bio": self.bio,
            "role": self.role,
            "created_at": self.created_at.isoformat()
        }

    @staticmethod
    def from_dict(data):
        user = User(
            name=data.get('name'),
            email=data.get('email'),
            password=data.get('password', ''),  # Empty string for existing users
            department=data.get('department'),
            location=data.get('location'),
            skills=data.get('skills', []),
            certifications=data.get('certifications', []),
            availability=data.get('availability', 'Full-time'),
            current_projects=[ObjectId(p) if isinstance(p, str) else p for p in data.get('current_projects', [])],
            bio=data.get('bio'),
            role=data.get('role', 'user')
        )
        if '_id' in data:
            user._id = ObjectId(data['_id']) if isinstance(data['_id'], str) else data['_id']
        if 'created_at' in data:
            user.created_at = datetime.fromisoformat(data['created_at']) if isinstance(data['created_at'], str) else data['created_at']
        if 'password_hash' in data:
            user.password_hash = data['password_hash']
        return user

    def update(self, data):
        """Update user fields from a dictionary of changes"""
        if 'name' in data:
            self.name = data['name']
        if 'email' in data:
            self.email = data['email'].lower()
        if 'password' in data:
            self.password_hash = generate_password_hash(data['password'])
        if 'department' in data:
            self.department = data['department']
        if 'location' in data:
            self.location = data['location']
        if 'skills' in data:
            self.skills = data['skills']
        if 'certifications' in data:
            self.certifications = data['certifications']
        if 'availability' in data:
            self.availability = data['availability']
        if 'current_projects' in data:
            self.current_projects = [ObjectId(p) if isinstance(p, str) else p for p in data['current_projects']]
        if 'bio' in data:
            self.bio = data['bio']
        if 'role' in data:
            self.role = data['role'] 