from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('core', '0004_ngo_qr_tracking'),
    ]

    operations = [
        migrations.AlterField(
            model_name='hungerreport',
            name='status',
            field=models.CharField(choices=[('pending', 'Pending review'), ('approved', 'Approved'), ('assigned', 'Assigned to volunteer'), ('verified', 'Verified on site'), ('delivered', 'Food delivered'), ('flagged', 'Flagged by volunteer'), ('rejected', 'Rejected')], default='pending', max_length=20),
        ),
        migrations.AddField(
            model_name='hungerreport', name='evidence_photo',
            field=models.ImageField(blank=True, null=True, upload_to='hunger_evidence/%Y/%m/'),
        ),
        migrations.AddField(
            model_name='hungerreport', name='on_site_verified_at',
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='hungerreport', name='verification_notes',
            field=models.TextField(blank=True),
        ),
        migrations.CreateModel(
            name='HungerReportSpam',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('reason', models.CharField(choices=[('not_found', 'People/location not found'), ('wrong_location', 'Incorrect location'), ('misleading_photo', 'Photo does not match the situation'), ('duplicate', 'Duplicate report'), ('other', 'Other concern')], max_length=30)),
                ('details', models.TextField(blank=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('report', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='spam_flags', to='core.hungerreport')),
                ('volunteer', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='hunger_spam_flags', to=settings.AUTH_USER_MODEL)),
            ],
            options={'ordering': ['-created_at']},
        ),
        migrations.AddConstraint(
            model_name='hungerreportspam',
            constraint=models.UniqueConstraint(fields=('report', 'volunteer'), name='unique_volunteer_spam_flag'),
        ),
    ]
