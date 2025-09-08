"""
URL configuration for exambot_backend project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
"""
from django.contrib import admin
from django.urls import path, include, re_path
from django.conf import settings
from django.conf.urls.static import static
from rest_framework import permissions
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
    TokenVerifyView,
)

# Try to import drf-yasg for API documentation
try:
    from drf_yasg.views import get_schema_view
    from drf_yasg import openapi
    
    # Swagger/OpenAPI schema view
    schema_view = get_schema_view(
       openapi.Info(
          title="ExamBot API",
          default_version='v1',
          description="API for AI-Based Exam Question Paper Generator",
          terms_of_service="https://www.yourapp.com/terms/",
          contact=openapi.Contact(email="contact@exambot.local"),
          license=openapi.License(name="MIT License"),
       ),
       public=True,
       permission_classes=(permissions.AllowAny,),
    )
    HAS_DRF_YASG = True
except ImportError:
    HAS_DRF_YASG = False

# JWT Authentication URLs
jwt_auth_patterns = [
    path('token/obtain/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('token/verify/', TokenVerifyView.as_view(), name='token_verify'),
]

# API URL patterns
api_patterns = [
    # API v1
    path('v1/', include('exambot.urls')),
    
    # Authentication
    path('auth/', include(jwt_auth_patterns)),
]

urlpatterns = [
    # Admin site
    path('admin/', admin.site.urls),
    
    # API
    path('api/', include(api_patterns)),
]

# Add API documentation URLs if drf-yasg is available
if HAS_DRF_YASG:
    urlpatterns += [
        path('swagger<format>/', schema_view.without_ui(cache_timeout=0), name='schema-json'),
        path('swagger/', schema_view.with_ui('swagger', cache_timeout=0), name='schema-swagger-ui'),
        path('redoc/', schema_view.with_ui('redoc', cache_timeout=0), name='schema-redoc'),
    ]

# Serve media files in development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
