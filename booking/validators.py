from django.core.exceptions import ValidationError

MAX_REFERENCE_IMAGES = 5
MAX_IMAGE_SIZE = 10 * 1024 * 1024
ALLOWED_IMAGE_FORMATS = frozenset({'JPEG', 'PNG', 'WEBP'})


def validate_uploaded_image(upload):
    if upload.size > MAX_IMAGE_SIZE:
        raise ValidationError('Размер изображения не должен превышать 10 МБ.')

    image_format = getattr(getattr(upload, 'image', None), 'format', None)
    if image_format not in ALLOWED_IMAGE_FORMATS:
        raise ValidationError('Поддерживаются только изображения JPG, PNG и WebP.')
