from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

from rest_framework.routers import DefaultRouter
from users.views import (
    DepartmentDistrictViewSet, DistrictViewSet, ChurchViewSet, MemberViewSet,
    OrderViewSet, AssetViewSet, ParticipantViewSet, ReportViewSet,    DepartmentDistrictViewSet, DistrictViewSet, ChurchViewSet, MemberViewSet,
    ChurchOrderViewSet,GalleryViewSet,DepartmentChurchViewSet,    DepartmentChurchViewSet,
    ChurchDepartmentOrdersViewSet,
    MembersChurchDepartmentsViewSet,
    AssetsChurchDepartmentsViewSet,
    ReportChurchDepartmentViewSet,CommentViewSet,AnnouncementsDetailAPIView,AnnouncementsListCreateAPIView,HeaderImageListCreateAPIView,HeaderImageRetrieveUpdateDestroyAPIView,
    ChurchAssetViewSet,LeaderViewSet,LibraryViewSet, ChurchParticipantViewSet, ChurchReportViewSet, TimetableListCreateAPIView,
    TimetableDetailAPIView,BookViewSet,TreasurerViewSet, TimetableDownloadAPIView,MessageViewSet,TreasurerViewSet, IncomeViewSet, ExpenseViewSet
)


router = DefaultRouter()
router.register(r'department-districts', DepartmentDistrictViewSet)
router.register(r'districts', DistrictViewSet)
router.register(r'churches', ChurchViewSet)
router.register(r'comments', CommentViewSet, basename='comment')
router.register(r'members', MemberViewSet)
router.register(r'orders', OrderViewSet)
router.register(r'books', BookViewSet, basename='book')
router.register(r'assets', AssetViewSet)
router.register(r'participants', ParticipantViewSet)
router.register(r'reports', ReportViewSet)
router.register(r'church-orders', ChurchOrderViewSet)
router.register(r'church-assets', ChurchAssetViewSet)
router.register(r'church-participants', ChurchParticipantViewSet)
router.register(r'church-reports', ChurchReportViewSet)
router.register(r'gallery', GalleryViewSet)
router.register(r'library', LibraryViewSet)
router.register(r'leaders', LeaderViewSet)
router.register(r'department-churches', DepartmentChurchViewSet, basename='department-church')
router.register(r'department-orders', ChurchDepartmentOrdersViewSet, basename='department-order')
router.register(r'department-members', MembersChurchDepartmentsViewSet, basename='department-member')
router.register(r'department-assets', AssetsChurchDepartmentsViewSet, basename='department-asset')
router.register(r'department-reports', ReportChurchDepartmentViewSet, basename='department-report')
router.register(r'messages', MessageViewSet, basename='message')
router.register(r'treasurers', TreasurerViewSet)
router.register(r'incomes', IncomeViewSet)
router.register(r'expenses', ExpenseViewSet)

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/auth/', include('users.urls')),

    path('announcements/', AnnouncementsListCreateAPIView.as_view(), name='announcements-list-create'),
    path('announcements/<int:pk>/', AnnouncementsDetailAPIView.as_view(), name='announcements-detail'),
    path('api/header-images/', HeaderImageListCreateAPIView.as_view(), name='header-image-list-create'),
    path('api/header-images/<int:pk>/', HeaderImageRetrieveUpdateDestroyAPIView.as_view(), name='header-image-detail'),
    path('timetables/', TimetableListCreateAPIView.as_view(), name='timetable-list-create'),
    path('timetables/<int:pk>/', TimetableDetailAPIView.as_view(), name='timetable-detail'),
    path('timetables/<int:pk>/download/', TimetableDownloadAPIView.as_view(), name='timetable-download'),
    # Include DRF Router
    path('', include(router.urls)),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
