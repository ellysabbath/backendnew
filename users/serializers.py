from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import UserProfile,Library,Leader
from django.contrib.auth.password_validation import validate_password

User = get_user_model()

class UserRegistrationSerializer(serializers.ModelSerializer):
    username = None
    password = serializers.CharField(write_only=True, required=True, validators=[validate_password])
    password2= serializers.CharField(write_only=True, required=True)

    class Meta:
        model = User
        fields = ( 'email', 'password', 'password2','first_name', 'last_name', )
        extra_kwargs = {
            'email': {'required': True, 'allow_blank': False},
            'first_name': {'required': True, 'allow_blank': False},
            'last_name': {'required': True, 'allow_blank': False},
           ' password':{'write_only': True, 'required': True, 'validators': [validate_password]},
        }

    def validate(self, attrs):
        if attrs['password'] != attrs['password2']:
            raise serializers.ValidationError("Passwords do not match.")
        return attrs

    def create(self, validated_data):
        validated_data.pop('password2')
        user = User.objects.create_user(**validated_data)
        UserProfile.objects.create(user=user)  # Create a UserProfile instance
        return user

class UserProfileSerializer(serializers.ModelSerializer):
    profile_completion_percentage = serializers.ReadOnlyField(source='profile.profile_completion_percentage')
    is_profile_complete = serializers.ReadOnlyField(source='profile.is_profile_complete')
    full_name = serializers.ReadOnlyField(source='get_full_name')
    class Meta:
        model = User
        fields = (
            'id', 'email', 'first_name','role', 'last_name', 'full_name',
             'bio', 'profile_picture',
            'is_newsletter_subscribed','website_url',
            'github_url', 'linkedin_url',
            'profile_completion_percentage', 'is_profile_complete','email_verified'
        )
        read_only_fields = ('id', 'email', 'profile_completion_percentage', 'is_profile_complete')

class UserUpdateSerializer(serializers.ModelSerializer):
    class Meta :
        model = User
        fields = ('first_name', 'last_name', 'bio', 'profile_picture', 'is_newsletter_subscribed', 'website_url', 'github_url', 'linkedin_url')
        read_only_fields = ('id','email','created_at','updated_at', 'profile_completion_percentage', 'is_profile_complete')
    def update(self, instance, validated_data):
        user = super().update(instance, validated_data)
        # Recalculate profile completion
        user.profile.calculate_completion_percentage()
        return user


from rest_framework import serializers

class PasswordResetRequestSerializer(serializers.Serializer):
    email = serializers.EmailField(required=True)

class PasswordResetConfirmSerializer(serializers.Serializer):
    token = serializers.CharField(required=True)
    uid = serializers.CharField(required=True)
    new_password = serializers.CharField(required=True, write_only=True)
    new_password_confirm = serializers.CharField(required=True, write_only=True)

    def validate(self, attrs):
        if attrs['new_password'] != attrs['new_password_confirm']:
            raise serializers.ValidationError("Passwords do not match.")
        return attrs

class ChangePasswordSerializer(serializers.Serializer):
    current_password = serializers.CharField(required=True, write_only=True)
    new_password = serializers.CharField(required=True, write_only=True)
    new_password_confirm = serializers.CharField(required=True, write_only=True)

    def validate(self, attrs):
        if attrs['new_password'] != attrs['new_password_confirm']:
            raise serializers.ValidationError("Passwords do not match.")
        return attrs
# ===========================REST CODES ===========================









# serializers.py
from rest_framework import serializers
from .models import DepartmentDistrict, District, Church, Member

# serializers.py
from rest_framework import serializers
from .models import (
    District, DepartmentDistrict, Church, Member, Order, Asset, 
    Participant, Report, ChurchParticipant, ChurchOrder, 
    ChurchAsset, ChurchReport
)
from django.utils import timezone

class DistrictSerializer(serializers.ModelSerializer):
    class Meta:
        model = District
        fields = '__all__'

class DepartmentDistrictSerializer(serializers.ModelSerializer):
    district_name = serializers.CharField(source='district.name', read_only=True)
    
    class Meta:
        model = DepartmentDistrict
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at')

class ChurchSerializer(serializers.ModelSerializer):
    district_name = serializers.CharField(source='district.name', read_only=True)
    
    class Meta:
        model = Church
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at')

class MemberSerializer(serializers.ModelSerializer):
    church_name = serializers.CharField(source='church.name', read_only=True)
    district_name = serializers.CharField(source='church.district.name', read_only=True)
    
    class Meta:
        model = Member
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at')
    
    def validate(self, data):
        if data.get('status') != Member.Status.ACTIVE and not data.get('date_left'):
            data['date_left'] = timezone.now().date()
        return data

class OrderSerializer(serializers.ModelSerializer):
    district_name = serializers.CharField(source='district.name', read_only=True)
    
    class Meta:
        model = Order
        fields = '__all__'
        read_only_fields = ('date_created', 'date_updated')

class AssetSerializer(serializers.ModelSerializer):
    district_name = serializers.CharField(source='district.name', read_only=True)
    
    class Meta:
        model = Asset
        fields = '__all__'
        read_only_fields = ('date_of_analysis', 'date_updated', 'useful_assets')

class ParticipantSerializer(serializers.ModelSerializer):
    district_name = serializers.CharField(source='district.name', read_only=True)
    
    class Meta:
        model = Participant
        fields = '__all__'
        read_only_fields = ('date_joined', 'date_updated')

class ReportSerializer(serializers.ModelSerializer):
    district_name = serializers.CharField(source='district.name', read_only=True)
    report_attachment_url = serializers.SerializerMethodField()
    
    class Meta:
        model = Report
        fields = '__all__'
        read_only_fields = ('date_created', 'date_updated')
    
    def get_report_attachment_url(self, obj):
        if obj.report_attachment:
            return obj.report_attachment.url
        return None

class ChurchParticipantSerializer(serializers.ModelSerializer):
    church_name = serializers.CharField(source='church.name', read_only=True)
    
    class Meta:
        model = ChurchParticipant
        fields = '__all__'
        read_only_fields = ('date_joined', 'date_updated')

class ChurchOrderSerializer(serializers.ModelSerializer):
    church_name = serializers.CharField(source='church.name', read_only=True)
    
    class Meta:
        model = ChurchOrder
        fields = '__all__'
        read_only_fields = ('date_created', 'date_updated')

class ChurchAssetSerializer(serializers.ModelSerializer):
    church_name = serializers.CharField(source='church.name', read_only=True)
    
    class Meta:
        model = ChurchAsset
        fields = '__all__'
        read_only_fields = ('date_of_analysis', 'date_updated', 'useful_assets')

class ChurchReportSerializer(serializers.ModelSerializer):
    church_name = serializers.CharField(source='church.name', read_only=True)
    report_attachment_url = serializers.SerializerMethodField()
    
    class Meta:
        model = ChurchReport
        fields = '__all__'
        read_only_fields = ('date_created', 'date_updated')
    
    def get_report_attachment_url(self, obj):
        if obj.report_attachment:
            return obj.report_attachment.url
        return None
class DistrictSerializer(serializers.ModelSerializer):
    department_district_name = serializers.CharField(source='department_district.name', read_only=True)
    church_count = serializers.SerializerMethodField()
    member_count = serializers.SerializerMethodField()
    
    class Meta:
        model = District
        fields = '__all__'
    
    def get_church_count(self, obj):
        return obj.churches.count()
    
    def get_member_count(self, obj):
        return Member.objects.filter(church__district=obj).count()

class ChurchSerializer(serializers.ModelSerializer):
    district_name = serializers.CharField(source='district.name', read_only=True)
    department_district_name = serializers.CharField(source='district.department_district.name', read_only=True)
    member_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Church
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at')
    
    def get_member_count(self, obj):
        return obj.members.count()
    




# serializers.py
from rest_framework import serializers
from .models import DepartmentChurch

class DepartmentChurchSerializer(serializers.ModelSerializer):
    church_name = serializers.CharField(source='church.name', read_only=True)
    district_name = serializers.CharField(source='church.district.name', read_only=True)
    
    class Meta:
        model = DepartmentChurch
        fields = [
            'id', 
            'church_department_name', 
            'church', 
            'church_name', 
            'district_name',
            'date_created', 
            'date_updated'
        ]
        read_only_fields = ['date_created', 'date_updated']

class DepartmentChurchCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating/updating departments"""
    class Meta:
        model = DepartmentChurch
        fields = ['church_department_name', 'church']


# serializers.py
from rest_framework import serializers
from .models import (
    DepartmentChurch, 
    ChurchDepartmentOrders, 
    MembersChurchDepartments, 
    AssetsChurchDepartments, 
    ReportChurchDepartment
)

# DepartmentChurch Serializers
class DepartmentChurchSerializer(serializers.ModelSerializer):
    church_name = serializers.CharField(source='church.name', read_only=True)
    district_name = serializers.CharField(source='church.district.name', read_only=True)
    
    class Meta:
        model = DepartmentChurch
        fields = [
            'id', 
            'church_department_name', 
            'church', 
            'church_name', 
            'district_name',
            'date_created', 
            'date_updated'
        ]
        read_only_fields = ['date_created', 'date_updated']

class DepartmentChurchCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = DepartmentChurch
        fields = ['church_department_name', 'church']

# ChurchDepartmentOrders Serializers
class ChurchDepartmentOrdersSerializer(serializers.ModelSerializer):
    department_name = serializers.CharField(source='department.church_department_name', read_only=True)
    church_name = serializers.CharField(source='department.church.name', read_only=True)
    
    class Meta:
        model = ChurchDepartmentOrders
        fields = [
            'id',
            'department',
            'department_name',
            'church_name',
            'year',
            'title',
            'order_description',
            'cost',
            'date_created',
            'date_updated'
        ]
        read_only_fields = ['date_created', 'date_updated']

class ChurchDepartmentOrdersCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = ChurchDepartmentOrders
        fields = ['department', 'year', 'title', 'order_description', 'cost']

# MembersChurchDepartments Serializers
class MembersChurchDepartmentsSerializer(serializers.ModelSerializer):
    department_name = serializers.CharField(source='department.church_department_name', read_only=True)
    church_name = serializers.CharField(source='department.church.name', read_only=True)
    full_name = serializers.SerializerMethodField(read_only=True)
    
    class Meta:
        model = MembersChurchDepartments
        fields = [
            'id',
            'department',
            'department_name',
            'church_name',
            'first_name',
            'middle_name',
            'last_name',
            'full_name',
            'role',
            'mobile_number',
            'email',
            'gender',
            'is_active',
            'date_joined',
            'date_updated'
        ]
        read_only_fields = ['date_joined', 'date_updated']
    
    def get_full_name(self, obj):
        if obj.middle_name:
            return f"{obj.first_name} {obj.middle_name} {obj.last_name}"
        return f"{obj.first_name} {obj.last_name}"

class MembersChurchDepartmentsCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = MembersChurchDepartments
        fields = [
            'department',
            'first_name',
            'middle_name',
            'last_name',
            'role',
            'mobile_number',
            'email',
            'gender',
            'is_active'
        ]

# AssetsChurchDepartments Serializers
class AssetsChurchDepartmentsSerializer(serializers.ModelSerializer):
    department_name = serializers.CharField(source='department.church_department_name', read_only=True)
    church_name = serializers.CharField(source='department.church.name', read_only=True)
    total_cost = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    required_cost = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    
    class Meta:
        model = AssetsChurchDepartments
        fields = [
            'id',
            'department',
            'department_name',
            'church_name',
            'assetName',
            'totalOfAssets',
            'usefullAssets',
            'brokenAssets',
            'requiredAssets',
            'costPerEach',
            'total_cost',
            'required_cost',
            'date_created',
            'date_updated'
        ]
        read_only_fields = ['date_created', 'date_updated']

class AssetsChurchDepartmentsCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = AssetsChurchDepartments
        fields = [
            'department',
            'assetName',
            'totalOfAssets',
            'usefullAssets',
            'brokenAssets',
            'requiredAssets',
            'costPerEach'
        ]

# ReportChurchDepartment Serializers
class ReportChurchDepartmentSerializer(serializers.ModelSerializer):
    department_name = serializers.CharField(source='department.church_department_name', read_only=True)
    church_name = serializers.CharField(source='department.church.name', read_only=True)
    
    class Meta:
        model = ReportChurchDepartment
        fields = [
            'id',
            'department',
            'department_name',
            'church_name',
            'year',
            'title',
            'report_type',
            'descriptions',
            'status',
            'cost',
            'comment',
            'date_created',
            'date_updated'
        ]
        read_only_fields = ['date_created', 'date_updated']

class ReportChurchDepartmentCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = ReportChurchDepartment
        fields = [
            'department',
            'year',
            'title',
            'report_type',
            'descriptions',
            'status',
            'cost',
            'comment'
        ]

class DistrictDetailSerializer(serializers.ModelSerializer):
    churches = ChurchSerializer(many=True, read_only=True)
    church_count = serializers.SerializerMethodField()
    member_count = serializers.SerializerMethodField()
    
    class Meta:
        model = District
        fields = '__all__'
    
    def get_church_count(self, obj):
        return obj.churches.count()
    
    def get_member_count(self, obj):
        return Member.objects.filter(church__district=obj).count()

class DepartmentDistrictDetailSerializer(serializers.ModelSerializer):
    districts = DistrictSerializer(many=True, read_only=True)
    district_count = serializers.SerializerMethodField()
    total_church_count = serializers.SerializerMethodField()
    total_member_count = serializers.SerializerMethodField()
    
    class Meta:
        model = DepartmentDistrict
        fields = '__all__'
    
    def get_district_count(self, obj):
        return obj.districts.count()
    
    def get_total_church_count(self, obj):
        return Church.objects.filter(district__department_district=obj).count()
    
    def get_total_member_count(self, obj):
        return Member.objects.filter(church__district__department_district=obj).count()

class MemberSerializer(serializers.ModelSerializer):
    church_name = serializers.CharField(source='church.name', read_only=True)
    district_name = serializers.CharField(source='church.district.name', read_only=True)
    department_district_name = serializers.CharField(source='church.district.department_district.name', read_only=True)
    
    class Meta:
        model = Member
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at')

class ChurchDetailSerializer(serializers.ModelSerializer):
    district_name = serializers.CharField(source='district.name', read_only=True)
    department_district_name = serializers.CharField(source='district.department_district.name', read_only=True)
    members = MemberSerializer(many=True, read_only=True)
    member_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Church
        fields = '__all__'
    
    def get_member_count(self, obj):
        return obj.members.count()
    

# ========================================SUBS===========================
from .models import DepartmentDistrict, District, Church, Member, Order, Asset, Participant, Report
class ParticipantSerializer(serializers.ModelSerializer):
    district_name = serializers.CharField(source='district.name', read_only=True)
    department_district_name = serializers.CharField(source='district.department_district.name', read_only=True)
    
    class Meta:
        model = Participant
        fields = '__all__'
        read_only_fields = ('date_joined', 'date_updated')

# serializers.py
class OrderSerializer(serializers.ModelSerializer):
    district_name = serializers.CharField(source='district.name', read_only=True)
    department_district_name = serializers.CharField(source='district.department_district.name', read_only=True)
    
    # Remove the participants_data field since participants is now a CharField
    # participants_data = ParticipantSerializer(source='participants', many=True, read_only=True)
    
    class Meta:
        model = Order
        fields = '__all__'
        read_only_fields = ('date_created', 'date_updated')
class AssetSerializer(serializers.ModelSerializer):
    district_name = serializers.CharField(source='district.name', read_only=True)
    department_district_name = serializers.CharField(source='district.department_district.name', read_only=True)
    
    class Meta:
        model = Asset
        fields = '__all__'
        read_only_fields = ('date_of_analysis', 'date_updated', 'useful_assets')

class ReportSerializer(serializers.ModelSerializer):
    district_name = serializers.CharField(source='district.name', read_only=True)
    department_district_name = serializers.CharField(source='district.department_district.name', read_only=True)
    
    class Meta:
        model = Report
        fields = '__all__'
        read_only_fields = ('date_created', 'date_updated')

class DistrictDetailSerializer(serializers.ModelSerializer):
    churches = ChurchSerializer(many=True, read_only=True)
    orders = OrderSerializer(many=True, read_only=True)
    assets = AssetSerializer(many=True, read_only=True)
    participants = ParticipantSerializer(many=True, read_only=True)
    reports = ReportSerializer(many=True, read_only=True)
    
    church_count = serializers.SerializerMethodField()
    order_count = serializers.SerializerMethodField()
    asset_count = serializers.SerializerMethodField()
    participant_count = serializers.SerializerMethodField()
    report_count = serializers.SerializerMethodField()
    
    class Meta:
        model = District
        fields = '__all__'
    
    def get_church_count(self, obj):
        return obj.churches.count()
    
    def get_order_count(self, obj):
        return obj.orders.count()
    
    def get_asset_count(self, obj):
        return obj.assets.count()
    
    def get_participant_count(self, obj):
        return obj.participants.count()
    
    def get_report_count(self, obj):
        return obj.reports.count()
    
# =======================================FOR CHURCH=========================================
from .models import DepartmentDistrict, District, Church,Gallery, Member, ChurchOrder, ChurchAsset, ChurchParticipant, ChurchReport
class ChurchParticipantSerializer(serializers.ModelSerializer):
    church_name = serializers.CharField(source='church.name', read_only=True)
    district_name = serializers.CharField(source='church.district.name', read_only=True)
    department_district_name = serializers.CharField(source='church.district.department_district.name', read_only=True)
    
    class Meta:
        model = ChurchParticipant
        fields = '__all__'
        read_only_fields = ('date_joined', 'date_updated')

class ChurchOrderSerializer(serializers.ModelSerializer):
    church_name = serializers.CharField(source='church.name', read_only=True)
    district_name = serializers.CharField(source='church.district.name', read_only=True)
    department_district_name = serializers.CharField(source='church.district.department_district.name', read_only=True)
    
    class Meta:
        model = ChurchOrder
        fields = '__all__'
        read_only_fields = ('date_created', 'date_updated')

class ChurchAssetSerializer(serializers.ModelSerializer):
    church_name = serializers.CharField(source='church.name', read_only=True)
    district_name = serializers.CharField(source='church.district.name', read_only=True)
    department_district_name = serializers.CharField(source='church.district.department_district.name', read_only=True)
    
    class Meta:
        model = ChurchAsset
        fields = '__all__'
        read_only_fields = ('date_of_analysis', 'date_updated', 'useful_assets')

class ChurchReportSerializer(serializers.ModelSerializer):
    church_name = serializers.CharField(source='church.name', read_only=True)
    district_name = serializers.CharField(source='church.district.name', read_only=True)
    department_district_name = serializers.CharField(source='church.district.department_district.name', read_only=True)
    
    class Meta:
        model = ChurchReport
        fields = '__all__'
        read_only_fields = ('date_created', 'date_updated')

class ChurchDetailSerializer(serializers.ModelSerializer):
    members = MemberSerializer(many=True, read_only=True)
    church_orders = ChurchOrderSerializer(many=True, read_only=True)
    church_assets = ChurchAssetSerializer(many=True, read_only=True)
    church_participants = ChurchParticipantSerializer(many=True, read_only=True)
    church_reports = ChurchReportSerializer(many=True, read_only=True)
    
    member_count = serializers.SerializerMethodField()
    order_count = serializers.SerializerMethodField()
    asset_count = serializers.SerializerMethodField()
    participant_count = serializers.SerializerMethodField()
    report_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Church
        fields = '__all__'
    
    def get_member_count(self, obj):
        return obj.members.count()
    
    def get_order_count(self, obj):
        return obj.church_orders.count()
    
    def get_asset_count(self, obj):
        return obj.church_assets.count()
    
    def get_participant_count(self, obj):
        return obj.church_participants.count()
    
    def get_report_count(self, obj):
        return obj.church_reports.count()
    
# ==================================GALARY=============================
class GallerySerializer(serializers.ModelSerializer):
    image_url = serializers.SerializerMethodField()
    
    class Meta:
        model = Gallery
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at')
    
    def get_image_url(self, obj):
        if obj.image:
            return obj.image.url
        return None

# ==================================writings================================
class LibrarySerializer(serializers.ModelSerializer):
    document_url = serializers.SerializerMethodField()
    file_size = serializers.SerializerMethodField()
    file_type = serializers.SerializerMethodField()
    
    class Meta:
        model = Library
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at')
    
    def get_document_url(self, obj):
        if obj.document:
            return obj.document.url
        return None
    
    def get_file_size(self, obj):
        if obj.document:
            try:
                return obj.document.size
            except:
                return None
        return None
    
    def get_file_type(self, obj):
        if obj.document:
            try:
                return obj.document.name.split('.')[-1].upper()
            except:
                return None
        return None
    

# ===================================leader===============================
class LeaderSerializer(serializers.ModelSerializer):
    church_name = serializers.CharField(source='church.name', read_only=True)
    district_name = serializers.CharField(source='church.district.name', read_only=True)
    department_district_name = serializers.CharField(source='church.district.department_district.name', read_only=True)
    full_name = serializers.SerializerMethodField()
    profile_picture_url = serializers.SerializerMethodField()
    years_of_service = serializers.SerializerMethodField()
    
    class Meta:
        model = Leader
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at')
    
    def get_full_name(self, obj):
        return obj.full_name
    
    def get_profile_picture_url(self, obj):
        if obj.profile_picture:
            return obj.profile_picture.url
        return None
    
    def get_years_of_service(self, obj):
        return obj.years_of_service

class LeaderSummarySerializer(serializers.ModelSerializer):
    """Serializer for listing leaders with basic information"""
    full_name = serializers.SerializerMethodField()
    profile_picture_url = serializers.SerializerMethodField()
    church_name = serializers.CharField(source='church.name', read_only=True)
    
    class Meta:
        model = Leader
        fields = [
            'id', 'first_name', 'last_name', 'full_name', 'profile_picture_url',
            'role', 'church_name', 'email', 'phone', 'is_active'
        ]
    
    def get_full_name(self, obj):
        return obj.full_name
    
    def get_profile_picture_url(self, obj):
        if obj.profile_picture:
            return obj.profile_picture.url
        return None






from .models import Comment

class CommentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Comment
        fields = ('id', 'content', 'created_at')  # only expose content and timestamp
        read_only_fields = ('id', 'created_at')



from .models import Events,Announcements
import os

class HeaderImageSerializer(serializers.ModelSerializer):
    image_url = serializers.SerializerMethodField()
    filename = serializers.SerializerMethodField()

    class Meta:
        model = Events
        fields = [
            'id', 'title', 'description', 'image',
            'image_url', 'filename', 'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'image_url', 'filename', 'created_at', 'updated_at'
        ]

    def get_image_url(self, obj):
        if obj.image and hasattr(obj.image, 'url'):
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.image.url)
            return obj.image.url
        return None

    def get_filename(self, obj):
        if obj.image:
            return os.path.basename(obj.image.name)
        return None


class AnnouncementsSerializer(serializers.ModelSerializer):
    class Meta:
        model = Announcements
        fields = ['id', 'date', 'title', 'content']


# =======================//TIMETABLE//==================
from .models import Timetable

class TimetableSerializer(serializers.ModelSerializer):
    class Meta:
        model = Timetable
        fields = ['id', 'date', 'title', 'document']
        read_only_fields = ['date']


# ===============================//BOOKS//========================
from .models import Book

class BookSerializer(serializers.ModelSerializer):
    class Meta:
        model = Book
        fields = ["id", "title", "book_file", "date_uploaded"]

# =================================//MESSAGES//===========================
# messages/serializers.py

from rest_framework import serializers
from .models import Message


class MessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = Message
        fields = '__all__'


# ==============================//treasurer//==================
from rest_framework import serializers
from .models import Treasurer, Income, Expense

class IncomeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Income
        fields = ['id', 'treasurer', 'source', 'amount', 'date']

class ExpenseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Expense
        fields = ['id', 'treasurer', 'purpose', 'amount', 'date']


class TreasurerSerializer(serializers.ModelSerializer):
    incomes = IncomeSerializer(many=True, read_only=True)
    expenses = ExpenseSerializer(many=True, read_only=True)
    amount_collected = serializers.ReadOnlyField()
    amount_used = serializers.ReadOnlyField()
    difference = serializers.ReadOnlyField()
    remainder = serializers.ReadOnlyField()

    class Meta:
        model = Treasurer
        fields = [
            'id', 'district', 'church', 'report_period', 'prepared_by', 'created_at',
            'amount_collected', 'amount_used', 'difference', 'remainder',
            'incomes', 'expenses'
        ]
