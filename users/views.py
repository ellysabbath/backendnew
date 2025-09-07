from django.db import IntegrityError
from rest_framework import status, generics
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import get_user_model
from django.contrib.auth import authenticate
from django.conf import settings
from django.template.loader import render_to_string
from django.core.mail import EmailMessage
from .models import DepartmentDistrict, District, Church, Member, ChurchOrder, ChurchAsset, ChurchParticipant, ChurchReport
from allauth.account.models import EmailConfirmationHMAC, EmailAddress
from django.utils import timezone
from .serializers import (
    UserRegistrationSerializer, UserProfileSerializer, 
    UserUpdateSerializer,    DepartmentDistrictSerializer, DistrictSerializer, ChurchSerializer,
    DistrictDetailSerializer, MemberSerializer, ChurchDetailSerializer,
    DepartmentDistrictDetailSerializer, ChurchOrderSerializer, ChurchAssetSerializer,
    ChurchParticipantSerializer,LeaderSerializer, ChurchReportSerializer,LibrarySerializer
)
from .models import UserProfile
from .models import *
from .serializers import (
   
   
    PasswordResetRequestSerializer,
    PasswordResetConfirmSerializer
)

User = get_user_model()

# views.py
from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework.response import Response
from rest_framework import status
from django.utils import timezone
from .models import CustomUser
from .serializers import UserProfileSerializer,UserUpdateSerializer
from .models import DepartmentDistrict,Gallery, District, Church, Member, Order, Asset, Participant, Report
from .serializers import (
    DepartmentDistrictSerializer, DistrictSerializer, ChurchSerializer,
    DistrictDetailSerializer, MemberSerializer, ChurchDetailSerializer,
    DepartmentDistrictDetailSerializer, OrderSerializer, AssetSerializer,
    ParticipantSerializer, ReportSerializer,GallerySerializer
)

class CustomTokenObtainPairView(TokenObtainPairView):
    def post(self, request, *args, **kwargs):
        email = request.data.get('email')
        password = request.data.get('password')
        
        try:
            user = CustomUser.objects.get(email=email)
        except CustomUser.DoesNotExist:
            return Response({'error': 'Invalid credentials'}, status=status.HTTP_401_UNAUTHORIZED)
            
        if not user.check_password(password):
            return Response({'error': 'Invalid credentials'}, status=status.HTTP_401_UNAUTHORIZED)
            
        # Check if email is verified
        if hasattr(user, 'email_verified') and not user.email_verified:
            return Response({
                'error': 'Please verify your email before logging in',
                'needs_verification': True
            }, status=status.HTTP_401_UNAUTHORIZED)
        
        # Call parent to generate tokens
        response = super().post(request, *args, **kwargs)

        if response.status_code == 200:
            # Add user data to the response
            user_data = UserProfileSerializer(user).data
            response.data['user'] = user_data

            # Update last login
            user.last_login = timezone.now()
            user.save(update_fields=['last_login'])

        return response
class RegisterView(APIView):
    permission_classes = [AllowAny]
    
    def post(self, request):
        """Handle registration"""
        serializer = UserRegistrationSerializer(data=request.data)
        
        if serializer.is_valid():
            try:
                user = serializer.save()
                
                # Send verification email
                self.send_verification_email(user)
                
                return Response({
                    'message': 'Registration successful. Please check your email to verify your account.',
                    'user_id': user.id,
                    'email': user.email
                }, status=status.HTTP_201_CREATED)
                
            except IntegrityError:
                return Response({
                    'error': 'A user with this email already exists.',
                    'email': ['User with this email address already exists.']
                }, status=status.HTTP_400_BAD_REQUEST)
            except Exception as e:
                return Response({
                    'error': 'Registration failed. Please try again.'
                }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    def send_verification_email(self, user):
        """Send email verification using django-allauth"""
        try:
            email_address = EmailAddress.objects.create(
                user=user,
                email=user.email,
                primary=True,
                verified=False
            )
            
            # Create confirmation and get key
            confirmation = EmailConfirmationHMAC(email_address)
            
            # Build activation URL
            activation_url = '{}/verify-email/{}'.format(
                getattr(settings, 'FRONTEND_URL', 'https://iyumbumtaa.web.app/'),
                confirmation.key
            )
        
            # if settings.DEBUG:
            #     print(f"=== EMAIL VERIFICATION URL ===")
            #     print(f"User: {user.email}")
            #     print(f"Verification URL: {activation_url}")
            #     print(f"================================")
            #     return
                
            # Send email
            
            subject = "Verify your account"
            message = render_to_string('email_verification.html', {
                'user': user,
                'activation_url': activation_url,
                'expiry_days': getattr(settings, 'EMAIL_CONFIRMATION_EXPIRE_DAYS', 1),
            })
            
            email = EmailMessage(subject, message, to=[user.email])
            email.content_subtype = "html"
            email.send()
            
        except Exception as e:
            # Log the error but don't fail registration
            print(f"Failed to send verification email: {e}")
            import traceback
            traceback.print_exc()

class VerifyEmailView(APIView):
    permission_classes = (AllowAny,)

    def get(self, request, key):
        try:
            confirmation = EmailConfirmationHMAC.from_key(key)
            if not confirmation :
                return Response({'error': 'Invalid or expired confirmation key'}, status=status.HTTP_400_BAD_REQUEST)

            
            email_address = confirmation.email_address      
           
            
            if email_address.verified:
                return Response({'message': 'Email already verified'}, status=status.HTTP_200_OK)
            
            confirmed  = confirmation.confirm(request)
            if not confirmed:
                return Response({'error': 'Invalid or expired confirmation key'}, status=status.HTTP_400_BAD_REQUEST)
            
            email_address.refresh_from_db()
            
            # Update user profile - Make sure this field exists in your User model
            user = email_address.user
            if hasattr(user, 'email_verified'):
                user.email_verified = True
                user.save()
            
            refresh = RefreshToken.for_user(user)
            
            return Response({
                'message': 'Email verified successfully',
                'refresh': str(refresh),
                'access': str(refresh.access_token),
                'user': UserProfileSerializer(user).data
            }, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
        
class ResendVerificationView(APIView):
    """Resend email verification"""
    permission_classes = [AllowAny]
    
    def post(self, request):
        email = request.data.get('email')
        
        if not email:
            return Response({
                'error': 'Email is required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            user = User.objects.get(email=email)
            
            # Check if already verified
            if hasattr(user, 'email_verified') and user.email_verified:
                return Response({
                    'message': 'Email is already verified'
                }, status=status.HTTP_200_OK)
            
            # Resend verification email
            self.send_verification_email(user)
            
            return Response({
                'message': 'Verification email sent successfully'
            }, status=status.HTTP_200_OK)
            
        except User.DoesNotExist:
            return Response({
                'error': 'User with this email does not exist'
            }, status=status.HTTP_404_NOT_FOUND)
    
    def send_verification_email(self, user):
        """Send email verification using django-allauth"""
        try:
            email_address = EmailAddress.objects.create(
                user=user,
                email=user.email,
                primary=True,
                verified=False
            )
            
            confirmation = EmailConfirmationHMAC(email_address)
            
            activation_url = '{}/verify-email/{}'.format(
                getattr(settings, 'FRONTEND_URL', 'https://iyumbumtaa.web.app/'),
                confirmation.key
            )
            
            subject = "Verify your account"
            message = render_to_string('email_verification.html', {
                'user': user,
                'activation_url': activation_url,
                'expiry_days': getattr(settings, 'EMAIL_CONFIRMATION_EXPIRE_DAYS', 1),
            })
            
            email = EmailMessage(subject, message, to=[user.email])
            email.content_subtype = "html"
            email.send()
            
        except Exception as e:
            print(f"Failed to send verification email: {e}")


class UserProfileView(generics.RetrieveUpdateAPIView):
    serializer_class = UserProfileSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        # Users can only access their own profile unless they're admin
        user_id = self.kwargs.get('user_id')
        if user_id and self.request.user.is_admin():
            return get_object_or_404(CustomUser, id=user_id)
        return self.request.user
    
    def get_serializer_class(self):
        if self.request.method in ['PUT', 'PATCH']:
            return UserUpdateSerializer
        return UserProfileSerializer


class UpdateProfileView(generics.UpdateAPIView):
    serializer_class = UserUpdateSerializer
    permission_classes = [IsAuthenticated]
    
    def get_object(self):
        return self.request.user
    
    def patch(self, request, *args, **kwargs):
        response = super().patch(request, *args, **kwargs)
        if response.status_code == 200:
            response.data = UserProfileSerializer(self.get_object()).data
        return response
    
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def logout_view(request):
    try:
        refresh_token = request.data.get('refresh_token')
        token = RefreshToken(refresh_token)
        token.blacklist()
        return Response({'message': 'Successfully logged out.'})
    except Exception as e:
        return Response({'error': 'Invalid token.'}, status=status.HTTP_400_BAD_REQUEST)





# views.py
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.decorators import api_view, permission_classes
from django.shortcuts import get_object_or_404
from .models import CustomUser
from .serializers import UserProfileSerializer,LeaderSummarySerializer
from .permissions import IsOwnerOrAdmin, IsAdmin

class UserProfileView(generics.RetrieveUpdateAPIView):
    serializer_class = UserProfileSerializer
    permission_classes = [permissions.IsAuthenticated, IsOwnerOrAdmin]

    def get_object(self):
        # Users can only access their own profile unless they're admin
        user_id = self.kwargs.get('user_id')
        if user_id and self.request.user.is_admin():
            return get_object_or_404(CustomUser, id=user_id)
        return self.request.user

class UserListView(generics.ListAPIView):
    serializer_class = UserProfileSerializer
    permission_classes = [permissions.IsAuthenticated, IsAdmin]
    queryset = CustomUser.objects.all()

@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def current_user_data(request):
    """
    API endpoint that returns the current user's data.
    Users can only see their own data unless they're admin.
    """
    user_id = request.query_params.get('user_id')
    
    if user_id and request.user.is_admin():
        # Admin can view any user's data
        user = get_object_or_404(CustomUser, id=user_id)
    else:
        # Regular users can only view their own data
        user = request.user
    
    serializer = UserProfileSerializer(user)
    return Response(serializer.data)

# Example of a model that belongs to a user
class UserContentListView(generics.ListAPIView):
    """
    Example view that shows how to filter content by user
    """
    permission_classes = [permissions.IsAuthenticated, IsOwnerOrAdmin]
    serializer_class = UserRegistrationSerializer  # Replace with your actual serializer
    
    def get_queryset(self):
        user_id = self.kwargs.get('user_id')
        
        if user_id and self.request.user.is_admin():
            # Admin can view any user's content
            queryset = UserRegistrationSerializer.objects.filter(user__id=user_id)
        else:
            # Regular users can only view their own content
            queryset = CustomUser.objects.filter(user=self.request.user)
        
        return queryset
    


# Additional views needed for the URLs
from rest_framework import generics, status
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from .permissions import IsAdmin

class AdminUserDetailView(generics.RetrieveUpdateAPIView):
    serializer_class = UserProfileSerializer
    permission_classes = [IsAuthenticated, IsAdmin]
    queryset = CustomUser.objects.all()
    lookup_field = 'id'

from django.contrib.auth.tokens import default_token_generator
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.utils.encoding import force_bytes, force_str
from django.urls import reverse
from django.core.mail import send_mail
from django.conf import settings
from .serializers import PasswordResetConfirmSerializer,ChangePasswordSerializer,PasswordResetRequestSerializer

class ChangePasswordView(generics.UpdateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = ChangePasswordSerializer
    
    def update(self, request, *args, **kwargs):
        user = request.user
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        data = serializer.validated_data
        
        if not user.check_password(data['current_password']):
            return Response(
                {'error': 'Current password is incorrect'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        user.set_password(data['new_password'])
        user.save()
        return Response({'message': 'Password changed successfully'})

class PasswordResetRequestView(generics.GenericAPIView):
    permission_classes = [AllowAny]
    serializer_class = PasswordResetRequestSerializer
    
    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        email = serializer.validated_data['email']
        
        try:
            user = User.objects.get(email=email)
            
            # Generate password reset token
            token = default_token_generator.make_token(user)
            uid = urlsafe_base64_encode(force_bytes(user.pk))
            
            # Build reset URL
            reset_url = f"{settings.FRONTEND_URL}/password-reset-confirm/{uid}/{token}/"
            
            # Send email
            subject = "Password Reset Request"
            message = f"""
            Hello {user.first_name},
            
            You requested a password reset for your account.
            
            Please click the link below to reset your password:
            {reset_url}
            
            If you didn't request this, please ignore this email.
            
            Thanks,
            The Team
            """
            
            send_mail(
                subject,
                message,
                settings.DEFAULT_FROM_EMAIL,
                [user.email],
                fail_silently=False,
            )
            
            return Response({
                'message': 'Password reset email sent successfully',
                'uid': uid,
                'token': token
            })
            
        except User.DoesNotExist:
            # For security reasons, don't reveal if email exists or not
            return Response({
                'message': 'If that email exists in our system, we have sent a password reset link.'
            })
class PasswordResetConfirmView(generics.GenericAPIView):
    permission_classes = [AllowAny]
    serializer_class = PasswordResetConfirmSerializer

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        data = serializer.validated_data
        uid = data['uid']
        token = data['token']
        new_password = data['new_password']

        try:
            # Decode user ID
            user_id = force_str(urlsafe_base64_decode(uid))
            user = User.objects.get(pk=user_id)

            # Check if token is valid
            if not default_token_generator.check_token(user, token):
                return Response(
                    {'error': 'Invalid or expired reset token'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Set new password
            user.set_password(new_password)
            user.save()

            return Response({'message': 'Password reset successfully'})

        except (TypeError, ValueError, OverflowError, User.DoesNotExist):
            return Response(
                {'error': 'Invalid reset link'},
                status=status.HTTP_400_BAD_REQUEST
            )



# =====================ALL USER LISTS========
from rest_framework import generics, permissions
from .models import CustomUser  # Your User model
from .serializers import UserProfileSerializer

class AllUsersListView(generics.ListAPIView):
    """
    API view to fetch all users.
    """
    permission_classes = [permissions.AllowAny]  # Only authenticated users can access
    queryset = User.objects.all()
    serializer_class = UserProfileSerializer


# =============================CRUD OPERATIONS FOR USER=====================
from rest_framework import viewsets, permissions, status
from rest_framework.response import Response
from .models import CustomUser
from .serializers import UserProfileSerializer

class UserViewSet(viewsets.ModelViewSet):
    """
    API for listing, creating, updating, and deleting users.
    """
    queryset = User.objects.all()
    serializer_class = UserProfileSerializer
    permission_classes = [permissions.AllowAny]  # Admin only if needed

    def create(self, request, *args, **kwargs):
        """
        Override create to handle password hashing.
        """
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        headers = self.get_success_headers(serializer.data)
        return Response(serializer.data, status=status.HTTP_201_CREATED, headers=headers)

    def update(self, request, *args, **kwargs):
        """
        Update user details, optionally handle password.
        """
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        self.perform_update(serializer)
        return Response(serializer.data)

    def destroy(self, request, *args, **kwargs):
        """
        Delete a user
        """
        instance = self.get_object()
        self.perform_destroy(instance)
        return Response(status=status.HTTP_204_NO_CONTENT)

from rest_framework import viewsets, permissions, status
from rest_framework.response import Response
from rest_framework.generics import ListAPIView
from rest_framework.exceptions import NotFound, ValidationError
from django.db.models import Q



from rest_framework import generics, permissions







# =================================district==========================
# views.py
from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from django_filters.rest_framework import DjangoFilterBackend
from .models import DepartmentDistrict, District, Church, Member
from .serializers import (
    DepartmentDistrictSerializer, DistrictSerializer, ChurchSerializer,
    DistrictDetailSerializer, MemberSerializer, ChurchDetailSerializer,
    DepartmentDistrictDetailSerializer
)

class DistrictViewSet(viewsets.ModelViewSet):
    queryset = District.objects.all()
    serializer_class = DistrictSerializer

class DepartmentDistrictViewSet(viewsets.ModelViewSet):
    queryset = DepartmentDistrict.objects.all()
    serializer_class = DepartmentDistrictSerializer
    
    def get_queryset(self):
        queryset = super().get_queryset()
        district_id = self.request.query_params.get('district_id')
        if district_id:
            queryset = queryset.filter(district_id=district_id)
        return queryset

class ChurchViewSet(viewsets.ModelViewSet):
    queryset = Church.objects.all()
    serializer_class = ChurchSerializer
    
    def get_queryset(self):
        queryset = super().get_queryset()
        district_id = self.request.query_params.get('district_id')
        if district_id:
            queryset = queryset.filter(district_id=district_id)
        return queryset

class MemberViewSet(viewsets.ModelViewSet):
    queryset = Member.objects.all()
    serializer_class = MemberSerializer
    
    def get_queryset(self):
        queryset = super().get_queryset()
        church_id = self.request.query_params.get('church_id')
        status = self.request.query_params.get('status')
        
        if church_id:
            queryset = queryset.filter(church_id=church_id)
        if status:
            queryset = queryset.filter(status=status)
        return queryset

class OrderViewSet(viewsets.ModelViewSet):
    queryset = Order.objects.all()
    serializer_class = OrderSerializer
    
    def get_queryset(self):
        queryset = super().get_queryset()
        district_id = self.request.query_params.get('district_id')
        status = self.request.query_params.get('status')
        
        if district_id:
            queryset = queryset.filter(district_id=district_id)
        if status:
            queryset = queryset.filter(status=status)
        return queryset

class AssetViewSet(viewsets.ModelViewSet):
    queryset = Asset.objects.all()
    serializer_class = AssetSerializer
    
    def get_queryset(self):
        queryset = super().get_queryset()
        district_id = self.request.query_params.get('district_id')
        if district_id:
            queryset = queryset.filter(district_id=district_id)
        return queryset

class ParticipantViewSet(viewsets.ModelViewSet):
    queryset = Participant.objects.all()
    serializer_class = ParticipantSerializer
    
    def get_queryset(self):
        queryset = super().get_queryset()
        district_id = self.request.query_params.get('district_id')
        role = self.request.query_params.get('role')
        
        if district_id:
            queryset = queryset.filter(district_id=district_id)
        if role:
            queryset = queryset.filter(role=role)
        return queryset

class ReportViewSet(viewsets.ModelViewSet):
    queryset = Report.objects.all()
    serializer_class = ReportSerializer
    
    def get_queryset(self):
        queryset = super().get_queryset()
        district_id = self.request.query_params.get('district_id')
        report_type = self.request.query_params.get('report_type')
        
        if district_id:
            queryset = queryset.filter(district_id=district_id)
        if report_type:
            queryset = queryset.filter(report_type=report_type)
        return queryset
    
    @action(detail=True, methods=['get'])
    def download(self, request, pk=None):
        report = self.get_object()
        if not report.report_attachment:
            return Response(
                {'error': 'No attachment available for this report'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        try:
            response = FileResponse(
                report.report_attachment.open(),
                as_attachment=True,
                filename=os.path.basename(report.report_attachment.name)
            )
            return response
        except FileNotFoundError:
            return Response(
                {'error': 'File not found'},
                status=status.HTTP_404_NOT_FOUND
            )

class ChurchParticipantViewSet(viewsets.ModelViewSet):
    queryset = ChurchParticipant.objects.all()
    serializer_class = ChurchParticipantSerializer
    
    def get_queryset(self):
        queryset = super().get_queryset()
        church_id = self.request.query_params.get('church_id')
        role = self.request.query_params.get('role')
        
        if church_id:
            queryset = queryset.filter(church_id=church_id)
        if role:
            queryset = queryset.filter(role=role)
        return queryset

class ChurchOrderViewSet(viewsets.ModelViewSet):
    queryset = ChurchOrder.objects.all()
    serializer_class = ChurchOrderSerializer
    
    def get_queryset(self):
        queryset = super().get_queryset()
        church_id = self.request.query_params.get('church_id')
        status = self.request.query_params.get('status')
        
        if church_id:
            queryset = queryset.filter(church_id=church_id)
        if status:
            queryset = queryset.filter(status=status)
        return queryset

class ChurchAssetViewSet(viewsets.ModelViewSet):
    queryset = ChurchAsset.objects.all()
    serializer_class = ChurchAssetSerializer
    
    def get_queryset(self):
        queryset = super().get_queryset()
        church_id = self.request.query_params.get('church_id')
        if church_id:
            queryset = queryset.filter(church_id=church_id)
        return queryset

class ChurchReportViewSet(viewsets.ModelViewSet):
    queryset = ChurchReport.objects.all()
    serializer_class = ChurchReportSerializer
    
    def get_queryset(self):
        queryset = super().get_queryset()
        church_id = self.request.query_params.get('church_id')
        report_type = self.request.query_params.get('report_type')
        
        if church_id:
            queryset = queryset.filter(church_id=church_id)
        if report_type:
            queryset = queryset.filter(report_type=report_type)
        return queryset
    
    @action(detail=True, methods=['get'])
    def download(self, request, pk=None):
        report = self.get_object()
        if not report.report_attachment:
            return Response(
                {'error': 'No attachment available for this report'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        try:
            response = FileResponse(
                report.report_attachment.open(),
                as_attachment=True,
                filename=os.path.basename(report.report_attachment.name)
            )
            return response
        except FileNotFoundError:
            return Response(
                {'error': 'File not found'},
                status=status.HTTP_404_NOT_FOUND
            )

    
# ==========================GALLEY=============================
class GalleryViewSet(viewsets.ModelViewSet):
    queryset = Gallery.objects.all()
    serializer_class = GallerySerializer
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['title', 'description']
    ordering_fields = ['title', 'created_at']
    
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        instance.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
    
    @action(detail=False, methods=['get'])
    def recent(self, request):
        """Get recent gallery items (last 10)"""
        recent_gallery = Gallery.objects.all().order_by('-created_at')[:10]
        serializer = self.get_serializer(recent_gallery, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def stats(self, request):
        """Get gallery statistics"""
        total_items = Gallery.objects.count()
        recent_count = Gallery.objects.filter(created_at__gte=timezone.now() - timezone.timedelta(days=30)).count()
        
        return Response({
            'total_items': total_items,
            'recent_items_last_30_days': recent_count
        })
    


# =======================================writings===========================================
# views.py
from django.http import FileResponse, HttpResponse
from django.shortcuts import get_object_or_404
import os
from urllib.parse import quote
import mimetypes

# ... (keep your existing view classes) ...

class LibraryViewSet(viewsets.ModelViewSet):
    queryset = Library.objects.all()
    serializer_class = LibrarySerializer
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['book_name', 'short_description']
    ordering_fields = ['book_name', 'created_at', 'updated_at']
    
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        instance.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
    
    @action(detail=True, methods=['get'])
    def download(self, request, pk=None):
        """Download a library document"""
        library_item = get_object_or_404(Library, pk=pk)
        
        if not library_item.document:
            return Response({'error': 'Document not found'}, status=status.HTTP_404_NOT_FOUND)
        
        try:
            # Get the file path and open the file
            file_path = library_item.document.path
            file = open(file_path, 'rb')
            
            # Get the filename and determine content type
            filename = os.path.basename(file_path)
            content_type, encoding = mimetypes.guess_type(file_path)
            
            if content_type is None:
                content_type = 'application/octet-stream'
            
            # Create the response with proper headers
            response = FileResponse(file, content_type=content_type)
            response['Content-Disposition'] = f'attachment; filename="{quote(filename)}"'
            response['Content-Length'] = library_item.document.size
            
            return response
            
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    @action(detail=False, methods=['get'])
    def recent(self, request):
        """Get recent library items (last 10)"""
        recent_library = Library.objects.all().order_by('-created_at')[:10]
        serializer = self.get_serializer(recent_library, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def stats(self, request):
        """Get library statistics"""
        total_books = Library.objects.count()
        recent_count = Library.objects.filter(created_at__gte=timezone.now() - timezone.timedelta(days=30)).count()
        
        # Get file type statistics
        pdf_count = Library.objects.filter(document__icontains='.pdf').count()
        doc_count = Library.objects.filter(document__icontains='.doc').count()
        other_count = total_books - (pdf_count + doc_count)
        
        return Response({
            'total_books': total_books,
            'recent_books_last_30_days': recent_count,
            'file_type_stats': {
                'pdf': pdf_count,
                'doc': doc_count,
                'other': other_count
            }
        })


# ========================================leaders=======================
class LeaderViewSet(viewsets.ModelViewSet):
    queryset = Leader.objects.all()
    serializer_class = LeaderSerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['church', 'role', 'is_active', 'marital_status', 'gender']
    search_fields = ['first_name', 'last_name', 'email', 'phone', 'ministry_focus', 'department']
    ordering_fields = ['last_name', 'first_name', 'date_appointed', 'created_at']
    
    def get_serializer_class(self):
        if self.action == 'list':
            return LeaderSummarySerializer
        return LeaderSerializer
    
    def get_queryset(self):
        queryset = Leader.objects.all()
        church_id = self.request.query_params.get('church_id')
        role_filter = self.request.query_params.get('role')
        active_filter = self.request.query_params.get('is_active')
        
        if church_id:
            queryset = queryset.filter(church_id=church_id)
        if role_filter:
            queryset = queryset.filter(role=role_filter)
        if active_filter:
            queryset = queryset.filter(is_active=active_filter.lower() == 'true')
        
        return queryset
    
    @action(detail=False, methods=['get'])
    def active(self, request):
        """Get all active leaders"""
        active_leaders = Leader.objects.filter(is_active=True)
        serializer = self.get_serializer(active_leaders, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def by_role(self, request):
        """Get leaders grouped by role"""
        role = request.query_params.get('role')
        if role:
            leaders = Leader.objects.filter(role=role, is_active=True)
        else:
            leaders = Leader.objects.filter(is_active=True)
        
        serializer = self.get_serializer(leaders, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def stats(self, request):
        """Get leader statistics"""
        total_leaders = Leader.objects.count()
        active_leaders = Leader.objects.filter(is_active=True).count()
        inactive_leaders = total_leaders - active_leaders
        
        # Count by role
        role_stats = {}
        for role_value, role_display in Leader.LeaderRole.choices:
            count = Leader.objects.filter(role=role_value, is_active=True).count()
            if count > 0:
                role_stats[role_display] = count
        
        # Count by church
        church_stats = {}
        churches = Church.objects.all()
        for church in churches:
            count = Leader.objects.filter(church=church, is_active=True).count()
            if count > 0:
                church_stats[church.name] = count
        
        return Response({
            'total_leaders': total_leaders,
            'active_leaders': active_leaders,
            'inactive_leaders': inactive_leaders,
            'by_role': role_stats,
            'by_church': church_stats
        })
    
    @action(detail=True, methods=['post'])
    def deactivate(self, request, pk=None):
        """Deactivate a leader"""
        leader = get_object_or_404(Leader, pk=pk)
        leader.is_active = False
        leader.save()
        return Response({'status': 'leader deactivated'})
    
    @action(detail=True, methods=['post'])
    def activate(self, request, pk=None):
        """Activate a leader"""
        leader = get_object_or_404(Leader, pk=pk)
        leader.is_active = True
        leader.save()
        return Response({'status': 'leader activated'})
    
    @action(detail=True, methods=['get'])
    def profile(self, request, pk=None):
        """Get detailed leader profile"""
        leader = get_object_or_404(Leader, pk=pk)
        serializer = LeaderSerializer(leader)
        return Response(serializer.data)
    
# views.py
from rest_framework import viewsets
from rest_framework.permissions import AllowAny
from .models import DepartmentChurch
from .serializers import DepartmentChurchSerializer, DepartmentChurchCreateSerializer

class DepartmentChurchViewSet(viewsets.ModelViewSet):
    queryset = DepartmentChurch.objects.all().select_related('church', 'church__district')
    permission_classes = [AllowAny]  # Allow anyone to access without authentication
    
    def get_serializer_class(self):
        # Use different serializer for create/update vs read
        if self.action in ['create', 'update', 'partial_update']:
            return DepartmentChurchCreateSerializer
        return DepartmentChurchSerializer
    
    def get_queryset(self):
        """Allow filtering by church ID"""
        queryset = super().get_queryset()
        church_id = self.request.query_params.get('church_id')
        if church_id:
            queryset = queryset.filter(church_id=church_id)
        return queryset
    
# views.py
from rest_framework import viewsets
from rest_framework.permissions import AllowAny
from .models import (
    DepartmentChurch, 
    ChurchDepartmentOrders, 
    MembersChurchDepartments, 
    AssetsChurchDepartments, 
    ReportChurchDepartment
)
from .serializers import (
    DepartmentChurchSerializer, DepartmentChurchCreateSerializer,
    ChurchDepartmentOrdersSerializer, ChurchDepartmentOrdersCreateSerializer,
    MembersChurchDepartmentsSerializer, MembersChurchDepartmentsCreateSerializer,
    AssetsChurchDepartmentsSerializer, AssetsChurchDepartmentsCreateSerializer,
    ReportChurchDepartmentSerializer, ReportChurchDepartmentCreateSerializer
)

# DepartmentChurch ViewSet
class DepartmentChurchViewSet(viewsets.ModelViewSet):
    queryset = DepartmentChurch.objects.all().select_related('church', 'church__district')
    permission_classes = [AllowAny]
    
    def get_serializer_class(self):
        if self.action in ['create', 'update', 'partial_update']:
            return DepartmentChurchCreateSerializer
        return DepartmentChurchSerializer
    
    def get_queryset(self):
        queryset = super().get_queryset()
        church_id = self.request.query_params.get('church_id')
        if church_id:
            queryset = queryset.filter(church_id=church_id)
        return queryset

# ChurchDepartmentOrders ViewSet
class ChurchDepartmentOrdersViewSet(viewsets.ModelViewSet):
    queryset = ChurchDepartmentOrders.objects.all().select_related('department', 'department__church')
    permission_classes = [AllowAny]
    
    def get_serializer_class(self):
        if self.action in ['create', 'update', 'partial_update']:
            return ChurchDepartmentOrdersCreateSerializer
        return ChurchDepartmentOrdersSerializer
    
    def get_queryset(self):
        queryset = super().get_queryset()
        department_id = self.request.query_params.get('department_id')
        if department_id:
            queryset = queryset.filter(department_id=department_id)
        return queryset

# MembersChurchDepartments ViewSet
class MembersChurchDepartmentsViewSet(viewsets.ModelViewSet):
    queryset = MembersChurchDepartments.objects.all().select_related('department', 'department__church')
    permission_classes = [AllowAny]
    
    def get_serializer_class(self):
        if self.action in ['create', 'update', 'partial_update']:
            return MembersChurchDepartmentsCreateSerializer
        return MembersChurchDepartmentsSerializer
    
    def get_queryset(self):
        queryset = super().get_queryset()
        department_id = self.request.query_params.get('department_id')
        role = self.request.query_params.get('role')
        is_active = self.request.query_params.get('is_active')
        
        if department_id:
            queryset = queryset.filter(department_id=department_id)
        if role:
            queryset = queryset.filter(role=role)
        if is_active is not None:
            queryset = queryset.filter(is_active=is_active.lower() == 'true')
        
        return queryset

# AssetsChurchDepartments ViewSet
class AssetsChurchDepartmentsViewSet(viewsets.ModelViewSet):
    queryset = AssetsChurchDepartments.objects.all().select_related('department', 'department__church')
    permission_classes = [AllowAny]
    
    def get_serializer_class(self):
        if self.action in ['create', 'update', 'partial_update']:
            return AssetsChurchDepartmentsCreateSerializer
        return AssetsChurchDepartmentsSerializer
    
    def get_queryset(self):
        queryset = super().get_queryset()
        department_id = self.request.query_params.get('department_id')
        if department_id:
            queryset = queryset.filter(department_id=department_id)
        return queryset

# ReportChurchDepartment ViewSet
class ReportChurchDepartmentViewSet(viewsets.ModelViewSet):
    queryset = ReportChurchDepartment.objects.all().select_related('department', 'department__church')
    permission_classes = [AllowAny]
    
    def get_serializer_class(self):
        if self.action in ['create', 'update', 'partial_update']:
            return ReportChurchDepartmentCreateSerializer
        return ReportChurchDepartmentSerializer
    
    def get_queryset(self):
        queryset = super().get_queryset()
        department_id = self.request.query_params.get('department_id')
        year = self.request.query_params.get('year')
        report_type = self.request.query_params.get('report_type')
        status = self.request.query_params.get('status')
        
        if department_id:
            queryset = queryset.filter(department_id=department_id)
        if year:
            queryset = queryset.filter(year=year)
        if report_type:
            queryset = queryset.filter(report_type=report_type)
        if status:
            queryset = queryset.filter(status=status)
        
        return queryset




# =================================//COMMENTS//====================
from rest_framework.permissions import IsAuthenticatedOrReadOnly
from .models import Comment
from .serializers import CommentSerializer
from rest_framework import viewsets
class CommentViewSet(viewsets.ModelViewSet):
    queryset = Comment.objects.all()
    serializer_class = CommentSerializer
    permission_classes = [AllowAny]

# ===============================//EVENTS//=========================
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.exceptions import NotFound
from django.http import Http404
from django.conf import settings
from .models import Events
from .serializers import HeaderImageSerializer
from rest_framework.permissions import AllowAny

class HeaderImageListCreateAPIView(generics.ListCreateAPIView):
    queryset = Events.objects.all().order_by('-created_at')
    serializer_class = HeaderImageSerializer
    parser_classes = [MultiPartParser, FormParser]
    permission_classes = [AllowAny]  # Allow anyone to access

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['request'] = self.request
        return context

    def perform_create(self, serializer):
        serializer.save()

    def list(self, request, *args, **kwargs):
        # Get the normal response
        response = super().list(request, *args, **kwargs)

        # If DEBUG=False, modify the image URLs to be absolute
        if not settings.DEBUG:
            for item in response.data:
                if 'image_url' in item and item['image_url']:
                    # Convert relative URL to absolute URL
                    if not item['image_url'].startswith(('http://', 'https://')):
                        item['image_url'] = request.build_absolute_uri(item['image_url'])

        return response


class HeaderImageRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Events.objects.all()
    serializer_class = HeaderImageSerializer
    parser_classes = [MultiPartParser, FormParser]
    lookup_field = 'pk'
    permission_classes = [AllowAny]  # Allow anyone to access

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['request'] = self.request
        return context

    def retrieve(self, request, *args, **kwargs):
        try:
            instance = self.get_object()
            serializer = self.get_serializer(instance)
            data = serializer.data

            # If DEBUG=False, modify the image URL to be absolute
            if not settings.DEBUG and 'image_url' in data and data['image_url']:
                if not data['image_url'].startswith(('http://', 'https://')):
                    data['image_url'] = request.build_absolute_uri(data['image_url'])

            return Response(data)
        except Http404:
            raise NotFound("EVENT image not found")

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        instance = self.get_object()

        # Handle image removal if image field is empty
        if 'image' in request.data and not request.data['image']:
            request.data.pop('image')

        serializer = self.get_serializer(
            instance,
            data=request.data,
            partial=partial
        )
        serializer.is_valid(raise_exception=True)
        self.perform_update(serializer)

        # Get the updated data
        response_data = serializer.data

        # If DEBUG=False, modify the image URL to be absolute
        if not settings.DEBUG and 'image_url' in response_data and response_data['image_url']:
            if not response_data['image_url'].startswith(('http://', 'https://')):
                response_data['image_url'] = request.build_absolute_uri(response_data['image_url'])

        if getattr(instance, '_prefetched_objects_cache', None):
            instance._prefetched_objects_cache = {}

        return Response(response_data)

    def destroy(self, request, *args, **kwargs):
        try:
            instance = self.get_object()
            self.perform_destroy(instance)
            return Response(
                {'message': 'Header image deleted successfully'},
                status=status.HTTP_204_NO_CONTENT
            )
        except Http404:
            return Response(
                {'error': 'Header image not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        



# ============================================//ANNOUNCEMENTS//===================
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import AllowAny
from django.shortcuts import get_object_or_404

from .models import Announcements
from .serializers import AnnouncementsSerializer

class AnnouncementsDetailAPIView(APIView):
    permission_classes = [AllowAny]

    def get_object(self, pk):
        return get_object_or_404(Announcements, pk=pk)

    def get(self, request, pk):
        announcement = self.get_object(pk)
        serializer = AnnouncementsSerializer(announcement)
        return Response(serializer.data)

    def put(self, request, pk):
        announcement = self.get_object(pk)
        serializer = AnnouncementsSerializer(announcement, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        announcement = self.get_object(pk)
        announcement.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

class AnnouncementsListCreateAPIView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        announcements = Announcements.objects.all()
        serializer = AnnouncementsSerializer(announcements, many=True)
        return Response(serializer.data)

    def post(self, request):
        serializer = AnnouncementsSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)



# ==========================//TIMETABLE//=======================================
from django.shortcuts import get_object_or_404
from django.http import FileResponse
from .models import Timetable
from .serializers import TimetableSerializer

class TimetableListCreateAPIView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        timetables = Timetable.objects.all()
        serializer = TimetableSerializer(timetables, many=True)
        return Response(serializer.data)

    def post(self, request):
        serializer = TimetableSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class TimetableDetailAPIView(APIView):
    permission_classes = [AllowAny]

    def get_object(self, pk):
        return get_object_or_404(Timetable, pk=pk)

    def get(self, request, pk):
        timetable = self.get_object(pk)
        serializer = TimetableSerializer(timetable)
        return Response(serializer.data)

    def put(self, request, pk):
        timetable = self.get_object(pk)
        serializer = TimetableSerializer(timetable, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        timetable = self.get_object(pk)
        if timetable.document:
            timetable.document.delete(save=False)
        timetable.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class TimetableDownloadAPIView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, pk):
        timetable = get_object_or_404(Timetable, pk=pk)
        if not timetable.document:
            return Response({"error": "No document uploaded"}, status=status.HTTP_404_NOT_FOUND)
        response = FileResponse(timetable.document.open('rb'), as_attachment=True, filename=timetable.document.name.split("/")[-1])
        return response



# =====================================//BOOKS=======================
import os
from django.http import FileResponse, Http404
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework import status
from .models import Book
from .serializers import BookSerializer


class BookViewSet(viewsets.ModelViewSet):
    queryset = Book.objects.all().order_by("-date_uploaded")
    serializer_class = BookSerializer

    # Custom action for downloading
    @action(detail=True, methods=["get"])
    def download(self, request, pk=None):
        book = self.get_object()
        file_path = book.book_file.path
        if os.path.exists(file_path):
            return FileResponse(open(file_path, "rb"), as_attachment=True, filename=os.path.basename(file_path))
        raise Http404("File not found")


# =========================//MESSAGES//===========================
# messages/views.py

from rest_framework import viewsets, permissions
from .models import Message
from .serializers import MessageSerializer
from django.core.mail import send_mass_mail
from django.contrib.auth import get_user_model

from rest_framework import viewsets, permissions
from django.core.mail import send_mass_mail
from django.contrib.auth import get_user_model
from .models import Message
from .serializers import MessageSerializer

class MessageViewSet(viewsets.ModelViewSet):
    queryset = Message.objects.all().order_by('-created_at')
    serializer_class = MessageSerializer
    permission_classes = [permissions.AllowAny]  # Allow public access

    def perform_create(self, serializer):
        # Save message (no sender as ForeignKey)
        message = serializer.save()

        # Optionally send email to all users (if you want to keep this part)
        User = get_user_model()
        recipient_list = list(User.objects.values_list('email', flat=True))

        send_mass_mail(((
            f"New Message from {message.sender_name}: {message.subject or '(No subject)'}",
            message.body,
            'no-reply@example.com',  # use fixed sender email
            recipient_list,
        ),), fail_silently=False)


# ===============================//TRASURE//=====================
from rest_framework import viewsets
from rest_framework.decorators import action
from django.shortcuts import get_object_or_404
from .models import Treasurer, Income, Expense
from .serializers import TreasurerSerializer, IncomeSerializer, ExpenseSerializer

class TreasurerViewSet(viewsets.ModelViewSet):
    queryset = Treasurer.objects.prefetch_related('incomes', 'expenses').all()
    serializer_class = TreasurerSerializer

    @action(detail=True, methods=['get'], url_path='download_pdf')
    def download_pdf(self, request, pk=None):
        treasurer = get_object_or_404(Treasurer.objects.prefetch_related('incomes', 'expenses'), pk=pk)
        pdf_response = treasurer.generate_report_pdf()
        return pdf_response

class IncomeViewSet(viewsets.ModelViewSet):
    queryset = Income.objects.all()
    serializer_class = IncomeSerializer

class ExpenseViewSet(viewsets.ModelViewSet):
    queryset = Expense.objects.all()
    serializer_class = ExpenseSerializer
