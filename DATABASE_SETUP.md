# ExamBot Database Setup Guide

## Quick Start

### 1. Start the Backend Server
```bash
python start_backend.py
```

This script will automatically:
- Check if the database exists
- Run migrations if needed
- Create sample data (users, subjects, topics)
- Start the Django development server

### 2. Default Users

After running the startup script, you'll have these users available:

**Admin User:**
- Email: `admin@exambot.com`
- Password: `admin123`
- Type: Admin (full access)

**Test User:**
- Email: `test@example.com`
- Password: `password123`
- Type: Teacher (standard user)

### 3. Access Points

- **Main Application:** http://localhost:8000
- **Admin Panel:** http://localhost:8000/admin
- **API Documentation:** http://localhost:8000/swagger/
- **API Base URL:** http://localhost:8000/api/v1/

## Manual Database Setup

If you need to set up the database manually:

### 1. Delete Existing Database (if needed)
```bash
rm db.sqlite3
```

### 2. Run Migrations
```bash
python manage.py makemigrations
python manage.py migrate
```

### 3. Create Superuser
```bash
python manage.py createsuperuser
```

### 4. Create Sample Data
```bash
python manage.py shell -c "
from exambot.models import Subject, Topic

# Create subjects
math = Subject.objects.create(name='Mathematics', description='Basic Mathematics')
physics = Subject.objects.create(name='Physics', description='Basic Physics')

# Create topics
Topic.objects.create(name='Algebra', description='Basic Algebra', subject=math)
Topic.objects.create(name='Mechanics', description='Classical Mechanics', subject=physics)
"
```

## Testing the API

Use the included test script to verify everything is working:

```bash
python test_api.py
```

## Database Schema

The main models in the database are:

- **User**: Custom user model with roles (ADMIN, TEACHER, STUDENT)
- **Subject**: Academic subjects (Math, Physics, etc.)
- **Topic**: Topics within subjects (Algebra, Mechanics, etc.)
- **Question**: Individual questions with types (MCQ, SHORT_ANSWER, ESSAY)
- **QuestionPaper**: Generated question papers
- **QuestionPaperSection**: Sections within question papers
- **SectionQuestion**: Questions within sections

## Environment Variables

Make sure your `.env` file contains:

```env
DEBUG=True
SECRET_KEY=django-insecure-9tcr25$@e9#t1d7ed31iz+$^-p&yb62b5oazkq)3f3_)#9_j+
GEMINI_API_KEY=your-gemini-api-key-here
ALLOWED_HOSTS=localhost,127.0.0.1,0.0.0.0
CORS_ALLOW_ALL_ORIGINS=True
CORS_ALLOW_CREDENTIALS=True
```

## Troubleshooting

### Database Issues
- If you get migration errors, delete `db.sqlite3` and run migrations again
- Check that you're in the correct directory (should contain `manage.py`)

### Authentication Issues
- Make sure tokens are stored as `access_token` in localStorage
- Check that the API endpoints are using the correct authentication headers

### CORS Issues
- Ensure `CORS_ALLOW_ALL_ORIGINS=True` in your `.env` file
- Check that the frontend is making requests to the correct backend URL

### API 404 Errors
- Verify the Django server is running on port 8000
- Check that URL patterns are correctly configured
- Test endpoints with the provided test script

## Sample API Requests

### Login
```bash
curl -X POST http://localhost:8000/api/v1/token/ \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","password":"password123"}'
```

### Get Subjects (with authentication)
```bash
curl -X GET http://localhost:8000/api/v1/subjects/ \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

### Generate Question Paper
```bash
curl -X POST http://localhost:8000/api/v1/generate-question-paper/ \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "subject": 1,
    "title": "Sample Test",
    "total_marks": 100,
    "duration_minutes": 120,
    "sections": [
      {
        "title": "Section A",
        "questions": [
          {"type": "MCQ", "count": 5, "difficulty": "EASY", "marks": 2}
        ]
      }
    ]
  }'
```