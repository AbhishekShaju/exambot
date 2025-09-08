from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import (
    TokenRefreshView,
    TokenVerifyView,
)
from . import views

# Create a router for our API views
router = DefaultRouter()
router.register(r'subjects', views.SubjectViewSet, basename='subject')
router.register(r'topics', views.TopicViewSet, basename='topic')
router.register(r'questions', views.QuestionViewSet, basename='question')
router.register(r'question-papers', views.QuestionPaperViewSet, basename='questionpaper')
router.register(r'ai-prompt-templates', views.AIPromptTemplateViewSet, basename='aiprompttemplate')

app_name = 'exambot'

urlpatterns = [
    # Authentication
    path('token/', views.CustomTokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('token/verify/', TokenVerifyView.as_view(), name='token_verify'),
    path('register/', views.register_user, name='register'),
    
    # API views
    path('', include(router.urls)),
    
    # List views (not covered by ViewSets)
    path('subjects/', views.SubjectListCreateView.as_view(), name='subject-list'),
    path('topics/', views.TopicListCreateView.as_view(), name='topic-list'),
    path('questions/', views.QuestionListCreateView.as_view(), name='question-list'),
    path('question-papers/', views.QuestionPaperListCreateView.as_view(), name='questionpaper-list'),
    
    # Special endpoints
    path('generate-question-paper/', views.GenerateQuestionPaperView.as_view(), name='generate-question-paper'),
    path('question-papers/<int:pk>/generate-pdf/', views.GenerateQuestionPaperPDFView.as_view(), name='generate-question-paper-pdf'),
    
    # Admin endpoints
    path('admin/dashboard/', views.AdminDashboardView.as_view(), name='admin-dashboard'),
    path('admin/users/', views.AdminUserManagementView.as_view(), name='admin-users'),
    path('admin/users/<int:user_id>/', views.AdminUserManagementView.as_view(), name='admin-user-detail'),
    path('admin/activity-logs/', views.ActivityLogView.as_view(), name='admin-activity-logs'),
    
    # Test endpoints
    path('test-gemini/', views.test_gemini_api, name='test-gemini'),
]
