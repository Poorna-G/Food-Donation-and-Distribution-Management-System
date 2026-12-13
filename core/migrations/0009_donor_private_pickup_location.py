from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ('core', '0008_pickup_delivery_destination'),
    ]

    operations = [
        migrations.AddField(
            model_name='userprofile',
            name='phone_number',
            field=models.CharField(blank=True, max_length=20),
        ),
        migrations.AddField(
            model_name='pickup',
            name='donor_pickup_latitude',
            field=models.DecimalField(blank=True, decimal_places=6, max_digits=9, null=True),
        ),
        migrations.AddField(
            model_name='pickup',
            name='donor_pickup_longitude',
            field=models.DecimalField(blank=True, decimal_places=6, max_digits=9, null=True),
        ),
        migrations.AddField(
            model_name='pickup',
            name='donor_location_shared_at',
            field=models.DateTimeField(blank=True, null=True),
        ),
    ]
