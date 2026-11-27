from django.contrib.auth.models import AbstractUser
from django.db import models

from .storage import PrivateMediaStorage
from .validators import validate_uploaded_image


class AdminUser(AbstractUser):
    """Сущность Admin_User (Администратор)"""
    email = models.EmailField('Email', unique=True)

    class Meta:
        verbose_name = 'Администратор'
        verbose_name_plural = 'Администраторы'

    def __str__(self):
        return self.username


class Service(models.Model):
    """Сущность Service (Услуга)"""
    title = models.CharField('Название услуги', max_length=150, unique=True)
    description = models.TextField('Описание услуги', blank=True)
    price = models.DecimalField('Базовая стоимость (руб.)', max_digits=10, decimal_places=2)
    duration_minutes = models.PositiveIntegerField('Длительность (мин.)', default=60)

    class Meta:
        verbose_name = 'Услуга'
        verbose_name_plural = 'Услуги'
        ordering = ['title']

    def __str__(self):
        return f'{self.title} (от {self.price} ₽)'


class TimeSlot(models.Model):
    """Сущность Time_Slot (Слот времени)"""
    service = models.ForeignKey(
        Service,
        on_delete=models.CASCADE,
        related_name='slots',
        verbose_name='Услуга'
    )
    date = models.DateField('Дата')
    start_time = models.TimeField('Время начала')
    end_time = models.TimeField('Время окончания')
    is_available = models.BooleanField('Доступен для записи', default=True)

    class Meta:
        verbose_name = 'Слот времени'
        verbose_name_plural = 'Слоты времени'
        ordering = ['date', 'start_time']
        unique_together = ('service', 'date', 'start_time')

    def __str__(self):
        status = 'Свободен' if self.is_available else 'Занят'
        return f'{self.date:%d.%m.%Y} {self.start_time:%H:%M}-{self.end_time:%H:%M} ({self.service.title}) [{status}]'


class GuestApplication(models.Model):
    """Сущность Guest_Application (Заявка)"""
    class Status(models.TextChoices):
        NEW = 'NEW', 'Новая'
        CONFIRMED = 'CONFIRMED', 'Подтверждена'
        REJECTED = 'REJECTED', 'Отклонена'

    service = models.ForeignKey(
        Service,
        on_delete=models.PROTECT,
        related_name='applications',
        verbose_name='Выбранная услуга'
    )
    slot = models.ForeignKey(
        TimeSlot,
        on_delete=models.PROTECT,
        related_name='applications',
        verbose_name='Выбранный слот'
    )
    guest_name = models.CharField('Имя клиента', max_length=100)
    guest_phone = models.CharField('Телефон / Telegram клиента', max_length=50)
    guest_comment = models.TextField('Комментарий клиента (длина/база волос)', blank=True)
    final_price = models.DecimalField(
        'Окончательная стоимость (руб.)',
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        help_text='Выставляется мастером при одобрении (с учетом расхода красителя и длины волос)'
    )
    admin_note = models.TextField('Заметка администратора / формула', blank=True)
    status = models.CharField(
        'Статус заявки',
        max_length=20,
        choices=Status.choices,
        default=Status.NEW
    )
    created_at = models.DateTimeField('Дата создания заявки', auto_now_add=True)

    class Meta:
        verbose_name = 'Заявка гостя'
        verbose_name_plural = 'Заявки гостей'
        ordering = ['-created_at']

    def save(self, *args, **kwargs):
        if self.final_price is None and self.service_id:
            self.final_price = self.service.price
        super().save(*args, **kwargs)

    def __str__(self):
        return f'Заявка #{self.id} — {self.guest_name} ({self.get_status_display()})'


class GuestApplicationImage(models.Model):
    application = models.ForeignKey(
        GuestApplication,
        on_delete=models.CASCADE,
        related_name='reference_images',
        verbose_name='Заявка',
    )
    image = models.ImageField(
        'Фото-референс',
        upload_to='references/',
        storage=PrivateMediaStorage(),
        validators=[validate_uploaded_image],
    )
    uploaded_at = models.DateTimeField('Дата загрузки', auto_now_add=True)

    class Meta:
        verbose_name = 'Фото к заявке'
        verbose_name_plural = 'Фото к заявкам'
        ordering = ['uploaded_at']

    def __str__(self):
        return f'Фото к заявке #{self.application_id}'


class PortfolioItem(models.Model):
    """Сущность Portfolio_Item (Элемент портфолио)"""
    admin = models.ForeignKey(
        AdminUser,
        on_delete=models.SET_NULL,
        null=True,
        related_name='portfolio_items',
        verbose_name='Добавил администратор'
    )
    title = models.CharField('Название работы', max_length=150)
    image = models.ImageField(
        'Фотография работы',
        upload_to='portfolio/',
        blank=True,
        null=True,
        validators=[validate_uploaded_image],
        help_text='JPG, PNG или WebP, до 10 МБ.',
    )
    image_url = models.URLField('Внешняя ссылка на фото (опционально)', blank=True)
    description = models.TextField('Описание работы', blank=True)
    uploaded_at = models.DateTimeField('Дата загрузки', auto_now_add=True)

    class Meta:
        verbose_name = 'Элемент портфолио'
        verbose_name_plural = 'Портфолио'
        ordering = ['-uploaded_at']

    def __str__(self):
        return self.title