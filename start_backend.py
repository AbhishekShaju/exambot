#!/usr/bin/env python3
"""
Startup script for ExamBot backend
"""
import os
import sys
import subprocess
import time
from pathlib import Path

def check_database():
    """Check if database exists and has data"""
    db_path = Path("db.sqlite3")
    if not db_path.exists():
        print("❌ Database not found. Creating new database...")
        return False
    
    print("✅ Database found")
    return True

def run_migrations():
    """Run Django migrations"""
    print("🔄 Running migrations...")
    try:
        subprocess.run([sys.executable, "manage.py", "migrate"], check=True)
        print("✅ Migrations completed")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Migration failed: {e}")
        return False

def create_sample_data():
    """Create sample data if database is empty"""
    print("🔄 Creating sample data...")
    
    # Create superuser
    create_user_script = """
from exambot.models import User, Subject, Topic
import os

# Create superuser if it doesn't exist
if not User.objects.filter(email='admin@exambot.com').exists():
    User.objects.create_superuser(
        'admin@exambot.com', 
        'admin123', 
        first_name='Admin', 
        last_name='User', 
        user_type='ADMIN'
    )
    print('Admin user created: admin@exambot.com / admin123')

# Create test user if it doesn't exist
if not User.objects.filter(email='test@example.com').exists():
    User.objects.create_user(
        'test@example.com', 
        'password123', 
        first_name='Test', 
        last_name='User', 
        user_type='TEACHER'
    )
    print('Test user created: test@example.com / password123')

# Create sample subjects if they don't exist
subjects_data = [
    ('Mathematics', 'Basic Mathematics'),
    ('Physics', 'Basic Physics'),
    ('Chemistry', 'Basic Chemistry'),
    ('Computer Science', 'Programming and Algorithms'),
    ('English', 'Language and Literature')
]

for name, desc in subjects_data:
    subject, created = Subject.objects.get_or_create(
        name=name,
        defaults={'description': desc}
    )
    if created:
        print(f'Subject created: {name}')

# Create sample topics
topics_data = [
    ('Mathematics', [
        ('Algebra', 'Basic Algebra'),
        ('Geometry', 'Basic Geometry'),
        ('Calculus', 'Differential and Integral Calculus'),
        ('Statistics', 'Probability and Statistics')
    ]),
    ('Physics', [
        ('Mechanics', 'Classical Mechanics'),
        ('Thermodynamics', 'Heat and Temperature'),
        ('Electromagnetism', 'Electric and Magnetic Fields'),
        ('Optics', 'Light and Wave Properties')
    ]),
    ('Chemistry', [
        ('Organic Chemistry', 'Carbon compounds'),
        ('Inorganic Chemistry', 'Non-carbon compounds'),
        ('Physical Chemistry', 'Chemical reactions and properties'),
        ('Analytical Chemistry', 'Chemical analysis methods')
    ]),
    ('Computer Science', [
        ('Programming', 'Programming fundamentals'),
        ('Data Structures', 'Arrays, Lists, Trees, Graphs'),
        ('Algorithms', 'Sorting, Searching, Dynamic Programming'),
        ('Database Systems', 'SQL and Database Design')
    ]),
    ('English', [
        ('Grammar', 'English Grammar Rules'),
        ('Literature', 'Poetry and Prose'),
        ('Writing', 'Essay and Creative Writing'),
        ('Reading Comprehension', 'Text Analysis and Understanding')
    ])
]

for subject_name, topic_list in topics_data:
    try:
        subject = Subject.objects.get(name=subject_name)
        for topic_name, topic_desc in topic_list:
            topic, created = Topic.objects.get_or_create(
                name=topic_name,
                subject=subject,
                defaults={'description': topic_desc}
            )
            if created:
                print(f'Topic created: {topic_name} for {subject_name}')
    except Subject.DoesNotExist:
        print(f'Subject {subject_name} not found')

print('Sample data creation completed!')
"""
    
    try:
        subprocess.run([
            sys.executable, "manage.py", "shell", "-c", create_user_script
        ], check=True)
        print("✅ Sample data created")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Sample data creation failed: {e}")
        return False

def start_server():
    """Start the Django development server"""
    print("🚀 Starting Django development server...")
    print("📍 Server will be available at: http://localhost:8000")
    print("📍 Admin panel: http://localhost:8000/admin")
    print("📍 API documentation: http://localhost:8000/swagger/")
    print("\n👤 Default users:")
    print("   Admin: admin@exambot.com / admin123")
    print("   Test User: test@example.com / password123")
    print("\n🛑 Press Ctrl+C to stop the server\n")
    
    try:
        subprocess.run([sys.executable, "manage.py", "runserver", "8000"])
    except KeyboardInterrupt:
        print("\n🛑 Server stopped")

def main():
    print("🎯 ExamBot Backend Startup Script")
    print("=" * 40)
    
    # Check if we're in the right directory
    if not Path("manage.py").exists():
        print("❌ manage.py not found. Please run this script from the project root.")
        sys.exit(1)
    
    # Check database
    db_exists = check_database()
    
    # Run migrations
    if not run_migrations():
        sys.exit(1)
    
    # Create sample data if database was just created
    if not db_exists:
        if not create_sample_data():
            print("⚠️  Sample data creation failed, but server can still run")
    
    print("\n" + "=" * 40)
    
    # Start server
    start_server()

if __name__ == "__main__":
    main()