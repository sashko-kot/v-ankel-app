import mimetypes
from django.core.exceptions import PermissionDenied
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from .models import Service, TimeSlot, GuestApplication, GuestApplicationImage, PortfolioItem
from .serializers import (
    ServiceSerializer,
    TimeSlotSerializer,
    GuestApplicationCreateSerializer,
    GuestApplicationAdminSerializer,
    PortfolioItemSerializer,
)
from .permissions import IsAdminOrReadOnly, GuestCreateAdminManagePermission


class ServiceViewSet(viewsets.ModelViewSet):
    """
    GET /api/services/ — публичный прайс-лист услуг
    POST, PATCH, DELETE /api/services/{id}/ — управление услугами и ценами (Админ)
    """
    queryset = Service.objects.all()
    serializer_class = ServiceSerializer
    permission_classes = [IsAdminOrReadOnly]


class TimeSlotViewSet(viewsets.ModelViewSet):
    """
    GET /api/slots/ — Гостю отдает только свободные окна, Админу — все слоты.
                      Фильтры: ?service_id=1&date=2026-11-20
    POST, PATCH, DELETE /api/slots/ — управление слотами (Админ)
    """
    serializer_class = TimeSlotSerializer
    permission_classes = [IsAdminOrReadOnly]

    def get_queryset(self):
        queryset = TimeSlot.objects.select_related('service').all()

        if not (self.request.user and self.request.user.is_authenticated and self.request.user.is_staff):
            queryset = queryset.filter(is_available=True)

        service_id = self.request.query_params.get('service_id')
        date = self.request.query_params.get('date')

        if service_id:
            queryset = queryset.filter(service_id=service_id)
        if date:
            queryset = queryset.filter(date=date)

        return queryset


class GuestApplicationViewSet(viewsets.ModelViewSet):
    """
    POST /api/applications/ — создание заявки гостем без авторизации
    GET, PATCH, DELETE /api/applications/ — управление заявками (Админ)
    """
    queryset = GuestApplication.objects.select_related('service', 'slot').all()
    permission_classes = [GuestCreateAdminManagePermission]

    def get_serializer_class(self):
        if self.action == 'create':
            return GuestApplicationCreateSerializer
        return GuestApplicationAdminSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        status_param = self.request.query_params.get('status')
        if status_param:
            queryset = queryset.filter(status=status_param.upper())
        return queryset

    @action(detail=True, methods=['post'])
    def confirm(self, request, pk=None):
        """
        POST /api/applications/{id}/confirm/
        Одобряет заявку и фиксирует окончательную стоимость окрашивания/стрижки.
        Тело (опционально): {"final_price": 9500, "admin_note": "Airtouch + тонирование"}
        """
        application = self.get_object()
        payload = {
            'status': GuestApplication.Status.CONFIRMED,
            'final_price': request.data.get('final_price', application.final_price),
            'admin_note': request.data.get('admin_note', application.admin_note),
        }
        serializer = GuestApplicationAdminSerializer(application, data=payload, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_200_OK)

    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        """
        POST /api/applications/{id}/reject/
        Отклоняет заявку и возвращает слот в свободное расписание.
        """
        application = self.get_object()
        payload = {
            'status': GuestApplication.Status.REJECTED,
            'admin_note': request.data.get('admin_note', application.admin_note),
        }
        serializer = GuestApplicationAdminSerializer(application, data=payload, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_200_OK)


class PortfolioItemViewSet(viewsets.ModelViewSet):
    """
    GET /api/portfolio/ — публичная галерея работ
    POST, PATCH, DELETE /api/portfolio/ — управление портфолио (Админ)
    """
    queryset = PortfolioItem.objects.select_related('admin').all()
    serializer_class = PortfolioItemSerializer
    permission_classes = [IsAdminOrReadOnly]

    def perform_create(self, serializer):
        serializer.save(admin=self.request.user)


def private_application_image(request, image_id):
    if not request.user.is_staff:
        raise PermissionDenied

    photo = get_object_or_404(GuestApplicationImage, pk=image_id)
    if not photo.image.storage.exists(photo.image.name):
        raise Http404

    content_type = mimetypes.guess_type(photo.image.name)[0] or 'application/octet-stream'
    response = FileResponse(photo.image.open('rb'), content_type=content_type)
    response['Cache-Control'] = 'private, no-store'
    response['X-Content-Type-Options'] = 'nosniff'
    return response