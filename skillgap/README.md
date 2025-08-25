# SkillGap

A platform for connecting professionals with projects based on their skills and expertise.

## Features

- User authentication and profile management
- Project creation and management
- Skill-based project recommendations
- Real-time project application system

## Prerequisites

- Python 3.7 or higher
- MongoDB 4.0 or higher
- Node.js 14.0 or higher (for client)

## Setup

1. Clone the repository:
```bash
git clone https://github.com/yourusername/skillgap.git
cd skillgap
```

2. Create and activate a virtual environment:
```bash
# Windows
python -m venv venv
.\venv\Scripts\activate

# macOS/Linux
python3 -m venv venv
source venv/bin/activate
```

3. Install server dependencies:
```bash
pip install -r requirements.txt
```

4. Set up environment variables:
- Copy `.env.example` to `.env` in the server directory
- Update the variables with your configuration

5. Start MongoDB:
```bash
# Make sure MongoDB is running on your system
```

6. Run the server:
```bash
cd server
python app.py
```

The server will start on http://localhost:5000

## API Documentation

### Authentication Endpoints

- POST /api/users/register - Register a new user
- POST /api/users/login - Login user
- GET /api/users/profile - Get user profile
- PUT /api/users/profile - Update user profile

### Project Endpoints

- GET /api/projects - Get all projects
- POST /api/projects - Create a new project
- GET /api/projects/:id - Get project by ID
- PUT /api/projects/:id - Update project
- DELETE /api/projects/:id - Delete project
- POST /api/projects/:id/apply - Apply to a project

## Contributing

1. Fork the repository
2. Create your feature branch
3. Commit your changes
4. Push to the branch
5. Create a new Pull Request

## License

This project is licensed under the MIT License - see the LICENSE file for details. 