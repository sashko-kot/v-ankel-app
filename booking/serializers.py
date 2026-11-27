import re
from django.db import transaction
from rest_framework import serializers
from .models import Service, TimeSlot, GuestApplication, GuestApplicationImage, PortfolioItem
from .validators import MAX_REFERENCE_IMAGES, validate_uploaded_image


class ServiceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Service
        fields = ['id', 'title', 'description', 'price', 'duration_minutes']


class TimeSlotSerializer(serializers.ModelSerializer):
    service_title = serializers.ReadOnlyField(source='service.title')

    class Meta:
        model = TimeSlot
        fields = ['id', 'service', 'service_title', 'date', 'start_time', 'end_time', 'is_available']

    def validate(self, attrs):
        start = attrs.get('start_time', getattr(self.instance, 'start_time', None))
        end = attrs.get('end_time', getattr(self.instance, 'end_time', None))
        if start and end and start >= end:
            raise serializers.ValidationError('Время окончания слота должно быть позже времени начала.')
        return attrs


class GuestApplicationCreateSerializer(serializers.ModelSerializer):
    """Сериализатор для публичной формы записи гостя (POST /api/applications/)"""
    reference_images = serializers.ListField(
        child=serializers.ImageField(validators=[validate_uploaded_image]),
        required=False,
        max_length=MAX_REFERENCE_IMAGES,
        allow_empty=True,
        write_only=True,
    )

    class Meta:
        model = GuestApplication
        fields = [
            'id', 'service', 'slot',
            'guest_name', 'guest_phone', 'guest_comment',
            'reference_images',
            'status', 'created_at'
        ]
        read_only_fields = ['id', 'status', 'created_at']

    def validate_guest_name(self, value):
        if len(value.strip()) < 2:
            raise serializers.ValidationError('Имя должно содержать минимум 2 символа.')
        return value.strip()

    def validate_guest_phone(self, value):
        cleaned = value.strip()
        phone_pattern = r'^(\+7|7|8)?[\s\-]?\(?[0-9]{3}\)?[\s\-]?[0-9]{3}[\s\-]?[0-9]{2}[\s\-]?[0-9]{2}$'
        if not re.match(phone_pattern, cleaned) and not cleaned.startswith('@'):
            raise serializers.ValidationError('Укажите корректный номер телефона РФ или ник в Telegram (@username).')
        return cleaned

    def validate(self, attrs):
        service = attrs['service']
        slot = attrs['slot']

        if slot.service_id != service.id:
            raise serializers.ValidationError({'slot': 'Выбранный слот не относится к указанной услуге.'})

        if not slot.is_available:
            raise serializers.ValidationError({'slot': 'К сожалению, этот слот уже занят. Выберите другое время.'})

        return attrs

    def create(self, validated_data):
        reference_images = validated_data.pop('reference_images', [])
        with transaction.atomic():
            slot = TimeSlot.objects.select_for_update().get(pk=validated_data['slot'].pk)
            if not slot.is_available:
                raise serializers.ValidationError({'slot': 'Слот только что был забронирован другим клиентом.'})

            slot.is_available = False
            slot.save(update_fields=['is_available'])

            application = GuestApplication.objects.create(**validated_data)
            for image in reference_images:
                GuestApplicationImage.objects.create(application=application, image=image)
            return application


class GuestApplicationAdminSerializer(serializers.ModelSerializer):
    """Сериализатор для управления заявками, одобрения и выставления окончательной цены"""
    service_title = serializers.ReadOnlyField(source='service.title')
    base_price = serializers.ReadOnlyField(source='service.price')
    slot_date = serializers.ReadOnlyField(source='slot.date')
    slot_time = serializers.SerializerMethodField()

    class Meta:
        model = GuestApplication
        fields = [
            'id', 'service', 'service_title', 'base_price',
            'final_price', 'admin_note',
            'slot', 'slot_date', 'slot_time',
            'guest_name', 'guest_phone', 'guest_comment',
            'status', 'created_at'
        ]
        read_only_fields = ['id', 'service', 'slot', 'guest_name', 'guest_phone', 'guest_comment', 'created_at']

    def get_slot_time(self, obj):
        return f'{obj.slot.start_time:%H:%M} - {obj.slot.end_time:%H:%M}'

    def validate_final_price(self, value):
        if value is not None and value < 0:
            raise serializers.ValidationError('Стоимость не может быть отрицательной.')
        return value

    def update(self, instance, validated_data):
        new_status = validated_data.get('status', instance.status)
        old_status = instance.status

        with transaction.atomic():
            instance.status = new_status
            if 'final_price' in validated_data:
                instance.final_price = validated_data['final_price']
            if 'admin_note' in validated_data:
                instance.admin_note = validated_data['admin_note']
            instance.save()

            if new_status == GuestApplication.Status.REJECTED and old_status != GuestApplication.Status.REJECTED:
                instance.slot.is_available = True
                instance.slot.save(update_fields=['is_available'])
            elif new_status in (GuestApplication.Status.NEW, GuestApplication.Status.CONFIRMED):
                instance.slot.is_available = False
                instance.slot.save(update_fields=['is_available'])

        return instance


class PortfolioItemSerializer(serializers.ModelSerializer):
    admin_username = serializers.ReadOnlyField(source='admin.username')

    class Meta:
        model = PortfolioItem
        fields = ['id', 'admin_username', 'title', 'image', 'image_url', 'description', 'uploaded_at']
        read_only_fields = ['id', 'admin_username', 'uploaded_at']