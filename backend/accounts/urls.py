# accounts/urls.py
from django.urls import path
from .views import (
    CustomTokenObtainPairView,
    LoginView,
    LogoutView,
    RefreshTokenView,
    CheckAuthView,
    RegisterView,
    UserProfileView,
)

urlpatterns = [
    # Login/logout avec cookies
    path('login/', LoginView.as_view(), name='login'),
    path('logout/', LogoutView.as_view(), name='logout'),
    path('refresh/', RefreshTokenView.as_view(), name='refresh_token'),
    path('check-auth/', CheckAuthView.as_view(), name='check_auth'),
    
    # Routes standards
    path('register/', RegisterView.as_view(), name='register'),
    path('profile/', UserProfileView.as_view(), name='profile'),
]