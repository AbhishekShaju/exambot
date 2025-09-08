from django.core.management.base import BaseCommand
from exambot.ai_service import AIQuestionGenerator
from exambot.models import Subject

class Command(BaseCommand):
    help = 'Test Gemini AI integration'

    def handle(self, *args, **options):
        try:
            # Create a test subject if it doesn't exist
            subject, created = Subject.objects.get_or_create(
                name='Mathematics',
                defaults={'description': 'Basic Mathematics'}
            )
            
            # Initialize AI generator
            ai_generator = AIQuestionGenerator()
            
            # Test data
            test_data = {
                'subject': subject,
                'topics': [],
                'title': 'Test Question Paper',
                'total_marks': 50,
                'duration_minutes': 120,
                'sections': [
                    {
                        'title': 'Section A - Multiple Choice',
                        'description': 'Choose the correct answer',
                        'questions': [
                            {
                                'type': 'MCQ',
                                'count': 3,
                                'difficulty': 'EASY',
                                'marks': 2
                            }
                        ]
                    }
                ]
            }
            
            self.stdout.write('Testing full question paper creation...')
            
            # Test full question paper creation
            from exambot.ai_service import QuestionPaperAIService
            from exambot.models import User
            
            # Get or create test user
            test_user, created = User.objects.get_or_create(
                email='test@example.com',
                defaults={
                    'first_name': 'Test',
                    'last_name': 'User',
                    'user_type': 'TEACHER'
                }
            )
            
            ai_service = QuestionPaperAIService(test_user)
            question_paper = ai_service.create_ai_question_paper(test_data)
            
            self.stdout.write(
                self.style.SUCCESS('✓ Full question paper creation successful!')
            )
            self.stdout.write(f'Question Paper ID: {question_paper.id}')
            self.stdout.write(f'Title: {question_paper.title}')
            self.stdout.write(f'Sections: {question_paper.sections.count()}')
            
            # Count total questions
            total_questions = 0
            for section in question_paper.sections.all():
                questions_count = section.section_questions.count()
                total_questions += questions_count
                self.stdout.write(f'Section "{section.title}": {questions_count} questions')
                
                # Show first question from each section
                first_sq = section.section_questions.first()
                if first_sq:
                    self.stdout.write(f'  Sample: {first_sq.question.text[:80]}...')
            
            self.stdout.write(f'Total questions created: {total_questions}')
            
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'✗ Gemini AI integration failed: {str(e)}')
            )
            self.stdout.write(
                self.style.WARNING('Make sure you have set GEMINI_API_KEY in your .env file')
            )