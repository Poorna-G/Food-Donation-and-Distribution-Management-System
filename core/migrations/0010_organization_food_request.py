import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models
class Migration(migrations.Migration):
    dependencies = [('core', '0009_donor_private_pickup_location'), migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.CreateModel(name='OrganizationFoodRequest', fields=[
            ('id', models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
            ('requested_at', models.DateTimeField(auto_now_add=True)),
            ('status', models.CharField(choices=[('Requested','Requested'),('Accepted','Accepted by donor'),('Assigned','Volunteer assigned'),('Delivered','Delivered to organization'),('Received','Received by organization'),('Rejected','Rejected')], default='Requested', max_length=20)),
            ('delivered_at', models.DateTimeField(blank=True, null=True)), ('received_at', models.DateTimeField(blank=True, null=True)),
            ('food_post', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='organization_requests', to='core.foodpost')),
            ('organization', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='food_requests', to='core.organization')),
            ('volunteer', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='ngo_food_deliveries', to=settings.AUTH_USER_MODEL)),
        ], options={'ordering':['-requested_at']}),
        migrations.AddConstraint(model_name='organizationfoodrequest', constraint=models.UniqueConstraint(fields=('organization','food_post'), name='unique_org_food_request')),
    ]
