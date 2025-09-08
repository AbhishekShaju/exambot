from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from .models import Subject, Topic, Question, QuestionPaper, QuestionPaperSection, SectionQuestion, ActivityLog, AIPromptTemplate

User = get_user_model()

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('id', 'email', 'first_name', 'last_name', 'user_type', 'is_staff')
        read_only_fields = ('is_staff',)

class UserRegistrationSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=True, validators=[validate_password])
    password2 = serializers.CharField(write_only=True, required=True)

    class Meta:
        model = User
        fields = ('email', 'password', 'password2', 'first_name', 'last_name', 'user_type')
        extra_kwargs = {
            'first_name': {'required': True},
            'last_name': {'required': True},
            'user_type': {'required': True}
        }

    def validate(self, attrs):
        if attrs['password'] != attrs['password2']:
            raise serializers.ValidationError({"password": "Password fields didn't match."})
        return attrs

    def create(self, validated_data):
        # Remove password2 from the data
        validated_data.pop('password2', None)
        user = User.objects.create_user(**validated_data)
        return user

class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    username_field = 'email'
    
    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        # Add custom claims
        token['user_type'] = user.user_type
        token['email'] = user.email
        token['first_name'] = user.first_name
        token['last_name'] = user.last_name
        return token

class SubjectSerializer(serializers.ModelSerializer):
    class Meta:
        model = Subject
        fields = '__all__'

class TopicSerializer(serializers.ModelSerializer):
    class Meta:
        model = Topic
        fields = '__all__'

class QuestionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Question
        fields = '__all__'
        read_only_fields = ('created_by', 'created_at', 'updated_at')

    def create(self, validated_data):
        # Set the created_by user to the current user
        validated_data['created_by'] = self.context['request'].user
        return super().create(validated_data)

class SectionQuestionSerializer(serializers.ModelSerializer):
    question_details = serializers.SerializerMethodField()
    
    class Meta:
        model = SectionQuestion
        fields = '__all__'
        extra_kwargs = {
            'section': {'required': False}
        }
    
    def get_question_details(self, obj):
        return QuestionSerializer(obj.question).data

class QuestionPaperSectionSerializer(serializers.ModelSerializer):
    questions = SectionQuestionSerializer(source='section_questions', many=True, read_only=True)
    
    class Meta:
        model = QuestionPaperSection
        fields = '__all__'
        extra_kwargs = {
            'question_paper': {'required': False}
        }

class QuestionPaperSerializer(serializers.ModelSerializer):
    sections = QuestionPaperSectionSerializer(source='sections', many=True, read_only=True)
    topics = serializers.PrimaryKeyRelatedField(many=True, queryset=Topic.objects.all())
    subject_name = serializers.CharField(source='subject.name', read_only=True)
    created_by_name = serializers.CharField(source='created_by.get_full_name', read_only=True)
    
    class Meta:
        model = QuestionPaper
        fields = '__all__'
        read_only_fields = ('created_by', 'created_at', 'updated_at')
    
    def validate_exam_date(self, value):
        """Validate that exam date is not in the past"""
        if value:
            from django.utils import timezone
            if value < timezone.now().date():
                raise serializers.ValidationError("Exam date cannot be in the past.")
        return value
    
    def create(self, validated_data):
        # Extract topics data
        topics_data = validated_data.pop('topics', [])
        
        # Set the created_by user to the current user
        validated_data['created_by'] = self.context['request'].user
        
        # Create the question paper
        question_paper = QuestionPaper.objects.create(**validated_data)
        
        # Add topics to the question paper
        question_paper.topics.set(topics_data)
        
        return question_paper

class QuestionPaperGenerateSerializer(serializers.Serializer):
    subject = serializers.PrimaryKeyRelatedField(queryset=Subject.objects.all())
    topics = serializers.PrimaryKeyRelatedField(
        many=True,
        queryset=Topic.objects.all(),
        required=False
    )
    title = serializers.CharField(max_length=255)
    description = serializers.CharField(required=False, allow_blank=True)
    total_marks = serializers.IntegerField(min_value=1)
    duration_minutes = serializers.IntegerField(min_value=1)
    instructions = serializers.CharField(required=False, allow_blank=True)
    sections = serializers.ListField(
        child=serializers.DictField(),
        required=True
    )
    
    def validate(self, data):
        # Ensure that topics belong to the selected subject
        topics = data.get('topics', [])
        subject = data.get('subject')
        
        for topic in topics:
            if topic.subject != subject:
                raise serializers.ValidationError(
                    f"Topic '{topic.name}' does not belong to the selected subject."
                )
                
        # Validate sections
        sections = data.get('sections', [])
        if not sections:
            raise serializers.ValidationError("At least one section is required.")
            
        for section in sections:
            if 'title' not in section:
                raise serializers.ValidationError("Each section must have a title.")
                
            if 'questions' not in section or not isinstance(section['questions'], list):
                raise serializers.ValidationError("Each section must have a 'questions' list.")
                
            for question in section['questions']:
                if 'type' not in question or 'count' not in question:
                    raise serializers.ValidationError(
                        "Each question must have 'type' and 'count' fields."
                    )
                    
                if 'difficulty' not in question:
                    raise serializers.ValidationError(
                        "Each question must have a 'difficulty' field."
                    )
                    
                # Validate count and marks are numbers
                try:
                    int(question['count'])
                except (ValueError, TypeError):
                    raise serializers.ValidationError(
                        "Question 'count' must be a valid number."
                    )
                    
                if 'marks' in question:
                    try:
                        int(question['marks'])
                    except (ValueError, TypeError):
                        raise serializers.ValidationError(
                            "Question 'marks' must be a valid number."
                        )
                    
        return data

class ActivityLogSerializer(serializers.ModelSerializer):
    user_email = serializers.CharField(source='user.email', read_only=True)
    action_display = serializers.CharField(source='get_action_display', read_only=True)
    
    class Meta:
        model = ActivityLog
        fields = '__all__'

class AIPromptTemplateSerializer(serializers.ModelSerializer):
    created_by_name = serializers.CharField(source='created_by.get_full_name', read_only=True)
    subject_name = serializers.CharField(source='subject.name', read_only=True)
    
    class Meta:
        model = AIPromptTemplate
        fields = '__all__'
        read_only_fields = ('created_by', 'created_at', 'updated_at')
    
    def create(self, validated_data):
        validated_data['created_by'] = self.context['request'].user
        return super().create(validated_data)