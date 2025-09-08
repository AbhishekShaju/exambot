import os
import json
try:
    import openai
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False
from django.conf import settings
from django.shortcuts import get_object_or_404
from django.http import HttpResponse
from django.db.models import Q
from rest_framework import status, generics, permissions, viewsets
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from rest_framework_simplejwt.views import TokenObtainPairView
try:
    from reportlab.lib.pagesizes import letter
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.enums import TA_CENTER, TA_LEFT
    from reportlab.lib.units import inch
    REPORTLAB_AVAILABLE = True
except ImportError:
    REPORTLAB_AVAILABLE = False
    # Define dummy values to prevent import errors
    letter = None
    SimpleDocTemplate = object
    Paragraph = object
    Spacer = object
    PageBreak = object
    getSampleStyleSheet = lambda: {}
    ParagraphStyle = object
    TA_CENTER = 'CENTER'
    TA_LEFT = 'LEFT'
    inch = 72  # 1 inch = 72 points

from .models import (
    User, Subject, Topic, Question, 
    QuestionPaper, QuestionPaperSection, SectionQuestion
)


class GenerateQuestionPaperPDFView(APIView):
    permission_classes = [IsAuthenticated]
    
    def get(self, request, pk):
        if not REPORTLAB_AVAILABLE:
            return Response(
                {'error': 'PDF generation is not available. Please install the reportlab package.'},
                status=status.HTTP_501_NOT_IMPLEMENTED
            )
            
        question_paper = get_object_or_404(QuestionPaper, pk=pk)
        
        # Check permissions
        if not (request.user.is_staff or request.user.user_type == 'ADMIN' or 
                question_paper.created_by == request.user):
            return Response(
                {'error': 'You do not have permission to access this question paper'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        try:
            # Create a response with PDF content type
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = f'attachment; filename="question_paper_{pk}.pdf"'
            
            # Create the PDF object
            doc = SimpleDocTemplate(
                response,
                pagesize=letter,
                rightMargin=72, leftMargin=72,
                topMargin=72, bottomMargin=72
            )
            
            # Container for the 'Flowable' objects
            elements = []
            
            # Add title
            styles = getSampleStyleSheet()
            title_style = ParagraphStyle(
                'Title',
                parent=styles['Heading1'],
                fontSize=18,
                spaceAfter=30,
                alignment=TA_CENTER
            )
            
            elements.append(Paragraph(question_paper.title, title_style))
            
            # Add subject and other details
            details_style = ParagraphStyle(
                'Details',
                parent=styles['Normal'],
                fontSize=12,
                spaceAfter=30,
                alignment=TA_LEFT
            )
            
            details = [
                f"<b>Subject:</b> {question_paper.subject.name}",
                f"<b>Total Marks:</b> {question_paper.total_marks}",
                f"<b>Duration:</b> {question_paper.duration_minutes} minutes",
            ]
            
            if question_paper.instructions:
                details.append(f"<b>Instructions:</b> {question_paper.instructions}")
            
            for detail in details:
                elements.append(Paragraph(detail, details_style))
            
            elements.append(Spacer(1, 12))
            
            # Add sections and questions
            sections = question_paper.sections.all().order_by('order')
            for section in sections:
                # Add section title
                section_style = ParagraphStyle(
                    'Section',
                    parent=styles['Heading2'],
                    fontSize=14,
                    spaceAfter=12,
                    spaceBefore=24
                )
                elements.append(Paragraph(section.title, section_style))
                
                if section.description:
                    elements.append(Paragraph(section.description, styles['Normal']))
                
                # Add questions for this section
                questions = section.section_questions.all().order_by('order')
                for i, sq in enumerate(questions, 1):
                    question = sq.question
                    q_text = f"<b>Q{i}.</b> {question.text} ({question.marks} marks)"
                    elements.append(Paragraph(q_text, styles['Normal']))
                    
                    # Add options for MCQ
                    if question.question_type == 'MCQ' and question.options:
                        for opt_key, opt_value in question.options.items():
                            elements.append(Paragraph(f"   {opt_key}. {opt_value}", styles['Normal']))
                    
                    elements.append(Spacer(1, 8))
            
            # Build the PDF
            doc.build(elements)
            
            return response
            
        except Exception as e:
            return Response(
                {'error': f'Failed to generate PDF: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


from .serializers import (
    UserSerializer, UserRegistrationSerializer, CustomTokenObtainPairSerializer,
    SubjectSerializer, TopicSerializer, QuestionSerializer, 
    QuestionPaperSerializer, QuestionPaperSectionSerializer, SectionQuestionSerializer,
    QuestionPaperGenerateSerializer
)


# Custom Permissions
class IsAdminOrReadOnly(permissions.BasePermission):
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        return request.user.is_staff or request.user.user_type == 'ADMIN'

class IsOwnerOrAdmin(permissions.BasePermission):
    def has_object_permission(self, request, view, obj):
        if request.user.is_staff or request.user.user_type == 'ADMIN':
            return True
        return obj.created_by == request.user


# Authentication Views
class CustomTokenObtainPairView(TokenObtainPairView):
    serializer_class = CustomTokenObtainPairSerializer

@api_view(['POST'])
def register_user(request):
    if request.method == 'POST':
        serializer = UserRegistrationSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            return Response(
                {'message': 'User registered successfully'},
                status=status.HTTP_201_CREATED
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# Subject Views
class SubjectListCreateView(generics.ListCreateAPIView):
    queryset = Subject.objects.all()
    serializer_class = SubjectSerializer
    permission_classes = [IsAuthenticated, IsAdminOrReadOnly]
    
    def perform_create(self, serializer):
        serializer.save()

class SubjectViewSet(viewsets.ModelViewSet):
    queryset = Subject.objects.all()
    serializer_class = SubjectSerializer
    permission_classes = [IsAuthenticated, IsAdminOrReadOnly]


# Topic Views
class TopicListCreateView(generics.ListCreateAPIView):
    serializer_class = TopicSerializer
    permission_classes = [IsAuthenticated, IsAdminOrReadOnly]
    
    def get_queryset(self):
        queryset = Topic.objects.all()
        subject_id = self.request.query_params.get('subject_id')
        if subject_id is not None:
            queryset = queryset.filter(subject_id=subject_id)
        return queryset
    
    def perform_create(self, serializer):
        serializer.save()

class TopicViewSet(viewsets.ModelViewSet):
    queryset = Topic.objects.all()
    serializer_class = TopicSerializer
    permission_classes = [IsAuthenticated, IsAdminOrReadOnly]
    
    def get_queryset(self):
        queryset = Topic.objects.all()
        subject_id = self.request.query_params.get('subject_id')
        if subject_id:
            queryset = queryset.filter(subject_id=subject_id)
        return queryset


# Question Views
class QuestionListCreateView(generics.ListCreateAPIView):
    serializer_class = QuestionSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        user = self.request.user
        queryset = Question.objects.all()
        
        # Filter by topic if provided
        topic_id = self.request.query_params.get('topic_id')
        if topic_id:
            queryset = queryset.filter(topic_id=topic_id)
            
        # Filter by question type if provided
        question_type = self.request.query_params.get('type')
        if question_type:
            queryset = queryset.filter(question_type=question_type)
            
        # Filter by difficulty if provided
        difficulty = self.request.query_params.get('difficulty')
        if difficulty:
            queryset = queryset.filter(difficulty=difficulty)
            
        # Non-admin users can only see their own questions
        if not (user.is_staff or user.user_type == 'ADMIN'):
            queryset = queryset.filter(created_by=user)
            
        return queryset
    
    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)

class QuestionViewSet(viewsets.ModelViewSet):
    queryset = Question.objects.all()
    serializer_class = QuestionSerializer
    permission_classes = [IsAuthenticated, IsOwnerOrAdmin]
    
    def get_queryset(self):
        queryset = Question.objects.all()
        if not self.request.user.is_staff and self.request.user.user_type != 'ADMIN':
            queryset = queryset.filter(created_by=self.request.user)
        return queryset


# Question Paper Views
class QuestionPaperListCreateView(generics.ListCreateAPIView):
    serializer_class = QuestionPaperSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        user = self.request.user
        queryset = QuestionPaper.objects.all()
        
        # Filter by subject if provided
        subject_id = self.request.query_params.get('subject_id')
        if subject_id:
            queryset = queryset.filter(subject_id=subject_id)
            
        # Non-admin users can only see their own question papers
        if not (user.is_staff or user.user_type == 'ADMIN'):
            queryset = queryset.filter(created_by=user)
            
        return queryset.select_related('subject', 'created_by')
    
    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)

class QuestionPaperViewSet(viewsets.ModelViewSet):
    queryset = QuestionPaper.objects.all()
    serializer_class = QuestionPaperSerializer
    permission_classes = [IsAuthenticated, IsOwnerOrAdmin]
    
    def get_queryset(self):
        queryset = QuestionPaper.objects.all()
        if not self.request.user.is_staff and self.request.user.user_type != 'ADMIN':
            queryset = queryset.filter(created_by=self.request.user)
        return queryset


# Question Paper Generation
class GenerateQuestionPaperView(APIView):
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        if not OPENAI_AVAILABLE:
            return Response(
                {'error': 'OpenAI integration is not available. Please install the openai package.'},
                status=status.HTTP_501_NOT_IMPLEMENTED
            )
            
        serializer = QuestionPaperGenerateSerializer(data=request.data)
        if serializer.is_valid():
            try:
                # Get subject and topics
                subject = Subject.objects.get(id=serializer.validated_data['subject_id'])
                topics = Topic.objects.filter(id__in=serializer.validated_data.get('topic_ids', []))
                
                # Prepare prompt for OpenAI
                prompt = self._prepare_prompt(serializer.validated_data, subject, topics)
                
                # Call OpenAI API
                response = openai.ChatCompletion.create(
                    model="gpt-3.5-turbo",
                    messages=[
                        {"role": "system", "content": "You are a helpful assistant that generates exam questions."},
                        {"role": "user", "content": prompt}
                    ]
                )
                
                # Parse the response and create question paper
                generated_content = response.choices[0].message.content
                question_paper = self._create_question_paper(serializer.validated_data, subject, topics)
                
                # Create sections and questions from the generated content
                sections_data = json.loads(generated_content)
                self._create_sections_and_questions(question_paper, sections_data, generated_content)
                
                # Return the created question paper
                return Response(
                    QuestionPaperSerializer(question_paper).data,
                    status=status.HTTP_201_CREATED
                )
                
            except Exception as e:
                return Response(
                    {'error': str(e)},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR
                )  
    def _prepare_prompt(self, data, subject, topics):
        # Prepare the prompt for OpenAI based on the request data
        prompt_parts = [
            f"Generate a question paper for {subject.name} with the following specifications:",
            f"Total Marks: {data['total_marks']}",
            f"Duration: {data['duration_minutes']} minutes",
            ""
        ]
        
        # Add topics if specified
        if topics:
            topic_names = ", ".join([topic.name for topic in topics])
            prompt_parts.append(f"Topics to cover: {topic_names}")
        
        # Add sections
        for i, section in enumerate(data['sections'], 1):
            prompt_parts.append(f"\nSection {i}: {section['title']}")
            for q in section['questions']:
                prompt_parts.append(
                    f"- {q['count']} {q['difficulty']} {q['type']} question(s)"
                )
        
        return "\n".join(prompt_parts)
    
    def _create_question_paper(self, data, subject, topics):
        """
        Create a new question paper in the database.
        
        Args:
            data (dict): The validated data from the serializer
            subject (Subject): The subject for the question paper
            topics (list): List of topics for the question paper
            
        Returns:
            QuestionPaper: The created question paper
        """
        question_paper = QuestionPaper.objects.create(
            title=data['title'],
            description=data.get('description', ''),
            subject=subject,
            total_marks=data['total_marks'],
            duration_minutes=data['duration_minutes'],
            instructions=data.get('instructions', ''),
            created_by=self.request.user
        )
        
        # Add topics to the question paper
        if topics:
            question_paper.topics.set(topics)
            
        return question_paper
    
    def _create_sections_and_questions(self, question_paper, sections_data, generated_questions):
        """
        Create sections and associate questions with the question paper.
        """
        # Implementation will go here
        pass
        
    def get(self, request, pk):
        if not REPORTLAB_AVAILABLE:
            return Response(
                {'error': 'PDF generation is not available. Please install the reportlab package.'},
                status=status.HTTP_501_NOT_IMPLEMENTED
            )
            
        question_paper = get_object_or_404(QuestionPaper, pk=pk)
        
        # Check permissions
        if not (request.user.is_staff or request.user.user_type == 'ADMIN' or 
                question_paper.created_by == request.user):
            return Response(
                {'error': 'You do not have permission to access this question paper'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        try:
            # Create a response with PDF content type
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = f'attachment; filename="question_paper_{pk}.pdf"'
            
            # Create the PDF object
            doc = SimpleDocTemplate(
                response,
                pagesize=letter,
                rightMargin=72, leftMargin=72,
                topMargin=72, bottomMargin=72
            )
            
            # Container for the 'Flowable' objects
            elements = []
            
            # Add title
            styles = getSampleStyleSheet()
            title_style = ParagraphStyle(
                'Title',
                parent=styles['Heading1'],
                fontSize=18,
                spaceAfter=30,
                alignment=TA_CENTER
            )
            
            elements.append(Paragraph(question_paper.title, title_style))
            
            # Add subject and other details
            details_style = ParagraphStyle(
                'Details',
                parent=styles['Normal'],
                fontSize=12,
                spaceAfter=30,
                alignment=TA_LEFT
            )
            
            details = [
                f"<b>Subject:</b> {question_paper.subject.name}",
                f"<b>Total Marks:</b> {question_paper.total_marks}",
                f"<b>Duration:</b> {question_paper.duration_minutes} minutes",
            ]
            
            if question_paper.instructions:
                details.append(f"<b>Instructions:</b> {question_paper.instructions}")
            
            for detail in details:
                elements.append(Paragraph(detail, details_style))
            
            elements.append(Spacer(1, 12))
            
            # Add sections and questions
            sections = question_paper.sections.all().order_by('order')
            for section in sections:
                # Add section title
                section_style = ParagraphStyle(
                    'Section',
                    parent=styles['Heading2'],
                    fontSize=14,
                    spaceAfter=12,
                    spaceBefore=24
                )
                elements.append(Paragraph(section.title, section_style))
                
                if section.description:
                    elements.append(Paragraph(section.description, styles['Normal']))
                
                # Add questions for this section
                questions = section.section_questions.all().order_by('order')
                for i, sq in enumerate(questions, 1):
                    question = sq.question
                    q_text = f"<b>Q{i}.</b> {question.text} ({question.marks} marks)"
                    elements.append(Paragraph(q_text, styles['Normal']))
                    
                    # Add options for MCQ
                    if question.question_type == 'MCQ' and question.options:
                        for opt_key, opt_value in question.options.items():
                            elements.append(Paragraph(f"   {opt_key}. {opt_value}", styles['Normal']))
                    
                    elements.append(Spacer(1, 8))
            
            # Build the PDF
            doc.build(elements)
            
            return response
            
        except Exception as e:
            return Response(
                {'error': f'Failed to generate PDF: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
