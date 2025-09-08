from django.db import models
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.utils.translation import gettext_lazy as _
from django.core.validators import MinValueValidator, MaxValueValidator


class UserManager(BaseUserManager):
    """Custom user model manager where email is the unique identifier"""
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError(_('The Email must be set'))
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)

        if extra_fields.get('is_staff') is not True:
            raise ValueError(_('Superuser must have is_staff=True.'))
        if extra_fields.get('is_superuser') is not True:
            raise ValueError(_('Superuser must have is_superuser=True.'))
        return self.create_user(email, password, **extra_fields)


class User(AbstractUser):
    """Custom user model that uses email as the unique identifier"""
    USER_TYPE_CHOICES = (
        ('ADMIN', 'Admin'),
        ('TEACHER', 'Teacher'),
    )
    
    username = None
    email = models.EmailField(_('email address'), unique=True)
    user_type = models.CharField(max_length=10, choices=USER_TYPE_CHOICES, default='TEACHER')
    
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = []
    
    objects = UserManager()
    
    def __str__(self):
        return self.email


class Subject(models.Model):
    """Subject model to store different subjects"""
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['name']
    
    def __str__(self):
        return self.name


class Topic(models.Model):
    """Topic model that belongs to a Subject"""
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='topics')
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ('subject', 'name')
        ordering = ['subject', 'name']
    
    def __str__(self):
        return f"{self.subject.name} - {self.name}"


class Question(models.Model):
    """Question model to store different types of questions"""
    QUESTION_TYPES = (
        ('MCQ', 'Multiple Choice Question'),
        ('SHORT', 'Short Answer'),
        ('LONG', 'Long Answer'),
    )
    
    DIFFICULTY_LEVELS = (
        ('EASY', 'Easy'),
        ('MEDIUM', 'Medium'),
        ('HARD', 'Hard'),
    )
    
    topic = models.ForeignKey(Topic, on_delete=models.CASCADE, related_name='questions')
    question_type = models.CharField(max_length=10, choices=QUESTION_TYPES)
    difficulty = models.CharField(max_length=10, choices=DIFFICULTY_LEVELS, default='MEDIUM')
    text = models.TextField()
    options = models.JSONField(blank=True, null=True)  # For MCQ options
    correct_answer = models.TextField()
    marks = models.PositiveIntegerField(default=1)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='created_questions')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['topic', 'difficulty', 'question_type']
    
    def __str__(self):
        return f"{self.get_question_type_display()} - {self.text[:100]}..."


class QuestionPaper(models.Model):
    """Question Paper model to store generated question papers"""
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True, null=True)
    college_name = models.CharField(max_length=255, blank=True, null=True, help_text="Name of the college/institution")
    course_name = models.CharField(max_length=255, blank=True, null=True, help_text="Course/Program name")
    semester = models.CharField(max_length=50, blank=True, null=True, help_text="Semester/Year")
    exam_date = models.DateField(blank=True, null=True, help_text="Date of examination")
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='question_papers')
    topics = models.ManyToManyField(Topic, related_name='question_papers')
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='question_papers')
    total_marks = models.PositiveIntegerField()
    duration_minutes = models.PositiveIntegerField(help_text="Duration in minutes")
    instructions = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.title} - {self.subject.name}"


class QuestionPaperSection(models.Model):
    """Sections within a question paper"""
    question_paper = models.ForeignKey(QuestionPaper, on_delete=models.CASCADE, related_name='sections')
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True, null=True)
    order = models.PositiveIntegerField(default=0)
    
    class Meta:
        ordering = ['order']
    
    def __str__(self):
        return f"{self.question_paper.title} - {self.title}"


class SectionQuestion(models.Model):
    """Mapping between sections and questions"""
    section = models.ForeignKey(QuestionPaperSection, on_delete=models.CASCADE, related_name='section_questions')
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name='section_questions')
    order = models.PositiveIntegerField(default=0)
    
    class Meta:
        ordering = ['order']
        unique_together = ('section', 'question')
    
    def __str__(self):
        return f"{self.section} - {self.question}"


class ActivityLog(models.Model):
    """Model to track user activities for admin monitoring"""
    ACTION_CHOICES = (
        ('CREATE', 'Create'),
        ('UPDATE', 'Update'),
        ('DELETE', 'Delete'),
        ('LOGIN', 'Login'),
        ('LOGOUT', 'Logout'),
        ('GENERATE', 'Generate'),
        ('DOWNLOAD', 'Download'),
    )
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='activity_logs')
    action = models.CharField(max_length=20, choices=ACTION_CHOICES)
    model_name = models.CharField(max_length=100, blank=True, null=True)
    object_id = models.PositiveIntegerField(blank=True, null=True)
    description = models.TextField(blank=True, null=True)
    ip_address = models.GenericIPAddressField(blank=True, null=True)
    user_agent = models.TextField(blank=True, null=True)
    timestamp = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-timestamp']
    
    def __str__(self):
        return f"{self.user.email} - {self.action} - {self.timestamp}"


class AIPromptTemplate(models.Model):
    """Model to store reusable AI prompt templates"""
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True, null=True)
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='prompt_templates', blank=True, null=True)
    template_content = models.TextField()
    is_public = models.BooleanField(default=False)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='prompt_templates')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['name']
    
    def __str__(self):
        return self.name
