import os
import json
try:
    import google.generativeai as genai
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False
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
    QuestionPaper, QuestionPaperSection, SectionQuestion,
    ActivityLog, AIPromptTemplate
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
@permission_classes([permissions.AllowAny])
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
    
    def perform_update(self, serializer):
        """Log activity when question paper is updated"""
        question_paper = serializer.save()
        log_activity(
            user=self.request.user,
            action='UPDATE',
            model_name='QuestionPaper',
            object_id=question_paper.id,
            description=f'Updated question paper: {question_paper.title}',
            request=self.request
        )


# Question Paper Generation
class GenerateQuestionPaperView(APIView):
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        if not GEMINI_AVAILABLE:
            return Response(
                {'error': 'Gemini integration is not available. Please install the google-generativeai package.'},
                status=status.HTTP_501_NOT_IMPLEMENTED
            )
            
        serializer = QuestionPaperGenerateSerializer(data=request.data)
        if serializer.is_valid():
            try:
                from .ai_service import QuestionPaperAIService
                
                # Create AI service instance
                ai_service = QuestionPaperAIService(request.user)
                
                # Generate question paper with AI
                question_paper = ai_service.create_ai_question_paper(serializer.validated_data)
                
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
        else:
            return Response(
                {'error': 'Validation failed', 'details': serializer.errors},
                status=status.HTTP_400_BAD_REQUEST
            )
        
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


# Admin Views
class AdminDashboardView(APIView):
    permission_classes = [IsAuthenticated, IsAdminUser]
    
    def get(self, request):
        """Get admin dashboard statistics"""
        try:
            # Get statistics
            total_users = User.objects.count()
            total_teachers = User.objects.filter(user_type='TEACHER').count()
            total_subjects = Subject.objects.count()
            total_questions = Question.objects.count()
            total_question_papers = QuestionPaper.objects.count()
            
            # Recent activity
            recent_activities = ActivityLog.objects.select_related('user')[:10]
            
            # Active users (logged in within last 30 days)
            from django.utils import timezone
            from datetime import timedelta
            thirty_days_ago = timezone.now() - timedelta(days=30)
            active_users = User.objects.filter(
                activity_logs__action='LOGIN',
                activity_logs__timestamp__gte=thirty_days_ago
            ).distinct().count()
            
            return Response({
                'statistics': {
                    'total_users': total_users,
                    'total_teachers': total_teachers,
                    'total_subjects': total_subjects,
                    'total_questions': total_questions,
                    'total_question_papers': total_question_papers,
                    'active_users': active_users,
                },
                'recent_activities': [
                    {
                        'id': log.id,
                        'user': log.user.email,
                        'action': log.get_action_display(),
                        'description': log.description,
                        'timestamp': log.timestamp,
                    }
                    for log in recent_activities
                ]
            })
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class AdminUserManagementView(APIView):
    permission_classes = [IsAuthenticated, IsAdminUser]
    
    def get(self, request):
        """Get all users for admin management"""
        users = User.objects.all().order_by('-date_joined')
        serializer = UserSerializer(users, many=True)
        return Response(serializer.data)
    
    def patch(self, request, user_id):
        """Update user status (activate/deactivate)"""
        try:
            user = User.objects.get(id=user_id)
            action = request.data.get('action')
            
            if action == 'activate':
                user.is_active = True
                user.save()
                log_activity(
                    user=request.user,
                    action='UPDATE',
                    model_name='User',
                    object_id=user.id,
                    description=f'Activated user {user.email}',
                    request=request
                )
                return Response({'message': 'User activated successfully'})
            
            elif action == 'deactivate':
                user.is_active = False
                user.save()
                log_activity(
                    user=request.user,
                    action='UPDATE',
                    model_name='User',
                    object_id=user.id,
                    description=f'Deactivated user {user.email}',
                    request=request
                )
                return Response({'message': 'User deactivated successfully'})
            
            else:
                return Response(
                    {'error': 'Invalid action'},
                    status=status.HTTP_400_BAD_REQUEST
                )
                
        except User.DoesNotExist:
            return Response(
                {'error': 'User not found'},
                status=status.HTTP_404_NOT_FOUND
            )


class ActivityLogView(APIView):
    permission_classes = [IsAuthenticated, IsAdminUser]
    
    def get(self, request):
        """Get activity logs with filtering"""
        logs = ActivityLog.objects.select_related('user').all()
        
        # Filter by user if provided
        user_id = request.query_params.get('user_id')
        if user_id:
            logs = logs.filter(user_id=user_id)
        
        # Filter by action if provided
        action = request.query_params.get('action')
        if action:
            logs = logs.filter(action=action)
        
        # Filter by date range if provided
        start_date = request.query_params.get('start_date')
        end_date = request.query_params.get('end_date')
        if start_date:
            logs = logs.filter(timestamp__gte=start_date)
        if end_date:
            logs = logs.filter(timestamp__lte=end_date)
        
        # Pagination
        from django.core.paginator import Paginator
        page_size = int(request.query_params.get('page_size', 20))
        page_number = int(request.query_params.get('page', 1))
        
        paginator = Paginator(logs, page_size)
        page_obj = paginator.get_page(page_number)
        
        return Response({
            'results': [
                {
                    'id': log.id,
                    'user': log.user.email,
                    'action': log.get_action_display(),
                    'model_name': log.model_name,
                    'object_id': log.object_id,
                    'description': log.description,
                    'ip_address': log.ip_address,
                    'timestamp': log.timestamp,
                }
                for log in page_obj
            ],
            'count': paginator.count,
            'num_pages': paginator.num_pages,
            'current_page': page_number,
        })


# AI Prompt Template Views
class AIPromptTemplateViewSet(viewsets.ModelViewSet):
    queryset = AIPromptTemplate.objects.all()
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        from django.db import models
        queryset = AIPromptTemplate.objects.all()
        
        # Non-admin users can only see public templates and their own
        if not (self.request.user.is_staff or self.request.user.user_type == 'ADMIN'):
            queryset = queryset.filter(
                models.Q(is_public=True) | models.Q(created_by=self.request.user)
            )
        
        # Filter by subject if provided
        subject_id = self.request.query_params.get('subject_id')
        if subject_id:
            queryset = queryset.filter(subject_id=subject_id)
        
        return queryset
    
    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)


# Utility function to log activities
@api_view(['GET', 'POST'])
@permission_classes([permissions.AllowAny])
def test_gemini_api(request):
    """Test endpoint to verify Gemini AI integration"""
    try:
        if not GEMINI_AVAILABLE:
            return Response({
                'status': 'error',
                'message': 'Gemini AI package not installed'
            }, status=status.HTTP_501_NOT_IMPLEMENTED)
        
        from .ai_service import AIQuestionGenerator
        from .models import Subject
        
        # Try to initialize the AI generator
        ai_generator = AIQuestionGenerator()
        
        if request.method == 'POST':
            # Test actual question paper creation (full end-to-end test)
            from .ai_service import QuestionPaperAIService
            
            subject, created = Subject.objects.get_or_create(
                name='Mathematics',
                defaults={'description': 'Basic Mathematics'}
            )
            
            # Get or create a test user
            test_user, created = User.objects.get_or_create(
                email='test@example.com',
                defaults={
                    'first_name': 'Test',
                    'last_name': 'User',
                    'user_type': 'TEACHER'
                }
            )
            
            test_data = {
                'subject': subject,
                'topics': [],
                'title': 'Test AI Question Paper',
                'total_marks': 20,
                'duration_minutes': 60,
                'sections': [
                    {
                        'title': 'Section A',
                        'description': 'Multiple Choice Questions',
                        'questions': [
                            {
                                'type': 'MCQ',
                                'count': 2,
                                'difficulty': 'EASY',
                                'marks': 2
                            }
                        ]
                    }
                ]
            }
            
            # Test full question paper creation
            ai_service = QuestionPaperAIService(test_user)
            question_paper = ai_service.create_ai_question_paper(test_data)
            
            # Get the created questions for response
            questions_created = []
            for section in question_paper.sections.all():
                for sq in section.section_questions.all():
                    questions_created.append({
                        'text': sq.question.text,
                        'type': sq.question.question_type,
                        'difficulty': sq.question.difficulty,
                        'marks': sq.question.marks,
                        'topic': sq.question.topic.name,
                        'options': sq.question.options
                    })
            
            return Response({
                'status': 'success',
                'message': 'Full question paper creation test successful!',
                'question_paper_id': question_paper.id,
                'title': question_paper.title,
                'total_questions': len(questions_created),
                'questions': questions_created
            })
        
        return Response({
            'status': 'success',
            'message': 'Gemini AI integration is working!',
            'model': 'gemini-pro'
        })
        
    except Exception as e:
        return Response({
            'status': 'error',
            'message': f'Gemini AI integration failed: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


def log_activity(user, action, model_name=None, object_id=None, description=None, request=None):
    """Helper function to log user activities"""
    ip_address = None
    user_agent = None
    
    if request:
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip_address = x_forwarded_for.split(',')[0]
        else:
            ip_address = request.META.get('REMOTE_ADDR')
        user_agent = request.META.get('HTTP_USER_AGENT', '')
    
    ActivityLog.objects.create(
        user=user,
        action=action,
        model_name=model_name,
        object_id=object_id,
        description=description,
        ip_address=ip_address,
        user_agent=user_agent
    )