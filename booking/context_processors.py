from django.utils import timezone

from .models import GuestApplication, PortfolioItem, Service, TimeSlot


def admin_dashboard(request):
    if request.path != '/admin/':
        return {}

    today = timezone.localdate()
    return {
        'studio_dashboard': {
            'new_applications': GuestApplication.objects.filter(
                status=GuestApplication.Status.NEW,
            ).count(),
            'available_slots': TimeSlot.objects.filter(
                is_available=True,
                date__gte=today,
            ).count(),
            'services': Service.objects.count(),
            'portfolio_items': PortfolioItem.objects.count(),
        },
    }
