from django.contrib import admin   
from .models import FoodPost, Request

admin.site.register(FoodPost)
admin.site.register(Request)

from .models import HungerReport, HungerReportSpam


@admin.register(HungerReport)
class HungerReportAdmin(admin.ModelAdmin):
    list_display = ('id', 'location', 'people_count', 'urgency', 'status', 'assigned_volunteer', 'assignment_distance_km', 'created_at')
    list_filter = ('status', 'urgency', 'created_at')
    search_fields = ('location', 'reporter_name', 'reporter_phone', 'food_needed')
    readonly_fields = ('created_at', 'updated_at', 'delivered_at', 'on_site_verified_at', 'assignment_distance_km')
    list_editable = ('status',)
    ordering = ('status', '-created_at')


from django.contrib import messages
from .models import Organization, VolunteerAvailability, DeliveryLocation


@admin.register(Organization)
class OrganizationAdmin(admin.ModelAdmin):
    list_display = ('name', 'organization_type', 'phone', 'status', 'created_at')
    list_filter = ('status', 'organization_type')
    search_fields = ('name', 'contact_person', 'phone', 'address')
    list_editable = ('status',)


@admin.register(VolunteerAvailability)
class VolunteerAvailabilityAdmin(admin.ModelAdmin):
    list_display = ('user', 'is_available', 'latitude', 'longitude', 'location_updated_at', 'last_assigned_at')
    list_filter = ('is_available',)
    search_fields = ('user__username',)
    readonly_fields = ('latitude', 'longitude', 'location_updated_at')


@admin.register(DeliveryLocation)
class DeliveryLocationAdmin(admin.ModelAdmin):
    list_display = ('pickup', 'volunteer', 'recorded_at')
    list_filter = ('recorded_at',)
    readonly_fields = ('pickup', 'volunteer', 'latitude', 'longitude', 'recorded_at')


@admin.action(description='Approve and assign to the nearest volunteer with fresh GPS')
def approve_and_assign_reports(modeladmin, request, queryset):
    from .views import assign_hunger_report
    assigned = 0
    for report in queryset.filter(status='pending'):
        report.status = 'approved'
        report.save(update_fields=['status', 'updated_at'])
        if assign_hunger_report(report):
            assigned += 1
    modeladmin.message_user(request, f'{assigned} report(s) assigned to the nearest volunteers with fresh GPS. Reports without usable GPS or destination coordinates remain approved.', messages.SUCCESS)


HungerReportAdmin.actions = [approve_and_assign_reports]


@admin.register(HungerReportSpam)
class HungerReportSpamAdmin(admin.ModelAdmin):
    list_display = ('report', 'volunteer', 'reason', 'created_at')
    list_filter = ('reason', 'created_at')
    search_fields = ('report__location', 'volunteer__username', 'details')
    readonly_fields = ('created_at',)

from .models import OrganizationFoodRequest
@admin.register(OrganizationFoodRequest)
class OrganizationFoodRequestAdmin(admin.ModelAdmin):
    list_display = ('organization', 'food_post', 'status', 'volunteer', 'requested_at', 'delivered_at', 'received_at')
    list_filter = ('status', 'requested_at')
    search_fields = ('organization__name', 'food_post__food_name', 'volunteer__username')
    readonly_fields = ('requested_at', 'delivered_at', 'received_at')
