# Generated for food expiry and safety management.
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0009_donor_private_pickup_location'),
    ]

    operations = [
        migrations.AddField(
            model_name='foodpost',
            name='prepared_at',
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='foodpost',
            name='storage_condition',
            field=models.CharField(blank=True, choices=[('room', 'Room temperature'), ('refrigerated', 'Refrigerated (0–5°C)'), ('frozen', 'Frozen (−18°C or below)'), ('hot', 'Hot-held (above 60°C)')], max_length=20),
        ),
        migrations.AddField(
            model_name='foodpost',
            name='allergens',
            field=models.CharField(blank=True, help_text='List known allergens, or write None known.', max_length=500),
        ),
        migrations.AddField(
            model_name='foodpost',
            name='storage_temperature_c',
            field=models.DecimalField(blank=True, decimal_places=2, max_digits=5, null=True),
        ),
        migrations.AddField(
            model_name='foodpost',
            name='safety_confirmed',
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name='foodpost',
            name='safety_notes',
            field=models.TextField(blank=True),
        ),
    ]
