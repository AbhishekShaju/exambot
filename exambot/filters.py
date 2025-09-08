import django_filters
from django.db.models import Q
from .models import Question, QuestionPaper, Topic


class QuestionFilter(django_filters.FilterSet):
    """
    Filter for Question model.
    """
    search = django_filters.CharFilter(method='filter_search')
    topic = django_filters.NumberFilter(field_name='topic__id')
    subject = django_filters.NumberFilter(field_name='topic__subject__id')
    question_type = django_filters.ChoiceFilter(choices=Question.QUESTION_TYPES)
    difficulty = django_filters.ChoiceFilter(choices=Question.DIFFICULTY_LEVELS)
    created_by = django_filters.NumberFilter(field_name='created_by__id')
    
    class Meta:
        model = Question
        fields = ['search', 'topic', 'subject', 'question_type', 'difficulty', 'created_by']
    
    def filter_search(self, queryset, name, value):
        """
        Search in question text, topic name, and subject name.
        """
        if not value:
            return queryset
        
        return queryset.filter(
            Q(text__icontains=value) |
            Q(topic__name__icontains=value) |
            Q(topic__subject__name__icontains=value)
        )


class QuestionPaperFilter(django_filters.FilterSet):
    """
    Filter for QuestionPaper model.
    """
    search = django_filters.CharFilter(method='filter_search')
    subject = django_filters.NumberFilter(field_name='subject__id')
    topic = django_filters.NumberFilter(field_name='topics__id')
    created_by = django_filters.NumberFilter(field_name='created_by__id')
    
    class Meta:
        model = QuestionPaper
        fields = ['search', 'subject', 'topic', 'created_by']
    
    def filter_search(self, queryset, name, value):
        """
        Search in title, description, and subject name.
        """
        if not value:
            return queryset
        
        return queryset.filter(
            Q(title__icontains=value) |
            Q(description__icontains=value) |
            Q(subject__name__icontains=value)
        )


class TopicFilter(django_filters.FilterSet):
    """
    Filter for Topic model.
    """
    search = django_filters.CharFilter(method='filter_search')
    subject = django_filters.NumberFilter(field_name='subject__id')
    
    class Meta:
        model = Topic
        fields = ['search', 'subject']
    
    def filter_search(self, queryset, name, value):
        """
        Search in topic name, description, and subject name.
        """
        if not value:
            return queryset
        
        return queryset.filter(
            Q(name__icontains=value) |
            Q(description__icontains=value) |
            Q(subject__name__icontains=value)
        )
