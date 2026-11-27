from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.urls import reverse
from django.utils.html import format_html
from .models import (
    AdminUser,
    GuestApplication,
    GuestApplicationImage,
    PortfolioItem,
    Service,
    TimeSlot,
)

admin.site.site_header = 'V.YANKEL — Панель управления студией'
admin.site.site_title = 'V.YANKEL Admin'
admin.site.index_title = 'Управление записями, прайсом, слотами и портфолио'


@admin.register(AdminUser)
class CustomAdminUser(UserAdmin):
    list_display = ('username', 'email', 'is_staff', 'last_login')


class TimeSlotInline(admin.TabularInline):
    model = TimeSlot
    extra = 2
    fields = ('date', 'start_time', 'end_time', 'is_available')


class GuestApplicationImageInline(admin.TabularInline):
    model = GuestApplicationImage
    extra = 0
    max_num = 5
    fields = ('preview', 'image', 'uploaded_at')
    readonly_fields = ('preview', 'uploaded_at')

    @admin.display(description='Предпросмотр')
    def preview(self, obj):
        if not obj.pk:
            return 'Сохраните фото, чтобы открыть его.'
        url = reverse('private-application-image', args=[obj.pk])
        return format_html(
            '<a href="{}" target="_blank" rel="noopener"><img src="{}" '
            'alt="Фото клиента" style="width: 96px; height: 72px; object-fit: cover; '
            'border-radius: 8px;"></a>',
            url,
            url,
        )


@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ('id', 'title', 'price', 'duration_minutes', 'available_slots_count')
    list_editable = ('price', 'duration_minutes')
    search_fields = ('title', 'description')
    inlines = [TimeSlotInline]

    @admin.display(description='Свободных окон')
    def available_slots_count(self, obj):
        return obj.slots.filter(is_available=True).count()


@admin.register(TimeSlot)
class TimeSlotAdmin(admin.ModelAdmin):
    list_display = ('id', 'date', 'start_time', 'end_time', 'service', 'is_available')
    list_editable = ('is_available',)
    list_filter = ('date', 'is_available', 'service')
    date_hierarchy = 'date'


@admin.register(GuestApplication)
class GuestApplicationAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'guest_name',
        'guest_phone',
        'service',
        'slot_info',
        'reference_image_count',
        'base_price_display',
        'final_price',
        'status',
        'created_at',
    )
    list_editable = ('final_price', 'status')
    list_filter = ('status', 'service', 'slot__date')
    search_fields = ('guest_name', 'guest_phone', 'guest_comment', 'admin_note')
    readonly_fields = ('created_at',)
    actions = ['approve_applications', 'reject_applications']

    fieldsets = (
        ('Данные клиента и записи', {
            'fields': ('guest_name', 'guest_phone', 'service', 'slot', 'guest_comment', 'created_at')
        }),
        ('Решение мастера и расчёт стоимости окрашивания', {
            'fields': ('status', 'final_price', 'admin_note'),
        }),
    )
    inlines = [GuestApplicationImageInline]

    @admin.display(description='Фото')
    def reference_image_count(self, obj):
        return obj.reference_images.count()

    @admin.display(description='Дата и время')
    def slot_info(self, obj):
        return f'{obj.slot.date:%d.%m.%Y} | {obj.slot.start_time:%H:%M}–{obj.slot.end_time:%H:%M}'

    @admin.display(description='Базовая цена')
    def base_price_display(self, obj):
        return f'{obj.service.price} ₽'

    @admin.action(description='Одобрить выбранные заявки')
    def approve_applications(self, request, queryset):
        for app in queryset:
            app.status = GuestApplication.Status.CONFIRMED
            app.slot.is_available = False
            app.slot.save(update_fields=['is_available'])
            app.save()
        self.message_user(request, f'Одобрено заявок: {queryset.count()}')

    @admin.action(description='Отклонить заявки и освободить слоты')
    def reject_applications(self, request, queryset):
        for app in queryset:
            app.status = GuestApplication.Status.REJECTED
            app.slot.is_available = True
            app.slot.save(update_fields=['is_available'])
            app.save()
        self.message_user(request, f'Отклонено заявок и освобождено слотов: {queryset.count()}')

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if obj.status == GuestApplication.Status.REJECTED:
            obj.slot.is_available = True
        else:
            obj.slot.is_available = False
        obj.slot.save(update_fields=['is_available'])


@admin.register(PortfolioItem)
class PortfolioItemAdmin(admin.ModelAdmin):
    list_display = ('id', 'preview_image', 'title', 'admin', 'uploaded_at')
    search_fields = ('title', 'description')
    readonly_fields = ('preview_image', 'uploaded_at')

    @admin.display(description='Превью')
    def preview_image(self, obj):
        url = obj.image.url if obj.image else obj.image_url
        if url:
            return format_html(
                '<img src="{}" style="width: 60px; height: 60px; object-fit: cover; border-radius: 8px;" />',
                url
            )
        return 'Нет фото'

    def save_model(self, request, obj, form, change):
        if not obj.admin:
            obj.admin = request.user
        super().save_model(request, obj, form, change)