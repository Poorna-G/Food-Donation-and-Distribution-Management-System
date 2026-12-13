from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ('core', '0007_volunteer_live_gps_assignment'),
    ]

    operations = [
        migrations.AddField(
            model_name='pickup',
            name='hunger_report',
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name='food_pickups',
                to='core.hungerreport',
            ),
        ),
    ]
