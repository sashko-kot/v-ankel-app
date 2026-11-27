from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.admin.views.decorators import staff_member_required
from django.urls import path, include
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from django.views.generic import TemplateView
from booking.views import private_application_image

urlpatterns = [
    path('', TemplateView.as_view(template_name='booking/site.html'), name='home'),
    path(
        'admin/reference-images/<int:image_id>/',
        staff_member_required(private_application_image),
        name='private-application-image',
    ),
    path('admin/', admin.site.urls),
    # Auth Module (JWT-авторизация администратора)
    path('api/auth/login/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/auth/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    # API приложения бронирования
    path('api/', include('booking.urls')),
]

if settings.DEBUG:
    urlpatterns += static(
        f'{settings.MEDIA_URL}portfolio/',
        document_root=settings.MEDIA_ROOT / 'portfolio',
    )
