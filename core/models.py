from django.db import models
from django.contrib.auth.models import User


# 👤 USER PROFILE (Role-based system)
class UserProfile(models.Model):
    ROLE_CHOICES = (
        ('donor', 'Donor'),
        ('volunteer', 'Volunteer'),
    )

    user = models.OneToOneField(User, on_delete=models.CASCADE)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES)
    phone_number = models.CharField(max_length=20, blank=True)

    def __str__(self):
        return self.user.username


# 🍱 FOOD POST
class FoodPost(models.Model):
    QUANTITY_UNIT_CHOICES = (
        ('kg', 'Kilograms (kg)'),
        ('g', 'Grams (g)'),
    )

    donor = models.ForeignKey(User, on_delete=models.CASCADE)
    food_name = models.CharField(max_length=100)
    # Keep the original text field so existing records and templates remain compatible.
    quantity = models.CharField(max_length=50)
    # Structured mass fields are used for accurate impact calculations.
    # Historical records remain NULL until their quantity is confirmed by a donor.
    quantity_value = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    quantity_unit = models.CharField(max_length=2, choices=QUANTITY_UNIT_CHOICES, default='kg')
    location = models.CharField(max_length=200)
    expiry_time = models.DateTimeField()
    description = models.TextField(blank=True)
    status = models.CharField(max_length=20, default='Available')

    def __str__(self):
        return self.food_name


# 🙋 REQUEST SYSTEM
class Request(models.Model):
    STATUS_CHOICES = (
        ('Requested', 'Requested'),
        ('Accepted', 'Accepted'),
        ('Rejected', 'Rejected'),
    )

    food_post = models.ForeignKey(FoodPost, on_delete=models.CASCADE)
    volunteer = models.ForeignKey(User, on_delete=models.CASCADE)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Requested')

    def __str__(self):
        return f"{self.volunteer.username} → {self.food_post.food_name}"


# 🚚 PICKUP SYSTEM
class Pickup(models.Model):
    STATUS_CHOICES = (
        ('Pending', 'Pending'),
        ('Picked', 'Picked'),
        ('Delivered', 'Delivered'),
    )

    request = models.OneToOneField(Request, on_delete=models.CASCADE)
    pickup_time = models.DateTimeField(auto_now_add=True)
    delivery_status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='Pending'
    )
    qr_token = models.UUIDField(default=__import__('uuid').uuid4, unique=True, editable=False)
    qr_verified_at = models.DateTimeField(null=True, blank=True)
    destination_hunger_report = models.ForeignKey(
        'HungerReport', null=True, blank=True, on_delete=models.SET_NULL,
        related_name='destination_pickups'
    )
    alternate_destination = models.CharField(max_length=255, blank=True)
    destination_latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    destination_longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    delivery_started_at = models.DateTimeField(null=True, blank=True)
    delivered_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.request.food_post.food_name} - {self.delivery_status}"

# PUBLIC HUNGER LOCATION REPORTING
class HungerReport(models.Model):
    URGENCY_CHOICES = (
        ('normal', 'Normal'),
        ('urgent', 'Urgent'),
        ('emergency', 'Emergency'),
    )
    STATUS_CHOICES = (
        ('pending', 'Pending review'),
        ('approved', 'Approved'),
        ('assigned', 'Assigned to volunteer'),
        ('verified', 'Verified on site'),
        ('delivered', 'Food delivered'),
        ('flagged', 'Flagged by volunteer'),
        ('rejected', 'Rejected'),
    )

    reporter_name = models.CharField(max_length=100, blank=True)
    # Private contact detail: never displayed on the volunteer/public pages.
    reporter_phone = models.CharField(max_length=20, blank=True)
    location = models.CharField(max_length=255)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    people_count = models.PositiveIntegerField()
    food_needed = models.TextField()
    evidence_photo = models.ImageField(upload_to='hunger_evidence/%Y/%m/', null=True, blank=True)
    on_site_verified_at = models.DateTimeField(null=True, blank=True)
    verification_notes = models.TextField(blank=True)
    urgency = models.CharField(max_length=20, choices=URGENCY_CHOICES, default='normal')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    assigned_volunteer = models.ForeignKey(
        User, null=True, blank=True, on_delete=models.SET_NULL,
        related_name='assigned_hunger_reports'
    )
    assignment_distance_km = models.DecimalField(max_digits=9, decimal_places=2, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    delivered_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Public hunger report'
        verbose_name_plural = 'Public hunger reports'

    def __str__(self):
        return f"{self.location} — {self.people_count} people ({self.get_status_display()})"


# ORGANIZATION / NGO REGISTRATION
class Organization(models.Model):
    TYPE_CHOICES = (
        ('ngo', 'NGO'),
        ('community_kitchen', 'Community kitchen'),
        ('orphanage', 'Orphanage'),
        ('old_age_home', 'Old-age home'),
        ('shelter', 'Shelter'),
        ('other', 'Other'),
    )
    STATUS_CHOICES = (
        ('pending', 'Pending verification'),
        ('verified', 'Verified'),
        ('rejected', 'Rejected'),
    )
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='organizations')
    name = models.CharField(max_length=160)
    organization_type = models.CharField(max_length=30, choices=TYPE_CHOICES)
    contact_person = models.CharField(max_length=120)
    phone = models.CharField(max_length=20)
    email = models.EmailField(blank=True)
    address = models.CharField(max_length=255)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    description = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} ({self.get_status_display()})"


# Volunteer availability is an opt-in control; no background tracking when off duty.
class VolunteerAvailability(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='volunteer_availability')
    is_available = models.BooleanField(default=False)
    # Current GPS position is stored only while the volunteer is opted in.
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    location_updated_at = models.DateTimeField(null=True, blank=True)
    last_assigned_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.user.username}: {'Available' if self.is_available else 'Unavailable'}"


# A short-lived delivery tracking point. Only the assigned volunteer can update it.
class DeliveryLocation(models.Model):
    pickup = models.ForeignKey(Pickup, on_delete=models.CASCADE, related_name='tracking_points')
    volunteer = models.ForeignKey(User, on_delete=models.CASCADE)
    latitude = models.DecimalField(max_digits=9, decimal_places=6)
    longitude = models.DecimalField(max_digits=9, decimal_places=6)
    recorded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-recorded_at']

    def __str__(self):
        return f"Pickup {self.pickup_id} location at {self.recorded_at}"


class HungerReportSpam(models.Model):
    REASON_CHOICES = (
        ('not_found', 'People/location not found'),
        ('wrong_location', 'Incorrect location'),
        ('misleading_photo', 'Photo does not match the situation'),
        ('duplicate', 'Duplicate report'),
        ('other', 'Other concern'),
    )
    report = models.ForeignKey(HungerReport, on_delete=models.CASCADE, related_name='spam_flags')
    volunteer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='hunger_spam_flags')
    reason = models.CharField(max_length=30, choices=REASON_CHOICES)
    details = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        constraints = [models.UniqueConstraint(fields=['report', 'volunteer'], name='unique_volunteer_spam_flag')]

    def __str__(self):
        return f'Report #{self.report_id} flagged by {self.volunteer.username}'


class OrganizationFoodRequest(models.Model):
    STATUS_CHOICES = (
        ('Requested', 'Requested'),
        ('Accepted', 'Accepted by donor'),
        ('Assigned', 'Volunteer assigned'),
        ('Delivered', 'Delivered to organization'),
        ('Received', 'Received by organization'),
        ('Rejected', 'Rejected'),
    )
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name='food_requests')
    food_post = models.ForeignKey(FoodPost, on_delete=models.CASCADE, related_name='organization_requests')
    requested_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Requested')
    volunteer = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name='ngo_food_deliveries')
    delivered_at = models.DateTimeField(null=True, blank=True)
    received_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-requested_at']
        constraints = [
            models.UniqueConstraint(fields=['organization', 'food_post'], name='unique_org_food_request')
        ]

    def __str__(self):
        return f"{self.organization.name} - {self.food_post.food_name} ({self.status})"
