import booking.storage
import booking.validators
import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('booking', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='GuestApplicationImage',
            fields=[
                (
                    'id',
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name='ID',
                    ),
                ),
                (
                    'image',
                    models.ImageField(
                        upload_to='references/',
                        validators=[booking.validators.validate_uploaded_image],
                        storage=booking.storage.PrivateMediaStorage(),
                        verbose_name='Фото-референс',
                    ),
                ),
                (
                    'uploaded_at',
                    models.DateTimeField(auto_now_add=True, verbose_name='Дата загрузки'),
                ),
                (
                    'application',
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name='reference_images',
                        to='booking.guestapplication',
                        verbose_name='Заявка',
                    ),
                ),
            ],
            options={
                'verbose_name': 'Фото к заявке',
                'verbose_name_plural': 'Фото к заявкам',
                'ordering': ['uploaded_at'],
            },
        ),
        migrations.AlterField(
            model_name='portfolioitem',
            name='image',
            field=models.ImageField(
                blank=True,
                help_text='JPG, PNG или WebP, до 10 МБ.',
                null=True,
                upload_to='portfolio/',
                validators=[booking.validators.validate_uploaded_image],
                verbose_name='Фотография работы',
            ),
        ),
    ]
