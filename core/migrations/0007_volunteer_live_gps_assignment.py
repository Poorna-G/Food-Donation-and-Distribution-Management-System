from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ('core', '0006_foodpost_structured_quantity'),
    ]

    operations = [
        migrations.AddField(
            model_name='volunteeravailability',
            name='latitude',
            field=models.DecimalField(blank=True, decimal_places=6, max_digits=9, null=True),
        ),
        migrations.AddField(
            model_name='volunteeravailability',
            name='longitude',
            field=models.DecimalField(blank=True, decimal_places=6, max_digits=9, null=True),
        ),
        migrations.AddField(
            model_name='volunteeravailability',
            name='location_updated_at',
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='hungerreport',
            name='assignment_distance_km',
            field=models.DecimalField(blank=True, decimal_places=2, max_digits=9, null=True),
        ),
    ]
