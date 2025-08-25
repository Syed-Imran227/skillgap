from pymongo import MongoClient
from dotenv import load_dotenv
import os

# Load environment variables
load_dotenv()

# MongoDB connection
client = MongoClient(os.getenv('MONGODB_URI'))
db = client.skillgap

# Collections
users = db.users
projects = db.projects

# Create indexes
users.create_index('email', unique=True)
projects.create_index('title')
projects.create_index('department')
projects.create_index('status') 