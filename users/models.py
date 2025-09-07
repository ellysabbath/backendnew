# models.py
from django.db import models
from django.contrib.auth.models import AbstractUser, BaseUserManager
import uuid

def generate_user_id():
    return str(uuid.uuid4())

class CustomUserManager(BaseUserManager):
    """Custom user manager for email-based authentication"""
    
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError('The Email field must be set')
        
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user
    
    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('role', 'admin')  # Set default role for superuser
        
        if extra_fields.get('is_staff') is not True:
            raise ValueError('Superuser must have is_staff=True.')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Superuser must have is_superuser=True.')
        
        return self.create_user(email, password, **extra_fields)

class CustomUser(AbstractUser):
    # Role choices
    class Role(models.TextChoices):
        USER = 'user', 'User'
        EDITOR = 'editor', 'Editor'
        ADMIN = 'admin', 'Admin'
    
    username = None  # Disable username field
    id = models.CharField(max_length=36, primary_key=True, default=generate_user_id, editable=False)
    
    email = models.EmailField(unique=True)
    profile_picture = models.ImageField(upload_to='profile_pictures/', blank=True, null=True)
    bio = models.TextField(blank=True, max_length=500, null=True)
    is_newsletter_subscribed = models.BooleanField(default=False)
    
    # Add role field
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.USER)
    
    linkedin_url = models.URLField(blank=True, null=True)
    github_url = models.URLField(blank=True, null=True)
    website_url = models.URLField(blank=True, null=True)

    email_verified = models.BooleanField(default=False)
    
    # Fix the reverse accessor clash by adding related_name
    groups = models.ManyToManyField(
        'auth.Group',
        verbose_name='groups',
        blank=True,
        help_text='The groups this user belongs to.',
        related_name='customuser_set',
        related_query_name='customuser',
    )
    user_permissions = models.ManyToManyField(
        'auth.Permission',
        verbose_name='user permissions',
        blank=True,
        help_text='Specific permissions for this user.',
        related_name='customuser_set',
        related_query_name='customuser',
    )
    
    # Add the custom manager
    objects = CustomUserManager()
    
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['first_name', 'last_name']  # Remove 'username' from here!

    def __str__(self):
        return f'{self.first_name} {self.last_name} ({self.email})'
    
    def save(self, *args, **kwargs):
        if not self.pk:
            self.id = generate_user_id()
        super().save(*args, **kwargs)
    
    def get_full_name(self):
        return f'{self.first_name} {self.last_name}'
    
    # Role-based permission methods
    def is_admin(self):
        return self.role == self.Role.ADMIN or self.is_superuser
    
    def is_editor(self):
        return self.role == self.Role.EDITOR or self.is_admin()
    
    def is_user(self):
        return self.role == self.Role.USER
    















    # ===========================MAIN MODELS===============================



class District(models.Model):
    """Model representing a top-level district that contains multiple churches"""
    name = models.CharField(max_length=100, unique=True)
    # Removed the ForeignKey to DepartmentDistrict
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['name']
        verbose_name = 'District'
        verbose_name_plural = 'Districts'
    
    def __str__(self):
        return self.name
    




class DepartmentDistrict(models.Model):
    """Model representing a department district that exists WITHIN a main district"""
    name = models.CharField(max_length=100)
    district = models.ForeignKey( 
        District,
        on_delete=models.CASCADE,
        related_name='department_districts',
        verbose_name='Main District',
        null=True,
    )
   
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['name']
        verbose_name = 'Department District'
        verbose_name_plural = 'Department Districts'
        unique_together = ['name', 'district']  # Name must be unique within a District
    
    def __str__(self):
        return f"{self.name} ({self.district.name})"  # Reflects the new hierarchy



class Church(models.Model):
    """Model representing a church that belongs to a district"""
    name = models.CharField(max_length=200)
    district = models.ForeignKey(
        District, 
        on_delete=models.CASCADE, 
        related_name='churches',
        verbose_name='District'
    )
    address = models.TextField(blank=True, null=True)
    pastor_name = models.CharField(max_length=100, blank=True, null=True)
    contact_email = models.EmailField(blank=True, null=True)
    contact_phone = models.CharField(max_length=20, blank=True, null=True)
    established_date = models.DateField(blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['name']
        verbose_name = 'Church'
        verbose_name_plural = 'Churches'
        unique_together = ['name', 'district']  # Prevent duplicate church names in same district
    
    def __str__(self):
        return f"{self.name} ({self.district.name})"
    

class DepartmentChurch(models.Model):
    """Model representing a department within a church"""
    church_department_name = models.CharField(max_length=200)
    church = models.ForeignKey(
        Church,
        on_delete=models.CASCADE,
        related_name='departments',
        verbose_name='Church'
    )

    date_created = models.DateTimeField(auto_now_add=True)
    date_updated = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['church_department_name']
        verbose_name = 'Church Department'
        verbose_name_plural = 'Church Departments'
        unique_together = ['church_department_name', 'church']  # Prevent duplicate department names in same church
    
    def __str__(self):
        return f"{self.church_department_name} - {self.church.name}"


class ChurchDepartmentOrders(models.Model):
    """Model representing orders made by church departments"""
    department = models.ForeignKey(
        DepartmentChurch,
        on_delete=models.CASCADE,
        related_name='orders',
        verbose_name='Department'
    )
    year = models.PositiveIntegerField()
    title = models.CharField(max_length=200)
    order_description = models.TextField()
    cost = models.DecimalField(max_digits=10, decimal_places=2)
    date_created = models.DateTimeField(auto_now_add=True)
    date_updated = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-year', 'title']
        verbose_name = 'Department Order'
        verbose_name_plural = 'Department Orders'
        unique_together = ['department', 'year', 'title']
    
    def __str__(self):
        return f"{self.title} - {self.department} ({self.year})"
    

class MembersChurchDepartments(models.Model):
    """Model representing members of church departments"""
    
    GENDER_CHOICES = [
        ('M', 'Male'),
        ('F', 'Female'),
        ('O', 'Other'),
    ]
    
    ROLE_CHOICES = [
        ('leader', 'Leader'),
        ('assistant_leader', 'Assistant Leader'),
        ('member', 'Member'),
        ('volunteer', 'Volunteer'),
        ('coordinator', 'Coordinator'),
    ]
    
    department = models.ForeignKey(
        DepartmentChurch,
        on_delete=models.CASCADE,
        related_name='members',
        verbose_name='Department'
    )
    first_name = models.CharField(max_length=100)
    middle_name = models.CharField(max_length=100, blank=True, null=True)
    last_name = models.CharField(max_length=100)
    role = models.CharField(max_length=50, choices=ROLE_CHOICES, default='member')
    mobile_number = models.CharField(max_length=20, blank=True, null=True)
    email = models.EmailField(blank=True, null=True)
    gender = models.CharField(max_length=1, choices=GENDER_CHOICES)
    is_active = models.BooleanField(default=True)
    date_joined = models.DateField(auto_now_add=True)
    date_updated = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['last_name', 'first_name']
        verbose_name = 'Department Member'
        verbose_name_plural = 'Department Members'
    
    def __str__(self):
        return f"{self.first_name} {self.last_name} - {self.get_role_display()}"
    
    @property
    def full_name(self):
        if self.middle_name:
            return f"{self.first_name} {self.middle_name} {self.last_name}"
        return f"{self.first_name} {self.last_name}"

class AssetsChurchDepartments(models.Model):
    """Model representing assets belonging to church departments"""
    department = models.ForeignKey(
        DepartmentChurch,
        on_delete=models.CASCADE,
        related_name='assets',
        verbose_name='Department'
    )
    assetName = models.CharField(max_length=200)
    totalOfAssets = models.PositiveIntegerField(default=0)
    usefullAssets = models.PositiveIntegerField(default=0)
    brokenAssets = models.PositiveIntegerField(default=0)
    requiredAssets = models.PositiveIntegerField(default=0)
    costPerEach = models.DecimalField(max_digits=10, decimal_places=2)
    date_created = models.DateTimeField(auto_now_add=True)
    date_updated = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['assetName']
        verbose_name = 'Department Asset'
        verbose_name_plural = 'Department Assets'
        unique_together = ['department', 'assetName']
    
    def __str__(self):
        return f"{self.assetName} - {self.department}"
    
    @property
    def total_cost(self):
        return self.totalOfAssets * self.costPerEach
    
    @property
    def required_cost(self):
        return self.requiredAssets * self.costPerEach
    
class ReportChurchDepartment(models.Model):
    """Model representing reports for church departments"""
    
    REPORT_TYPE_CHOICES = [
        ('financial', 'Financial Report'),
        ('activity', 'Activity Report'),
        ('progress', 'Progress Report'),
        ('annual', 'Annual Report'),
        ('special', 'Special Report'),
    ]
    
    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('submitted', 'Submitted'),
        ('reviewed', 'Reviewed'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ]
    
    department = models.ForeignKey(
        DepartmentChurch,
        on_delete=models.CASCADE,
        related_name='reports',
        verbose_name='Department'
    )
    year = models.PositiveIntegerField()
    title = models.CharField(max_length=200)
    report_type = models.CharField(max_length=50, choices=REPORT_TYPE_CHOICES)
    descriptions = models.TextField()
    status = models.CharField(max_length=50, choices=STATUS_CHOICES, default='draft')
    cost = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)
    comment = models.TextField(blank=True, null=True)
    date_created = models.DateTimeField(auto_now_add=True)
    date_updated = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-year', 'title']
        verbose_name = 'Department Report'
        verbose_name_plural = 'Department Reports'
        unique_together = ['department', 'year', 'title']
    
    def __str__(self):
        return f"{self.title} - {self.department} ({self.year})"

 

class Member(models.Model):
    """Model representing a church member"""
    
    class MaritalStatus(models.TextChoices):
        SINGLE = 'single', 'Single'
        MARRIED = 'married', 'Married'
        DIVORCED = 'divorced', 'Divorced'
        WIDOWED = 'widowed', 'Widowed'
        SEPARATED = 'separated', 'Separated'
    
    class Status(models.TextChoices):
        ACTIVE = 'active', 'Active'
        NON_ACTIVE = 'non_active', 'Non Active'
        TRANSFERRED = 'transferred', 'Transferred'
        DECEASED = 'deceased', 'Deceased'
    
    church = models.ForeignKey(
        Church,
        on_delete=models.CASCADE,
        related_name='members',
        verbose_name='Church'
    )
    full_name = models.CharField(max_length=200)
    email = models.EmailField(blank=True, null=True)
    mobile_number = models.CharField(max_length=20, blank=True, null=True)
    image = models.ImageField(upload_to='member_images/', blank=True, null=True)
    marital_status = models.CharField(
        max_length=20,
        choices=MaritalStatus.choices,
        default=MaritalStatus.SINGLE
    )
    date_joined = models.DateField()
    date_left = models.DateField(blank=True, null=True)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.ACTIVE
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['full_name']
        verbose_name = 'Member'
        verbose_name_plural = 'Members'
        indexes = [
            models.Index(fields=['status']),
            models.Index(fields=['church']),
            models.Index(fields=['date_joined']),
        ]
    
    def __str__(self):
        return f"{self.full_name} - {self.church.name}"
    
    def save(self, *args, **kwargs):
        # Automatically set date_left if status is not active
        if self.status != Member.Status.ACTIVE and not self.date_left:
            from django.utils import timezone
            self.date_left = timezone.now().date()
        super().save(*args, **kwargs)

class UserProfile(models.Model):
    user = models.OneToOneField(CustomUser, on_delete=models.CASCADE, related_name='profile')
    is_profile_complete = models.BooleanField(default=False)
    profile_completion_percentage = models.IntegerField(default=0)
    
    # Optional: Link user to a church or district if needed
    church = models.ForeignKey(
        Church, 
        on_delete=models.SET_NULL, 
        blank=True, 
        null=True,
        related_name='user_profiles'
    )
    district = models.ForeignKey(
        District,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name='user_profiles'
    )
    department_district = models.ForeignKey(
        DepartmentDistrict,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name='user_profiles'
    )
    
    def __str__(self):
        return f"{self.user.get_full_name()} Profile"
    
    def calculate_completion_percentage(self):
        """
        Calculate the profile completion percentage based on filled fields.
        """
        fields_to_check = [
            self.user.first_name,
            self.user.last_name,
            self.user.email,
            self.user.profile_picture,
            self.user.bio,
            self.user.linkedin_url,
            self.user.github_url,
            self.user.website_url
        ]
        completed_fields = sum(1 for field in fields_to_check if field)
        total_fields = len(fields_to_check)
        percentage = (completed_fields / total_fields) * 100
        self.profile_completion_percentage = int(percentage)
        self.is_profile_complete = percentage == 100
        self.save()

# ===========================SUBS===============================

class Order(models.Model):
    """Model representing orders related to districts"""
    
    class OrderType(models.TextChoices):
        WEEKLY = 'weekly', 'Weekly'
        MONTHLY = 'monthly', 'Monthly'
        QUARTERLY = 'quarterly', 'Quarterly'
        ANNUALLY = 'annually', 'Annually'
    
    class OrderStatus(models.TextChoices):
        IMPLEMENTED = 'implemented', 'Implemented'
        IN_PROGRESS = 'in_progress', 'In Progress'
        PENDING = 'pending', 'Pending'
    
    district = models.ForeignKey(
        District,
        on_delete=models.CASCADE,
        related_name='orders',
        verbose_name='District'
    )
    title = models.CharField(max_length=200)
    order_type = models.CharField(
        max_length=20,
        choices=OrderType.choices,
        default=OrderType.WEEKLY
    )
    aim = models.TextField()
    implementation_method = models.TextField()
    cost = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    participants = models.CharField(max_length=500, blank=True, null=True, help_text="Comma-separated list of participant names")
    status = models.CharField(
        max_length=20,
        choices=OrderStatus.choices,
        default=OrderStatus.PENDING
    )
    date_created = models.DateTimeField(auto_now_add=True)
    date_updated = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-date_created']
        verbose_name = 'Order'
        verbose_name_plural = 'Orders'
    
    def __str__(self):
        return f"{self.title} - {self.district.name}"

class Asset(models.Model):
    """Model representing assets analysis for districts"""
    district = models.ForeignKey(
        District,
        on_delete=models.CASCADE,
        related_name='assets',
        verbose_name='District'
    )
    name_of_asset = models.CharField(max_length=200)
    total_assets = models.IntegerField(default=0)
    broken_assets = models.IntegerField(default=0)
    useful_assets = models.IntegerField(default=0)
    required_assets = models.IntegerField(default=0)
    cost = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    date_of_analysis = models.DateTimeField(auto_now_add=True)
    date_updated = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-date_of_analysis']
        verbose_name = 'Asset'
        verbose_name_plural = 'Assets'
    
    def __str__(self):
        return f"{self.name_of_asset} - {self.district.name}"
    
    def save(self, *args, **kwargs):
        # Automatically calculate useful assets
        self.useful_assets = self.total_assets - self.broken_assets
        super().save(*args, **kwargs)

class Participant(models.Model):
    """Model representing participants in district activities"""
    
    class Role(models.TextChoices):
        MEMBER = 'member', 'Member'
        LEADER = 'leader', 'Leader'
        VOLUNTEER = 'volunteer', 'Volunteer'
        STAFF = 'staff', 'Staff'
        ADMIN = 'admin', 'Admin'
    
    district = models.ForeignKey(
        District,
        on_delete=models.CASCADE,
        related_name='participants',
        verbose_name='District'
    )
    full_name = models.CharField(max_length=200)
    mobile = models.CharField(max_length=20)
    email = models.EmailField(blank=True, null=True)
    church_name = models.CharField(max_length=200, blank=True, null=True)
    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.MEMBER
    )
    date_joined = models.DateTimeField(auto_now_add=True)
    date_updated = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['full_name']
        verbose_name = 'Participant'
        verbose_name_plural = 'Participants'
        unique_together = ['email', 'district']  # Prevent duplicate emails in same district
    
    def __str__(self):
        return f"{self.full_name} - {self.district.name}"

class Report(models.Model):
    """Model representing reports for districts"""
    
    class ReportType(models.TextChoices):
        FINANCIAL = 'financial', 'Financial'
        ACTIVITY = 'activity', 'Activity'
        PROGRESS = 'progress', 'Progress'
        ANNUAL = 'annual', 'Annual'
        AUDIT = 'audit', 'Audit'
    
    class CompletionStatus(models.TextChoices):
        YES = 'yes', 'Yes'
        NO = 'no', 'No'
        PARTIAL = 'partial', 'Partial'
    
    district = models.ForeignKey(
        District,
        on_delete=models.CASCADE,
        related_name='reports',
        verbose_name='District'
    )
    report_title = models.CharField(max_length=200)
    report_type = models.CharField(
        max_length=20,
        choices=ReportType.choices,
        default=ReportType.ACTIVITY
    )
    description = models.TextField()
    completion_status = models.CharField(
        max_length=20,
        choices=CompletionStatus.choices,
        default=CompletionStatus.NO
    )
    cost = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    report_attachment = models.FileField(upload_to='reports/', blank=True, null=True)
    date_created = models.DateTimeField(auto_now_add=True)
    date_updated = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-date_created']
        verbose_name = 'Report'
        verbose_name_plural = 'Reports'
    
    def __str__(self):
        return f"{self.report_title} - {self.district.name}"



# ============================FOR CHURCH===============================
class ChurchParticipant(models.Model):
    """Model representing participants in church activities"""
    
    class Role(models.TextChoices):
        MEMBER = 'member', 'Member'
        LEADER = 'leader', 'Leader'
        VOLUNTEER = 'volunteer', 'Volunteer'
        STAFF = 'staff', 'Staff'
        ADMIN = 'admin', 'Admin'
        PASTOR = 'pastor', 'Pastor'
        DEACON = 'deacon', 'Deacon'
    
    church = models.ForeignKey(
        Church,
        on_delete=models.CASCADE,
        related_name='church_participants',
        verbose_name='Church'
    )
    full_name = models.CharField(max_length=200)
    mobile = models.CharField(max_length=20)
    email = models.EmailField(blank=True, null=True)
    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.MEMBER
    )
    date_joined = models.DateTimeField(auto_now_add=True)
    date_updated = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['full_name']
        verbose_name = 'Church Participant'
        verbose_name_plural = 'Church Participants'
        unique_together = ['email', 'church']  # Prevent duplicate emails in same church
    
    def __str__(self):
        return f"{self.full_name} - {self.church.name}"

class ChurchOrder(models.Model):
    """Model representing orders related to churches"""
    
    class OrderType(models.TextChoices):
        WEEKLY = 'weekly', 'Weekly'
        MONTHLY = 'monthly', 'Monthly'
        QUARTERLY = 'quarterly', 'Quarterly'
        ANNUALLY = 'annually', 'Annually'
    
    class OrderStatus(models.TextChoices):
        IMPLEMENTED = 'implemented', 'Implemented'
        IN_PROGRESS = 'in_progress', 'In Progress'
        PENDING = 'pending', 'Pending'
    
    church = models.ForeignKey(
        Church,
        on_delete=models.CASCADE,
        related_name='church_orders',
        verbose_name='Church'
    )
    title = models.CharField(max_length=200)
    order_type = models.CharField(
        max_length=20,
        choices=OrderType.choices,
        default=OrderType.WEEKLY
    )
    aim = models.TextField()
    implementation_method = models.TextField()
    cost = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    participants = models.CharField(max_length=500, blank=True, null=True, help_text="Comma-separated list of participant names")
    status = models.CharField(
        max_length=20,
        choices=OrderStatus.choices,
        default=OrderStatus.PENDING
    )
    date_created = models.DateTimeField(auto_now_add=True)
    date_updated = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-date_created']
        verbose_name = 'Church Order'
        verbose_name_plural = 'Church Orders'
    
    def __str__(self):
        return f"{self.title} - {self.church.name}"

class ChurchAsset(models.Model):
    """Model representing assets analysis for churches"""
    church = models.ForeignKey(
        Church,
        on_delete=models.CASCADE,
        related_name='church_assets',
        verbose_name='Church'
    )
    name_of_asset = models.CharField(max_length=200)
    total_assets = models.IntegerField(default=0)
    broken_assets = models.IntegerField(default=0)
    useful_assets = models.IntegerField(default=0)
    required_assets = models.IntegerField(default=0)
    cost = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    date_of_analysis = models.DateTimeField(auto_now_add=True)
    date_updated = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-date_of_analysis']
        verbose_name = 'Church Asset'
        verbose_name_plural = 'Church Assets'
    
    def __str__(self):
        return f"{self.name_of_asset} - {self.church.name}"
    
    def save(self, *args, **kwargs):
        # Automatically calculate useful assets
        self.useful_assets = self.total_assets - self.broken_assets
        super().save(*args, **kwargs)

class ChurchReport(models.Model):
    """Model representing reports for churches"""
    
    class ReportType(models.TextChoices):
        FINANCIAL = 'financial', 'Financial'
        ACTIVITY = 'activity', 'Activity'
        PROGRESS = 'progress', 'Progress'
        ANNUAL = 'annual', 'Annual'
        AUDIT = 'audit', 'Audit'
        MINISTRY = 'ministry', 'Ministry'
        OUTREACH = 'outreach', 'Outreach'
    
    class CompletionStatus(models.TextChoices):
        YES = 'yes', 'Yes'
        NO = 'no', 'No'
        PARTIAL = 'partial', 'Partial'
    
    church = models.ForeignKey(
        Church,
        on_delete=models.CASCADE,
        related_name='church_reports',
        verbose_name='Church'
    )
    report_title = models.CharField(max_length=200)
    report_type = models.CharField(
        max_length=20,
        choices=ReportType.choices,
        default=ReportType.ACTIVITY
    )
    description = models.TextField()
    completion_status = models.CharField(
        max_length=20,
        choices=CompletionStatus.choices,
        default=CompletionStatus.NO
    )
    cost = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    report_attachment = models.FileField(upload_to='church_reports/', blank=True, null=True)
    date_created = models.DateTimeField(auto_now_add=True)
    date_updated = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-date_created']
        verbose_name = 'Church Report'
        verbose_name_plural = 'Church Reports'
    
    def __str__(self):
        return f"{self.report_title} - {self.church.name}"




# =================================announcements==========================
class Announcements(models.Model):
    date=models.DateField(auto_now_add=True,null=True)
    title=models.CharField(max_length=50,null=True)
    content=models.TextField(max_length=300,null=True)


    def __str__(self):
        return self.title
    


    # ==============================events=======================================
class Events(models.Model):
    title = models.CharField(max_length=200, verbose_name="Title")
    description = models.TextField(blank=True, verbose_name="Description")
    image = models.ImageField(
        upload_to='events_images/',
        verbose_name="events Image",
        help_text="Upload a events image"
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Created At")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Updated At")

    class Meta:
        verbose_name = "events Image"
        verbose_name_plural = "events Images"
        ordering = ['-created_at']

    def __str__(self):
        return self.title

    # =================COMMENTS==========
class Comment(models.Model):
    name = models.CharField(max_length=100)
    email = models.EmailField()
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} - {self.email}"


# =========================Timetable
class Timetable(models.Model):
    date=models.DateField(auto_now_add=True,null=True)
    title=models.CharField(max_length=50,null=True)
    document=models.FileField(upload_to='timetable/%Y/%m/%d/', blank=True, null=True)
    
    def __str__(self):
        return self.document
    def __str__(self):
        try:
            # Try to return a string representation
            if hasattr(self, 'name'):
                return str(self.name)
            elif hasattr(self, 'title'):
                return str(self.title)
            else:
                return f"Timetable {self.id}"
        except:
            return f"Timetable {self.id}"
    

   # ===========================================WRITINGS===========================
import os
from django.db import models

def book_upload_path(instance, filename):
    # Store in MEDIA_ROOT/books/<filename>
    return os.path.join("books", filename)

class Book(models.Model):
    title = models.CharField(max_length=255)  # book title
    book_file = models.FileField(upload_to=book_upload_path)  # upload to /media/books/
    date_uploaded = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title














# ========================GALARY=======================
class Gallery(models.Model):
    """Model representing gallery items"""
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True, null=True)
    image = models.ImageField(upload_to='gallery/')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Gallery'
        verbose_name_plural = 'Galleries'
    
    def __str__(self):
        return self.title

# ========================writings============================
class Library(models.Model):
    """Model representing library books/documents"""
    book_name = models.CharField(max_length=200)
    short_description = models.TextField(blank=True, null=True)
    document = models.FileField(upload_to='library/documents/')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Library'
        verbose_name_plural = 'Libraries'
    
    def __str__(self):
        return self.book_name
    
# ==========================leader=====================
class Leader(models.Model):
    """Model representing church leaders"""
    
    class LeaderRole(models.TextChoices):
        PASTOR = 'pastor', 'Pastor'
        ASSISTANT_PASTOR = 'assistant_pastor', 'Assistant Pastor'
        ELDER = 'elder', 'Elder'
        DEACON = 'deacon', 'Deacon'
        DEACONESS = 'deaconess', 'Deaconess'
        MINISTER = 'minister', 'Minister'
        EVANGELIST = 'evangelist', 'Evangelist'
        BISHOP = 'bishop', 'Bishop'
        ADMINISTRATOR = 'administrator', 'Administrator'
        DIRECTOR = 'director', 'Director'
        COORDINATOR = 'coordinator', 'Coordinator'
    
    class MaritalStatus(models.TextChoices):
        SINGLE = 'single', 'Single'
        MARRIED = 'married', 'Married'
        DIVORCED = 'divorced', 'Divorced'
        WIDOWED = 'widowed', 'Widowed'
        SEPARATED = 'separated', 'Separated'
    
    # Personal Information
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    profile_picture = models.ImageField(upload_to='leaders/profiles/', blank=True, null=True)
    date_of_birth = models.DateField(blank=True, null=True)
    gender = models.CharField(max_length=10, choices=[('male', 'Male'), ('female', 'Female'), ('other', 'Other')])
    marital_status = models.CharField(max_length=20, choices=MaritalStatus.choices, blank=True, null=True)
    
    # Contact Information
    email = models.EmailField(unique=True, blank=True, null=True)
    phone = models.CharField(max_length=20, blank=True, null=True)
    alternate_phone = models.CharField(max_length=20, blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    city = models.CharField(max_length=100, blank=True, null=True)
    state = models.CharField(max_length=100, blank=True, null=True)
    zip_code = models.CharField(max_length=20, blank=True, null=True)
    
    # Church Information
    church = models.ForeignKey(
        Church,
        on_delete=models.CASCADE,
        related_name='leaders',
        verbose_name='Church'
    )
    role = models.CharField(max_length=50, choices=LeaderRole.choices)
    date_appointed = models.DateField(blank=True, null=True)
    date_commissioned = models.DateField(blank=True, null=True)
    is_active = models.BooleanField(default=True)
    
    # Professional Information
    education = models.TextField(blank=True, null=True, help_text="Educational background and qualifications")
    experience = models.TextField(blank=True, null=True, help_text="Ministry experience and previous roles")
    skills = models.TextField(blank=True, null=True, help_text="Skills and talents")
    certifications = models.TextField(blank=True, null=True, help_text="Certifications and training")
    
    # Ministry Information
    ministry_focus = models.CharField(max_length=200, blank=True, null=True)
    responsibilities = models.TextField(blank=True, null=True)
    department = models.CharField(max_length=100, blank=True, null=True)
    
    # Social Media & Online Presence
    facebook_url = models.URLField(blank=True, null=True)
    twitter_url = models.URLField(blank=True, null=True)
    linkedin_url = models.URLField(blank=True, null=True)
    instagram_url = models.URLField(blank=True, null=True)
    website_url = models.URLField(blank=True, null=True)
    
    # Additional Information
    bio = models.TextField(blank=True, null=True, help_text="Short biography")
    testimony = models.TextField(blank=True, null=True, help_text="Personal testimony")
    vision = models.TextField(blank=True, null=True, help_text="Ministry vision")
    
    # Emergency Contact
    emergency_contact_name = models.CharField(max_length=200, blank=True, null=True)
    emergency_contact_phone = models.CharField(max_length=20, blank=True, null=True)
    emergency_contact_relationship = models.CharField(max_length=100, blank=True, null=True)
    
    # System Fields
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['last_name', 'first_name']
        verbose_name = 'Leader'
        verbose_name_plural = 'Leaders'
        indexes = [
            models.Index(fields=['church', 'role']),
            models.Index(fields=['is_active']),
            models.Index(fields=['last_name', 'first_name']),
        ]
    
    def __str__(self):
        return f"{self.first_name} {self.last_name} - {self.get_role_display()} at {self.church.name}"
    
    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"
    
    @property
    def years_of_service(self):
        if self.date_appointed:
            from datetime import date
            today = date.today()
            return today.year - self.date_appointed.year
        return 0
    
    def save(self, *args, **kwargs):
        # Ensure email is lowercase
        if self.email:
            self.email = self.email.lower()
        super().save(*args, **kwargs)


        # =================================//MESSAGES//===================================
        # messages/models.py

from django.db import models
from django.conf import settings


# models.py
class Message(models.Model):
    sender_name = models.CharField(max_length=255)
    subject = models.CharField(max_length=255, blank=True, null=True)
    body = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    parent = models.ForeignKey('self', null=True, blank=True, on_delete=models.SET_NULL, related_name='replies')

# ========================//TRASURER//=====================
from django.db import models
from django.utils.timezone import now
from io import BytesIO
from django.http import HttpResponse
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.lib.units import inch

# --- Income and Expense Models ---

class Income(models.Model):
    treasurer = models.ForeignKey('Treasurer', on_delete=models.CASCADE, related_name='incomes')
    source = models.CharField(max_length=255)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    date = models.DateField()

    def __str__(self):
        return f"{self.source} - {self.amount}"


class Expense(models.Model):
    treasurer = models.ForeignKey('Treasurer', on_delete=models.CASCADE, related_name='expenses')
    purpose = models.TextField()
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    date = models.DateField()

    def __str__(self):
        return f"{self.purpose[:30]} - {self.amount}"


# --- Treasurer Model ---

class Treasurer(models.Model):
    REPORT_CHOICES = [
        ('weekly', 'Weekly'),
        ('monthly', 'Monthly'),
        ('quarterly', 'Quarterly'),
        ('annually', 'Annually'),
        ('other', 'Other'),
    ]

    district = models.ForeignKey('District', on_delete=models.CASCADE, related_name='treasurers')
    church = models.ForeignKey('Church', on_delete=models.CASCADE, related_name='treasurers')
    report_period = models.CharField(max_length=20, choices=REPORT_CHOICES,default='...')
    prepared_by = models.CharField(max_length=100, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    @property
    def amount_collected(self):
        return sum(income.amount for income in self.incomes.all())

    @property
    def amount_used(self):
        return sum(expense.amount for expense in self.expenses.all())

    @property
    def difference(self):
        return self.amount_collected - self.amount_used

    @property
    def remainder(self):
        return self.difference

    def generate_report_pdf(self):
        buffer = BytesIO()
        p = canvas.Canvas(buffer, pagesize=letter)
        width, height = letter
        x_margin = 50
        y = height - inch

        def draw_line():
            nonlocal y
            y -= 10
            p.line(x_margin, y, width - x_margin, y)
            y -= 10

        # Title
        p.setFont("Helvetica-Bold", 16)
        p.drawCentredString(width / 2, y, "Treasurer’s Financial Report")
        y -= 30

        # Header
        p.setFont("Helvetica", 12)
        p.drawString(x_margin, y, f"District: {self.district.name}")
        y -= 20
        p.drawString(x_margin, y, f"Church: {self.church.name}")
        y -= 20
        p.drawString(x_margin, y, f"Report Period: {self.get_report_period_display()}")
        y -= 20
        p.drawString(x_margin, y, f"Date Generated: {now().strftime('%Y-%m-%d %H:%M:%S')}")
        draw_line()

        # Summary
        p.setFont("Helvetica-Bold", 13)
        p.drawString(x_margin, y, "Summary Overview")
        y -= 20
        p.setFont("Helvetica", 12)
        if self.prepared_by:
            p.drawString(x_margin, y, f"Prepared By: {self.prepared_by}")
            y -= 20
        p.drawString(x_margin, y, f"Total Amount Collected: {self.amount_collected:,.2f}Tzs")
        y -= 20
        p.drawString(x_margin, y, f"Total Amount Used: {self.amount_used:,.2f}Tzs")
        y -= 20
        p.drawString(x_margin, y, f"Difference: {self.difference:,.2f}Tzs")
        y -= 20
        p.drawString(x_margin, y, f"Remainder: {self.remainder:,.2f}Tzs")
        draw_line()

        # Income
        p.setFont("Helvetica-Bold", 13)
        p.drawString(x_margin, y, "🔹 Income / Collections")
        y -= 20
        p.setFont("Helvetica-Bold", 11)
        p.drawString(x_margin, y, "Source")
        p.drawString(x_margin + 250, y, "Amount")
        p.drawString(x_margin + 350, y, "Date")
        y -= 15
        p.setFont("Helvetica", 11)
        for income in self.incomes.all():
            p.drawString(x_margin, y, income.source)
            p.drawString(x_margin + 250, y, f"{income.amount:,.2f}Tzs")
            p.drawString(x_margin + 350, y, income.date.strftime('%Y-%m-%d'))
            y -= 15
        p.setFont("Helvetica-Bold", 11)
        p.drawString(x_margin, y, f"Total Income:")
        p.drawString(x_margin + 250, y, f"{self.amount_collected:,.2f}Tzs")
        draw_line()

        # Expenses
        p.setFont("Helvetica-Bold", 13)
        p.drawString(x_margin, y, "🔹 Expenses / Usage")
        y -= 20
        p.setFont("Helvetica-Bold", 11)
        p.drawString(x_margin, y, "Purpose")
        p.drawString(x_margin + 250, y, "Amount")
        p.drawString(x_margin + 350, y, "Date")
        y -= 15
        p.setFont("Helvetica", 11)
        for expense in self.expenses.all():
            p.drawString(x_margin, y, expense.purpose[:40] + ("..." if len(expense.purpose) > 40 else ""))
            p.drawString(x_margin + 250, y, f"{expense.amount:,.2f}Tzs")
            p.drawString(x_margin + 350, y, expense.date.strftime('%Y-%m-%d'))
            y -= 15
        p.setFont("Helvetica-Bold", 11)
        p.drawString(x_margin, y, f"Total Expenses:")
        p.drawString(x_margin + 250, y, f"{self.amount_used:,.2f}Tzs")
        draw_line()

        # Balance Summary
        p.setFont("Helvetica-Bold", 13)
        p.drawString(x_margin, y, "Balance Summary")
        y -= 20
        p.setFont("Helvetica-Bold", 11)
        p.drawString(x_margin, y, "Item")
        p.drawString(x_margin + 250, y, "Amount")
        y -= 15
        p.setFont("Helvetica", 11)
        balance_items = [
            ("Total Collected", self.amount_collected),
            ("Total Used", self.amount_used),
            ("Difference", self.difference),
            ("Remaining", self.remainder)
        ]
        for item, value in balance_items:
            p.drawString(x_margin, y, item)
            p.drawString(x_margin + 250, y, f"{value:,.2f}Tzs")
            y -= 15

        # Footer
        y -= 30
        p.setFont("Helvetica-Oblique", 10)
        p.drawString(x_margin, y, "This report was generated electronically and is valid without a signature.")

        p.showPage()
        p.save()
        pdf = buffer.getvalue()
        buffer.close()

        response = HttpResponse(content_type='application/pdf')
        filename = f"treasurer_report_{self.id}.pdf"
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        response.write(pdf)
        return response

    class Meta:
        verbose_name = "Treasurer"
        verbose_name_plural = "Treasurers"

    def __str__(self):
        return f"Treasurer Report: {self.church.name} - {self.district.name}"
