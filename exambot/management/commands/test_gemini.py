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
            
            self.stdout.write('Testing Gemini AI integration...')
            
            # Generate questions
            result = ai_generator.generate_questions(test_data)
            
            self.stdout.write(
                self.style.SUCCESS('✓ Gemini AI integration successful!')
            )
            self.stdout.write(f'Generated {len(result.get("sections", []))} sections')
            
            # Print first question as example
            if result.get('sections') and result['sections'][0].get('questions'):
                first_question = result['sections'][0]['questions'][0]
                self.stdout.write(f'Sample question: {first_question.get("text", "N/A")}')
            
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'✗ Gemini AI integration failed: {str(e)}')
            )
            self.stdout.write(
                self.style.WARNING('Make sure you have set GEMINI_API_KEY in your .env file')
            )