from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ('core', '0005_volunteer_onsite_verification'),
    ]

    operations = [
        migrations.AddField(
            model_name='foodpost',
            name='quantity_value',
            field=models.DecimalField(blank=True, decimal_places=2, max_digits=10, null=True),
        ),
        migrations.AddField(
            model_name='foodpost',
            name='quantity_unit',
            field=models.CharField(choices=[('kg', 'Kilograms (kg)'), ('g', 'Grams (g)')], default='kg', max_length=2),
        ),
    ]
