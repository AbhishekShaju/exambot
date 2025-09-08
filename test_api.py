#!/usr/bin/env python3
"""
Simple script to test the ExamBot API endpoints
"""
import requests
import json

BASE_URL = "http://localhost:8000/api/v1"

def test_login():
    """Test user login"""
    print("Testing login...")
    response = requests.post(f"{BASE_URL}/token/", json={
        "email": "test@example.com",
        "password": "password123"
    })
    
    if response.status_code == 200:
        data = response.json()
        print("✅ Login successful")
        return data['access']
    else:
        print(f"❌ Login failed: {response.status_code} - {response.text}")
        return None

def test_subjects(token):
    """Test subjects endpoint"""
    print("Testing subjects endpoint...")
    headers = {"Authorization": f"Bearer {token}"}
    response = requests.get(f"{BASE_URL}/subjects/", headers=headers)
    
    if response.status_code == 200:
        data = response.json()
        print(f"✅ Subjects endpoint working - Found {data['count']} subjects")
        return True
    else:
        print(f"❌ Subjects endpoint failed: {response.status_code} - {response.text}")
        return False

def test_questions(token):
    """Test questions endpoint"""
    print("Testing questions endpoint...")
    headers = {"Authorization": f"Bearer {token}"}
    response = requests.get(f"{BASE_URL}/questions/", headers=headers)
    
    if response.status_code == 200:
        data = response.json()
        print(f"✅ Questions endpoint working - Found {data['count']} questions")
        return True
    else:
        print(f"❌ Questions endpoint failed: {response.status_code} - {response.text}")
        return False

def test_question_papers(token):
    """Test question papers endpoint"""
    print("Testing question papers endpoint...")
    headers = {"Authorization": f"Bearer {token}"}
    response = requests.get(f"{BASE_URL}/question-papers/", headers=headers)
    
    if response.status_code == 200:
        data = response.json()
        print(f"✅ Question papers endpoint working - Found {data['count']} papers")
        return True
    else:
        print(f"❌ Question papers endpoint failed: {response.status_code} - {response.text}")
        return False

def main():
    print("🚀 Starting ExamBot API Tests\n")
    
    # Test login
    token = test_login()
    if not token:
        print("❌ Cannot proceed without valid token")
        return
    
    print()
    
    # Test all endpoints
    subjects_ok = test_subjects(token)
    questions_ok = test_questions(token)
    papers_ok = test_question_papers(token)
    
    print("\n📊 Test Results:")
    print(f"Login: ✅")
    print(f"Subjects: {'✅' if subjects_ok else '❌'}")
    print(f"Questions: {'✅' if questions_ok else '❌'}")
    print(f"Question Papers: {'✅' if papers_ok else '❌'}")
    
    if all([subjects_ok, questions_ok, papers_ok]):
        print("\n🎉 All tests passed! The API is working correctly.")
    else:
        print("\n⚠️  Some tests failed. Check the server logs for details.")

if __name__ == "__main__":
    main()