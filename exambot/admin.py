from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.utils.translation import gettext_lazy as _
from .models import (
    User, Subject, Topic, Question, 
    QuestionPaper, QuestionPaperSection, SectionQuestion
)


class CustomUserAdmin(UserAdmin):
    """Custom User Admin"""
    model = User
    list_display = ('email', 'first_name', 'last_name', 'user_type', 'is_staff', 'is_active')
    list_filter = ('user_type', 'is_staff', 'is_active')
    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        (_('Personal info'), {'fields': ('first_name', 'last_name')}),
        (_('Permissions'), {
            'fields': ('user_type', 'is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions'),
        }),
        (_('Important dates'), {'fields': ('last_login', 'date_joined')}),
    )
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'password1', 'password2', 'user_type', 'is_staff', 'is_active')}
        ),
    )
    search_fields = ('email', 'first_name', 'last_name')
    ordering = ('email',)


class SubjectAdmin(admin.ModelAdmin):
    list_display = ('name', 'created_at', 'updated_at')
    search_fields = ('name', 'description')
    list_filter = ('created_at',)


class TopicAdmin(admin.ModelAdmin):
    list_display = ('name', 'subject', 'created_at')
    list_filter = ('subject', 'created_at')
    search_fields = ('name', 'description', 'subject__name')
    raw_id_fields = ('subject',)


class QuestionAdmin(admin.ModelAdmin):
    list_display = ('text', 'question_type', 'difficulty', 'topic', 'marks', 'created_by')
    list_filter = ('question_type', 'difficulty', 'topic__subject', 'created_at')
    search_fields = ('text', 'topic__name', 'topic__subject__name')
    raw_id_fields = ('topic', 'created_by')
    date_hierarchy = 'created_at'


class QuestionPaperSectionInline(admin.TabularInline):
    model = QuestionPaperSection
    extra = 1
    show_change_link = True


class QuestionPaperAdmin(admin.ModelAdmin):
    list_display = ('title', 'subject', 'total_marks', 'duration_minutes', 'created_by', 'created_at')
    list_filter = ('subject', 'created_at', 'created_by')
    search_fields = ('title', 'description', 'subject__name')
    raw_id_fields = ('subject', 'created_by', 'topics')
    inlines = [QuestionPaperSectionInline]
    date_hierarchy = 'created_at'


class SectionQuestionInline(admin.TabularInline):
    model = SectionQuestion
    extra = 1
    raw_id_fields = ('question',)


class QuestionPaperSectionAdmin(admin.ModelAdmin):
    list_display = ('title', 'question_paper', 'order')
    list_filter = ('question_paper__subject',)
    search_fields = ('title', 'question_paper__title')
    raw_id_fields = ('question_paper',)
    inlines = [SectionQuestionInline]
    ordering = ('question_paper', 'order')


# Register models
admin.site.register(User, CustomUserAdmin)
admin.site.register(Subject, SubjectAdmin)
admin.site.register(Topic, TopicAdmin)
admin.site.register(Question, QuestionAdmin)
admin.site.register(QuestionPaper, QuestionPaperAdmin)
admin.site.register(QuestionPaperSection, QuestionPaperSectionAdmin)
