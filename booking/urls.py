from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    ServiceViewSet,
    TimeSlotViewSet,
    GuestApplicationViewSet,
    PortfolioItemViewSet,
)

router = DefaultRouter()
router.register(r'services', ServiceViewSet, basename='service')
router.register(r'slots', TimeSlotViewSet, basename='slot')
router.register(r'applications', GuestApplicationViewSet, basename='application')
router.register(r'portfolio', PortfolioItemViewSet, basename='portfolio')

urlpatterns = [
    path('', include(router.urls)),
]