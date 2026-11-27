from datetime import time, timedelta
from io import BytesIO, StringIO
from types import SimpleNamespace

from PIL import Image
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from .models import (
    AdminUser,
    GuestApplication,
    Service,
    TimeSlot,
)
from .validators import MAX_IMAGE_SIZE, validate_uploaded_image


def image_upload(name='reference.png', image_format='PNG'):
    content = BytesIO()
    Image.new('RGB', (12, 12), color=(170, 140, 110)).save(content, format=image_format)
    content_type = {
        'JPEG': 'image/jpeg',
        'PNG': 'image/png',
        'WEBP': 'image/webp',
        'GIF': 'image/gif',
    }[image_format]
    return SimpleUploadedFile(name, content.getvalue(), content_type=content_type)


class ServiceCatalogTests(TestCase):
    def test_service_catalog_is_available_to_guests(self):
        Service.objects.create(
            title='Стрижка',
            description='Индивидуальная стрижка',
            price=7000,
            duration_minutes=60,
        )

        response = self.client.get('/api/services/')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()[0]['title'], 'Стрижка')


class AdminDashboardTests(TestCase):
    def setUp(self):
        self.admin = AdminUser.objects.create_superuser(
            username='studio-admin',
            email='studio-admin@example.test',
            password='test-password',
        )

    def test_dashboard_shows_studio_shortcuts(self):
        self.client.force_login(self.admin)

        response = self.client.get(reverse('admin:index'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Панель студии')
        self.assertContains(response, 'Заявки клиентов')
        self.assertContains(response, 'Добавить работу')


class DemoDataCommandTests(TestCase):
    @override_settings(DEBUG=False)
    def test_command_refuses_to_seed_when_debug_is_disabled(self):
        with self.assertRaises(CommandError):
            call_command('seed_demo_data', stdout=StringIO())

        self.assertEqual(Service.objects.count(), 0)


class GuestApplicationImageTests(TestCase):
    def setUp(self):
        self.service = Service.objects.create(
            title='Стрижка',
            description='',
            price=7000,
            duration_minutes=60,
        )
        self.slot = TimeSlot.objects.create(
            service=self.service,
            date=timezone.localdate() + timedelta(days=1),
            start_time=time(10, 0),
            end_time=time(11, 0),
        )
        self.api_client = APIClient()

    def create_application(self, images):
        return self.api_client.post(
            '/api/applications/',
            {
                'service': self.service.pk,
                'slot': self.slot.pk,
                'guest_name': 'Анна',
                'guest_phone': '+7 (999) 123-45-67',
                'reference_images': images,
            },
            format='multipart',
        )

    def test_guest_can_attach_private_reference_images(self):
        response = self.create_application([
            image_upload('front.png'),
            image_upload('side.png'),
        ])

        self.assertEqual(response.status_code, 201, response.data)
        application = GuestApplication.objects.get(pk=response.data['id'])
        photos = list(application.reference_images.all())
        self.assertEqual(len(photos), 2)
        self.assertTrue(photos[0].image.storage.exists(photos[0].image.name))
        self.assertEqual(
            self.client.get(f'{settings.MEDIA_URL}{photos[0].image.name}').status_code,
            404,
        )

        admin = AdminUser.objects.create_superuser(
            username='photo-admin',
            email='photo-admin@example.test',
            password='test-password',
        )
        image_url = reverse('private-application-image', args=[photos[0].pk])
        self.assertEqual(self.client.get(image_url).status_code, 302)
        self.client.force_login(admin)
        private_response = self.client.get(image_url)
        self.assertEqual(private_response.status_code, 200)
        self.assertEqual(private_response['Cache-Control'], 'private, no-store')
        self.assertEqual(private_response['Content-Type'], 'image/png')

    def test_guest_cannot_attach_more_than_five_images(self):
        response = self.create_application([
            image_upload(f'photo-{index}.png')
            for index in range(6)
        ])

        self.assertEqual(response.status_code, 400)
        self.assertIn('reference_images', response.data)
        self.assertEqual(GuestApplication.objects.count(), 0)

    def test_image_validator_rejects_oversized_files(self):
        upload = SimpleNamespace(
            size=MAX_IMAGE_SIZE + 1,
            image=SimpleNamespace(format='PNG'),
        )

        with self.assertRaises(ValidationError):
            validate_uploaded_image(upload)
