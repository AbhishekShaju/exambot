import json
import openai
from django.conf import settings
from django.core.exceptions import ValidationError
from .models import Question, Topic, User

def generate_questions_with_openai(prompt, num_questions=1, question_type='MCQ', difficulty='medium'):
    """
    Generate questions using OpenAI's API based on the given prompt and parameters.
    
    Args:
        prompt (str): The prompt to send to OpenAI
        num_questions (int): Number of questions to generate
        question_type (str): Type of questions ('MCQ', 'SHORT', 'LONG')
        difficulty (str): Difficulty level ('easy', 'medium', 'hard')
        
    Returns:
        list: List of generated questions with their answers and options (if MCQ)
    """
    if not settings.OPENAI_API_KEY:
        raise ValidationError("OpenAI API key is not configured")
    
    # Configure the prompt based on question type and difficulty
    system_prompt = (
        "You are an expert in creating educational content and exam questions. "
        "Generate appropriate questions based on the given specifications."
    )
    
    # Add specific instructions based on question type
    if question_type == 'MCQ':
        prompt += (
            "\n\nFor each question, provide 4 multiple-choice options (A, B, C, D) "
            "and indicate the correct answer. Format your response as a JSON array of objects with these fields: "
            "'question' (string), 'options' (object with A, B, C, D keys), 'answer' (string, the correct option key), "
            "and 'explanation' (string, optional)."
        )
    else:
        prompt += (
            "\n\nFor each question, provide a clear and concise question and its answer. "
            "Format your response as a JSON array of objects with these fields: "
            "'question' (string) and 'answer' (string)."
        )
    
    try:
        # Call the OpenAI API
        response = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt}
            ],
            max_tokens=2000,
            temperature=0.7,
            n=1
        )
        
        # Parse the response
        content = response.choices[0].message.content
        
        # Clean up the response to ensure it's valid JSON
        content = content.strip()
        if content.startswith('```json'):
            content = content[7:]
        if content.endswith('```'):
            content = content[:-3]
        
        # Parse the JSON response
        try:
            questions_data = json.loads(content)
            if not isinstance(questions_data, list):
                questions_data = [questions_data]
            return questions_data
            
        except json.JSONDecodeError as e:
            # If JSON parsing fails, try to extract JSON from the response
            try:
                # Try to find JSON array in the response
                start = content.find('[')
                end = content.rfind(']') + 1
                if start >= 0 and end > start:
                    json_str = content[start:end]
                    questions_data = json.loads(json_str)
                    if not isinstance(questions_data, list):
                        questions_data = [questions_data]
                    return questions_data
                else:
                    raise ValidationError(f"Failed to parse OpenAI response: {str(e)}")
            except Exception as e2:
                raise ValidationError(f"Failed to parse OpenAI response: {str(e2)}")
    
    except Exception as e:
        raise ValidationError(f"Error generating questions with OpenAI: {str(e)}")

def save_generated_questions(questions_data, topic, created_by, question_type='MCQ', difficulty='medium'):
    """
    Save generated questions to the database.
    
    Args:
        questions_data (list): List of question data from OpenAI
        topic (Topic): The topic to associate with the questions
        created_by (User): The user who created the questions
        question_type (str): Type of questions ('MCQ', 'SHORT', 'LONG')
        difficulty (str): Difficulty level ('easy', 'medium', 'hard')
        
    Returns:
        list: List of saved Question objects
    """
    saved_questions = []
    
    for q_data in questions_data:
        question_text = q_data.get('question', '').strip()
        if not question_text:
            continue
            
        # Create the question
        question = Question(
            topic=topic,
            question_type=question_type,
            difficulty=difficulty.upper(),
            text=question_text,
            created_by=created_by
        )
        
        # Set options and correct answer based on question type
        if question_type == 'MCQ':
            options = q_data.get('options', {})
            if not isinstance(options, dict):
                options = {}
            
            question.options = options
            question.correct_answer = q_data.get('answer', '').upper()
            
            # If no options provided but we have a correct answer, create a simple option
            if not options and question.correct_answer:
                question.options = {
                    'A': 'Option A',
                    'B': 'Option B',
                    'C': 'Option C',
                    'D': 'Option D'
                }
        else:
            question.correct_answer = q_data.get('answer', '')
        
        # Set default marks based on difficulty
        if difficulty.lower() == 'easy':
            question.marks = 1
        elif difficulty.lower() == 'medium':
            question.marks = 2
        else:  # hard
            question.marks = 3
        
        # Save the question
        question.full_clean()
        question.save()
        saved_questions.append(question)
    
    return saved_questions
