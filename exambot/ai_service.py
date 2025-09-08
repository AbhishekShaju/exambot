import json
try:
    import google.generativeai as genai
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False
from django.conf import settings
from typing import List, Dict, Any
from .models import Subject, Topic, Question

class AIQuestionGenerator:
    """Service class for generating questions using Google Gemini API"""
    
    def __init__(self):
        if not GEMINI_AVAILABLE:
            raise ValueError("Google Generative AI package not installed. Please install google-generativeai")
        
        api_key = getattr(settings, 'GEMINI_API_KEY', None)
        if not api_key:
            raise ValueError("Gemini API key not configured")
        
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel('gemini-1.5-flash')
    
    def generate_questions(self, prompt_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate questions based on the provided prompt data
        
        Args:
            prompt_data: Dictionary containing subject, topics, sections, etc.
            
        Returns:
            Dictionary containing generated questions organized by sections
        """
        try:
            print(f"DEBUG: Starting question generation with data: {prompt_data}")
            
            # Prepare the complete prompt (system + user)
            system_prompt = self._get_system_prompt()
            user_prompt = self._prepare_user_prompt(prompt_data)
            
            # Combine system and user prompts for Gemini
            full_prompt = f"{system_prompt}\n\n{user_prompt}"
            
            print(f"DEBUG: Generated prompt length: {len(full_prompt)}")
            
            # Call Gemini API
            response = self.model.generate_content(
                full_prompt,
                generation_config=genai.types.GenerationConfig(
                    temperature=0.7,
                    max_output_tokens=4000,
                )
            )
            
            print(f"DEBUG: Received response from Gemini")
            
            # Parse the response
            generated_content = response.text
            
            print(f"DEBUG: Generated content length: {len(generated_content)}")
            print(f"DEBUG: Raw response content: {generated_content[:500]}...")
            
            # Try to parse as JSON, fallback to text parsing if needed
            try:
                # Clean the response - remove markdown code blocks if present
                cleaned_content = generated_content.strip()
                if cleaned_content.startswith('```json'):
                    cleaned_content = cleaned_content[7:]  # Remove ```json
                if cleaned_content.endswith('```'):
                    cleaned_content = cleaned_content[:-3]  # Remove ```
                cleaned_content = cleaned_content.strip()
                
                questions_data = json.loads(cleaned_content)
                print(f"DEBUG: Successfully parsed JSON response")
            except json.JSONDecodeError as e:
                print(f"DEBUG: JSON parsing failed: {str(e)}")
                print(f"DEBUG: Cleaned content: {cleaned_content[:200]}...")
                questions_data = self._parse_text_response(generated_content)
            
            return questions_data
            
        except Exception as e:
            print(f"DEBUG: Error in generate_questions: {str(e)}")
            raise Exception(f"Failed to generate questions: {str(e)}")
    
    def _get_system_prompt(self) -> str:
        """Get the system prompt for the AI"""
        return """You are an expert educator and question paper creator. Your task is to generate high-quality, educational questions based on the given specifications.

Guidelines:
1. Create questions that are clear, unambiguous, and appropriate for the specified difficulty level
2. For MCQ questions, provide 4 options (A, B, C, D) with only one correct answer
3. For short answer questions, create questions that can be answered in 2-3 sentences
4. For long answer questions, create questions that require detailed explanations
5. Ensure questions cover the specified topics comprehensively
6. Make questions engaging and thought-provoking
7. Include proper marks allocation for each question

Response Format:
Return a JSON object with the following structure:
{
  "sections": [
    {
      "title": "Section Name",
      "description": "Optional section description",
      "questions": [
        {
          "text": "Question text here",
          "type": "MCQ|SHORT|LONG",
          "difficulty": "EASY|MEDIUM|HARD",
          "marks": 2,
          "options": {"A": "Option 1", "B": "Option 2", "C": "Option 3", "D": "Option 4"}, // Only for MCQ
          "correct_answer": "Correct answer or option letter",
          "explanation": "Brief explanation of the answer (optional)"
        }
      ]
    }
  ]
}"""
    
    def _prepare_user_prompt(self, data: Dict[str, Any]) -> str:
        """Prepare the user prompt based on the request data"""
        subject = data.get('subject')
        topics = data.get('topics', [])
        sections = data.get('sections', [])
        total_marks = data.get('total_marks', 100)
        duration = data.get('duration_minutes', 180)
        custom_prompt = data.get('custom_prompt', '')
        
        prompt_parts = [
            f"Create a question paper for {subject.name} with the following specifications:",
            f"Total Marks: {total_marks}",
            f"Duration: {duration} minutes",
            ""
        ]
        
        # Add topics if specified
        if topics:
            topic_names = [topic.name for topic in topics]
            prompt_parts.append(f"Topics to cover: {', '.join(topic_names)}")
            prompt_parts.append("")
        
        # Add custom prompt if provided
        if custom_prompt:
            prompt_parts.append("Additional Instructions:")
            prompt_parts.append(custom_prompt)
            prompt_parts.append("")
        
        # Add sections specification
        prompt_parts.append("Sections:")
        total_questions = 0
        
        for i, section in enumerate(sections, 1):
            prompt_parts.append(f"\nSection {i}: {section.get('title', f'Section {i}')}")
            if section.get('description'):
                prompt_parts.append(f"Description: {section['description']}")
            
            questions = section.get('questions', [])
            for q_spec in questions:
                count = q_spec.get('count', 1)
                q_type = q_spec.get('type', 'MCQ')
                difficulty = q_spec.get('difficulty', 'MEDIUM')
                marks = q_spec.get('marks', 2)
                
                prompt_parts.append(
                    f"- {count} {difficulty} {q_type} question(s) ({marks} marks each)"
                )
                total_questions += count
        
        prompt_parts.append(f"\nTotal Questions: {total_questions}")
        prompt_parts.append("\nPlease generate the questions following the JSON format specified in the system prompt.")
        
        return "\n".join(prompt_parts)
    
    def _parse_text_response(self, text_response: str) -> Dict[str, Any]:
        """
        Fallback method to parse text response if JSON parsing fails
        This is a basic implementation - you might want to enhance it
        """
        # This is a simplified parser - in a real implementation,
        # you'd want more sophisticated text parsing
        return {
            "sections": [
                {
                    "title": "Generated Questions",
                    "description": "AI-generated questions from text response",
                    "questions": [
                        {
                            "text": text_response[:500] + "...",
                            "type": "SHORT",
                            "difficulty": "MEDIUM",
                            "marks": 5,
                            "correct_answer": "Please review and edit this question"
                        }
                    ]
                }
            ]
        }

class QuestionPaperAIService:
    """Service for creating question papers with AI-generated content"""
    
    def __init__(self, user):
        self.user = user
        self.ai_generator = AIQuestionGenerator()
    
    def create_ai_question_paper(self, validated_data: Dict[str, Any]) -> 'QuestionPaper':
        """
        Create a complete question paper with AI-generated questions
        
        Args:
            validated_data: Validated data from the serializer
            
        Returns:
            Created QuestionPaper instance
        """
        from .models import QuestionPaper, QuestionPaperSection, SectionQuestion
        
        # Generate questions using AI
        ai_questions = self.ai_generator.generate_questions(validated_data)
        
        # Create the question paper
        question_paper = QuestionPaper.objects.create(
            title=validated_data['title'],
            description=validated_data.get('description', ''),
            subject=validated_data['subject'],
            total_marks=validated_data['total_marks'],
            duration_minutes=validated_data['duration_minutes'],
            instructions=validated_data.get('instructions', ''),
            created_by=self.user
        )
        
        # Add topics if provided
        topics = validated_data.get('topics', [])
        if topics:
            question_paper.topics.set(topics)
        
        # Create sections and questions
        for section_index, section_data in enumerate(ai_questions.get('sections', [])):
            # Create section
            section = QuestionPaperSection.objects.create(
                question_paper=question_paper,
                title=section_data.get('title', f'Section {section_index + 1}'),
                description=section_data.get('description', ''),
                order=section_index
            )
            
            # Create questions for this section
            for question_index, question_data in enumerate(section_data.get('questions', [])):
                # Determine the topic for this question
                topic = None
                if topics:
                    # For now, assign to the first topic. In a more sophisticated system,
                    # you might want to analyze the question content to determine the best topic
                    topic = topics[0]
                else:
                    # If no topics provided, create a default topic for this subject
                    from .models import Topic
                    topic, created = Topic.objects.get_or_create(
                        subject=validated_data['subject'],
                        name='General',
                        defaults={'description': 'General questions for this subject'}
                    )
                
                # Create the question
                question = Question.objects.create(
                    topic=topic,
                    question_type=question_data.get('type', 'MCQ'),
                    difficulty=question_data.get('difficulty', 'MEDIUM'),
                    text=question_data.get('text', ''),
                    options=question_data.get('options', {}),
                    correct_answer=question_data.get('correct_answer', ''),
                    marks=question_data.get('marks', 1),
                    created_by=self.user
                )
                
                # Link question to section
                SectionQuestion.objects.create(
                    section=section,
                    question=question,
                    order=question_index
                )
        
        return question_paper