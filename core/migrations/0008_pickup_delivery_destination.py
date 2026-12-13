from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ('core', '0007_volunteer_live_gps_assignment'),
    ]

    operations = [
        migrations.AddField(
            model_name='pickup',
            name='destination_hunger_report',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='destination_pickups', to='core.hungerreport'),
        ),
        migrations.AddField(
            model_name='pickup',
            name='alternate_destination',
            field=models.CharField(blank=True, max_length=255),
        ),
        migrations.AddField(
            model_name='pickup',
            name='destination_latitude',
            field=models.DecimalField(blank=True, decimal_places=6, max_digits=9, null=True),
        ),
        migrations.AddField(
            model_name='pickup',
            name='destination_longitude',
            field=models.DecimalField(blank=True, decimal_places=6, max_digits=9, null=True),
        ),
        migrations.AddField(
            model_name='pickup',
            name='delivery_started_at',
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='pickup',
            name='delivered_at',
            field=models.DateTimeField(blank=True, null=True),
        ),
    ]
