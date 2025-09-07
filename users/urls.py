from django.urls import path, include
from rest_framework_simplejwt.views import TokenRefreshView
from . import views
from .views import UserContentListView, AllUsersListView
from rest_framework.routers import DefaultRouter
from .views import UserViewSet

router = DefaultRouter()
router.register(r'users', UserViewSet, basename='users')

urlpatterns = [
    # Authentication endpoints
    path('register/', views.RegisterView.as_view(), name='register'),
    path('login/', views.CustomTokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('logout/', views.logout_view, name='logout'),

    # Email verification endpoints
    path('verify-email/<str:key>/', views.VerifyEmailView.as_view(), name='verify_email'),
    path('resend-verification/', views.ResendVerificationView.as_view(), name='resend_verification'),

    # User profile endpoints
    path('profile/', views.UserProfileView.as_view(), name='user_profile'),
    path('profile/update/', views.UpdateProfileView.as_view(), name='update_profile'),
    path('users/<int:user_id>/content/', UserContentListView.as_view(), name='user-content'),

    # Admin-only endpoints
    path('admin/users/', views.UserListView.as_view(), name='user_list'),
    path('admin/users/<str:user_id>/', views.AdminUserDetailView.as_view(), name='admin_user_detail'),

    # Current user data
    path('current-user/', views.current_user_data, name='current_user_data'),
    path('users/all/', AllUsersListView.as_view(), name='all-users'),

    # Password management endpoints
    path('password/change/', views.ChangePasswordView.as_view(), name='change_password'),
    path('password/reset/', views.PasswordResetRequestView.as_view(), name='password_reset_request'),
    path('password/reset/confirm/', views.PasswordResetConfirmView.as_view(), name='password_reset_confirm'),

    # Include router URLs at the end
    path('', include(router.urls)),
]
