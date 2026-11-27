from datetime import datetime, time, timedelta
from pathlib import Path

from django.conf import settings
from django.core.files import File
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from booking.models import (
    AdminUser,
    GuestApplication,
    GuestApplicationImage,
    PortfolioItem,
    Service,
    TimeSlot,
)


class Command(BaseCommand):
    help = 'Добавляет в локальную базу демонстрационные услуги, слоты, заявки и портфолио.'

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError('Демо-данные можно добавлять только при DEBUG=True.')

        with transaction.atomic():
            services, services_created = self._create_services()
            slots, slots_created = self._create_slots(services)
            applications_created = self._create_applications(services, slots)
            portfolio_created = self._create_portfolio()

        self.stdout.write(self.style.SUCCESS(
            'Демо-данные готовы: '
            f'услуг создано {services_created}, слотов {slots_created}, '
            f'заявок {applications_created}, карточек портфолио {portfolio_created}.'
        ))

    def _create_services(self):
        definitions = {
            'Стрижка и укладка': {
                'description': 'Индивидуальная форма, мытьё и укладка.',
                'price': 7000,
                'duration_minutes': 90,
            },
            'Креативное окрашивание': {
                'description': 'Персональный цвет и бережная работа с исходной базой.',
                'price': 14500,
                'duration_minutes': 240,
            },
            'Тонирование и gloss': {
                'description': 'Освежение оттенка и блеска волос.',
                'price': 9500,
                'duration_minutes': 150,
            },
            'Индивидуальный дизайн цвета': {
                'description': 'Цветовые акценты и авторские сочетания после консультации.',
                'price': 18000,
                'duration_minutes': 240,
            },
        }
        services = {}
        created_count = 0
        for title, defaults in definitions.items():
            services[title], created = Service.objects.get_or_create(
                title=title,
                defaults=defaults,
            )
            created_count += int(created)
        return services, created_count

    def _create_slots(self, services):
        schedule = {
            'Стрижка и укладка': [(3, time(10)), (6, time(10)), (10, time(10))],
            'Креативное окрашивание': [(3, time(12)), (6, time(12)), (10, time(12))],
            'Тонирование и gloss': [(4, time(11)), (8, time(11)), (12, time(11))],
            'Индивидуальный дизайн цвета': [(4, time(14)), (8, time(14)), (12, time(14))],
        }
        today = timezone.localdate()
        slots = {}
        created_count = 0
        for title, entries in schedule.items():
            service = services[title]
            for days_from_today, start_time in entries:
                date = today + timedelta(days=days_from_today)
                start = datetime.combine(date, start_time)
                end_time = (start + timedelta(minutes=service.duration_minutes)).time()
                slot, created = TimeSlot.objects.get_or_create(
                    service=service,
                    date=date,
                    start_time=start_time,
                    defaults={'end_time': end_time, 'is_available': True},
                )
                slots[(title, days_from_today)] = slot
                created_count += int(created)

        past_service = services['Тонирование и gloss']
        past_date = today - timedelta(days=3)
        past_start_time = time(11)
        past_start = datetime.combine(past_date, past_start_time)
        slots[('Тонирование и gloss', -3)], created = TimeSlot.objects.get_or_create(
            service=past_service,
            date=past_date,
            start_time=past_start_time,
            defaults={
                'end_time': (past_start + timedelta(minutes=past_service.duration_minutes)).time(),
                'is_available': True,
            },
        )
        created_count += int(created)
        return slots, created_count

    def _create_applications(self, services, slots):
        definitions = [
            {
                'guest_name': '[ДЕМО] Анна',
                'guest_phone': '@demo_client_01',
                'service': 'Креативное окрашивание',
                'slot_day': 3,
                'status': GuestApplication.Status.NEW,
                'guest_comment': 'Демо-заявка. Интересует мягкий медный оттенок; тестовый контакт, не связываться.',
            },
            {
                'guest_name': '[ДЕМО] Елена',
                'guest_phone': '@demo_client_02',
                'service': 'Стрижка и укладка',
                'slot_day': 6,
                'status': GuestApplication.Status.CONFIRMED,
                'final_price': 8200,
                'admin_note': 'Демо-запись: итоговая стоимость согласована после консультации.',
                'guest_comment': 'Демо-запись для проверки подтверждённого статуса.',
            },
            {
                'guest_name': '[ДЕМО] Мария',
                'guest_phone': '@demo_client_03',
                'service': 'Тонирование и gloss',
                'slot_day': -3,
                'status': GuestApplication.Status.REJECTED,
                'admin_note': 'Демо-заявка отклонена; слот снова доступен.',
                'guest_comment': 'Демо-заявка для просмотра истории статусов.',
            },
            {
                'guest_name': '[ДЕМО] София',
                'guest_phone': '@demo_client_04',
                'service': 'Индивидуальный дизайн цвета',
                'slot_day': 8,
                'status': GuestApplication.Status.NEW,
                'guest_comment': 'Демо-заявка с фото-референсом. Тестовый контакт, не связываться.',
                'reference_image': 'form.jpg',
            },
        ]
        created_count = 0
        for definition in definitions:
            service_title = definition['service']
            slot_day = definition['slot_day']
            slot = slots[(service_title, slot_day)]
            defaults = {
                'service': services[service_title],
                'guest_phone': definition['guest_phone'],
                'guest_comment': definition['guest_comment'],
                'status': definition['status'],
            }
            if 'final_price' in definition:
                defaults['final_price'] = definition['final_price']
            if 'admin_note' in definition:
                defaults['admin_note'] = definition['admin_note']

            application, created = GuestApplication.objects.get_or_create(
                guest_name=definition['guest_name'],
                slot=slot,
                defaults=defaults,
            )
            created_count += int(created)
            if created:
                slot.is_available = application.status == GuestApplication.Status.REJECTED
                slot.save(update_fields=['is_available'])

            reference_image = definition.get('reference_image')
            if reference_image and not application.reference_images.exists():
                source = Path(settings.BASE_DIR) / 'booking' / 'static' / 'booking' / 'images' / reference_image
                with source.open('rb') as image_file:
                    GuestApplicationImage.objects.create(
                        application=application,
                        image=File(image_file, name=f'demo-reference-{application.pk}.jpg'),
                    )

        return created_count

    def _create_portfolio(self):
        demo_items = [
            ('ДЕМО — Живая текстура', 'texture.jpg'),
            ('ДЕМО — Естественная форма', 'form.jpg'),
            ('ДЕМО — Атмосфера ателье', 'atelier.jpg'),
        ]
        admin_user = AdminUser.objects.filter(is_superuser=True).order_by('pk').first()
        created_count = 0
        for title, image_name in demo_items:
            item, created = PortfolioItem.objects.get_or_create(
                title=title,
                defaults={
                    'admin': admin_user,
                    'description': (
                        'Демонстрационная карточка для просмотра интерфейса. '
                        'Фото — вдохновение, не работа мастера.'
                    ),
                },
            )
            created_count += int(created)
            if not item.image:
                source = Path(settings.BASE_DIR) / 'booking' / 'static' / 'booking' / 'images' / image_name
                with source.open('rb') as image_file:
                    item.image.save(
                        f'demo-{image_name}',
                        File(image_file, name=image_name),
                        save=True,
                    )
        return created_count
