from django.urls import reverse
from django.shortcuts import render, redirect
from .models import FoodPost, Request, Pickup
from .forms import FoodPostForm
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import login, authenticate
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.decorators import login_required, user_passes_test
from django.views.decorators.http import require_POST, require_GET
from .models import Request
from .models import Pickup
from .decorators import donor_required, volunteer_required
from .models import UserProfile, Organization, OrganizationFoodRequest
from django.utils import timezone
from datetime import timedelta
from django.shortcuts import get_object_or_404, redirect


# ✅ HOME VIEW WITH PUBLIC COMMUNITY IMPACT SUMMARY
def expire_old_food_posts():
    """Automatically mark food as expired 7 hours after it was listed."""
    now = timezone.now()
    FoodPost.objects.filter(expiry_time__lte=now).exclude(
        status__in=['Delivered', 'Expired']
    ).update(status='Expired')


def home(request):
    expire_old_food_posts()
    foods = FoodPost.objects.filter(expiry_time__gt=timezone.now()).exclude(status='Expired').order_by('-id')

    # Count only completed deliveries so public impact figures are not inflated
    # by food posts or hunger reports that are still pending.
    delivered_pickups = Pickup.objects.filter(delivery_status='Delivered')
    delivered_food_ids = delivered_pickups.values('request__food_post_id').distinct()
    food_donations_delivered = FoodPost.objects.filter(pk__in=delivered_food_ids).count()

    # Sum only structured quantities from completed food-post deliveries.
    # Legacy free-text quantities are deliberately excluded rather than guessed.
    delivered_food_quantity = FoodPost.objects.filter(
        pk__in=delivered_food_ids,
        quantity_value__isnull=False,
    ).aggregate(
        total=Sum(Case(
            When(quantity_unit='kg', then=F('quantity_value')),
            When(
                quantity_unit='g',
                then=ExpressionWrapper(
                    F('quantity_value') * Value(0.001),
                    output_field=DecimalField(max_digits=14, decimal_places=5),
                ),
            ),
            default=Value(0),
            output_field=DecimalField(max_digits=14, decimal_places=5),
        ))
    )['total'] or 0

    delivered_hunger_reports = HungerReport.objects.filter(status='delivered')
    hunger_locations_served = delivered_hunger_reports.count()
    people_supported = delivered_hunger_reports.aggregate(
        total=Sum('people_count')
    )['total'] or 0

    impact_stats = {
        'food_donations_delivered': food_donations_delivered,
        'food_kg_saved': delivered_food_quantity,
        'hunger_locations_served': hunger_locations_served,
        'people_supported': people_supported,
    }
    return render(request, 'core/home.html', {
        'foods': foods,
        'impact_stats': impact_stats,
    })


# ✅ ADD FOOD (PROTECTED)
@login_required
@donor_required
def add_food(request):
    if request.method == 'POST':
        form = FoodPostForm(request.POST)
        if form.is_valid():
            food = form.save(commit=False)

            # 🔥 REAL USER (IMPORTANT CHANGE)
            food.donor = request.user
            # Donors do not choose an expiry time: every listing is valid for 7 hours.
            food.expiry_time = timezone.now() + timedelta(hours=7)
            food.status = 'Available'

            food.save()
            return redirect('home')
    else:
        form = FoodPostForm()

    return render(request, 'core/add_food.html', {'form': form})


# ✅ REGISTER VIEW
def register(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        role = request.POST.get('role')

        if form.is_valid():
            user = form.save()

            UserProfile.objects.create(
                user=user,
                role=role
            )

            login(request, user)
            return redirect('home')
    else:
        form = UserCreationForm()

    return render(
        request,
        'core/register.html',
        {'form': form}
    )

@login_required
@volunteer_required
def request_food(request, food_id):
    expire_old_food_posts()
    food = get_object_or_404(FoodPost, id=food_id)
    if food.expiry_time <= timezone.now() or food.status != 'Available':
        messages.error(request, 'This food is no longer available or its 7-hour safety window has ended.')
        return redirect('home')

    # prevent duplicate request
    if not Request.objects.filter(food_post=food, volunteer=request.user).exists():
        Request.objects.create(
            food_post=food,
            volunteer=request.user
        )

        # update food status
        food.status = "Requested"
        food.save()

    return redirect('home')

@login_required
@volunteer_required
def my_requests(request):
    requests = Request.objects.filter(volunteer=request.user)
    return render(request, 'core/my_requests.html', {'requests': requests})

@login_required
@donor_required
def manage_requests(request):
    # Donors can see the pickup QR once they accept a volunteer's request.
    requests = Request.objects.filter(food_post__donor=request.user).select_related(
        'food_post', 'volunteer'
    ).order_by('-id')
    return render(request, 'core/manage_requests.html', {'requests': requests})

@login_required
@donor_required
def accept_request(request, request_id):
    expire_old_food_posts()
    req = get_object_or_404(Request, id=request_id, food_post__donor=request.user)
    if req.food_post.expiry_time <= timezone.now() or req.food_post.status == 'Expired':
        req.status = 'Rejected'
        req.save(update_fields=['status'])
        messages.error(request, 'This food has expired and cannot be accepted for pickup.')
        return redirect('manage_requests')

    req.status = "Accepted"
    req.save()

    # update food status
    food = req.food_post
    food.status = "Accepted"
    food.save()

    # create pickup
    Pickup.objects.create(
        request=req,
        pickup_time=timezone.now(),
        delivery_status="Pending"
    )

    return redirect('manage_requests')


@login_required
@donor_required
def reject_request(request, request_id):
    req = Request.objects.get(id=request_id)

    if req.food_post.donor == request.user:
        req.status = 'Rejected'
        req.save()

    return redirect('manage_requests')

@login_required
@volunteer_required
def my_pickups(request):
    expire_old_food_posts()
    pickups = Pickup.objects.filter(
        request__volunteer=request.user
    ).select_related('request__food_post', 'request__food_post__donor')

    return render(
        request,
        'core/my_pickups.html',
        {'pickups': pickups}
    )


@login_required
@volunteer_required
def update_pickup_status(request, pickup_id, status):
    pickup = Pickup.objects.get(id=pickup_id)

    if pickup.request.volunteer == request.user:
        pickup.delivery_status = status
        pickup.save()

    return redirect('my_pickups')


@login_required
@volunteer_required
@require_POST
def delivered_pickup(request, pickup_id):
    pickup = get_object_or_404(Pickup, id=pickup_id, request__volunteer=request.user)
    if pickup.delivery_status != 'Picked':
        messages.error(request, 'Verify the donor pickup QR before completing delivery.')
        return redirect('delivery_tracking', pickup_id=pickup.id)
    if not (pickup.destination_hunger_report_id or pickup.alternate_destination):
        messages.error(request, 'Choose a delivery destination before marking this pickup delivered.')
        return redirect('delivery_tracking', pickup_id=pickup.id)

    pickup.delivery_status = 'Delivered'
    pickup.delivered_at = timezone.now()
    pickup.save(update_fields=['delivery_status', 'delivered_at'])
    pickup.request.food_post.status = 'Delivered'
    pickup.request.food_post.save(update_fields=['status'])

    if pickup.destination_hunger_report_id:
        report = pickup.destination_hunger_report
        report.status = 'delivered'
        report.delivered_at = timezone.now()
        report.save(update_fields=['status', 'delivered_at', 'updated_at'])

    messages.success(request, 'Delivery marked as completed. Live location sharing has stopped.')
    return redirect('my_pickups')


# PUBLIC HUNGER REPORTING
from django.contrib import messages
from django.db import transaction
from django.utils import timezone
from datetime import timedelta
from .forms import HungerReportForm
from .models import HungerReport


def report_hunger(request):
    """Anyone can report a community food need without creating an account."""
    if request.method == 'POST':
        form = HungerReportForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()  # New reports always start as Pending review.
            return render(request, 'core/hunger_report_success.html')
    else:
        form = HungerReportForm()
    return render(request, 'core/report_hunger.html', {'form': form})


@login_required
@volunteer_required
def hunger_locations(request):
    """Volunteers review new reports and manage their own on-site checks."""
    reports = HungerReport.objects.filter(status__in=['pending', 'approved', 'assigned', 'verified'])
    map_reports = []
    for report in reports:
        if report.latitude is not None and report.longitude is not None:
            map_reports.append({
                'id': report.id,
                'lat': float(report.latitude),
                'lng': float(report.longitude),
                'location': report.location,
                'people': report.people_count,
                'urgency': report.get_urgency_display(),
                'status': report.get_status_display(),
            })
    return render(request, 'core/hunger_locations.html', {
        'reports': reports,
        'map_reports': map_reports,
    })


@login_required
@volunteer_required
def claim_hunger_report(request, report_id):
    if request.method != 'POST':
        return redirect('hunger_locations')
    with transaction.atomic():
        report = HungerReport.objects.select_for_update().filter(
            id=report_id, status__in=['pending', 'approved']
        ).first()
        if report:
            report.status = 'assigned'
            report.assigned_volunteer = request.user
            report.save(update_fields=['status', 'assigned_volunteer', 'updated_at'])
            messages.success(request, 'You have been assigned to this hunger report.')
        else:
            messages.warning(request, 'This report is no longer available. Please refresh the list.')
    return redirect('hunger_locations')


@login_required
@volunteer_required
def complete_hunger_report(request, report_id):
    if request.method == 'POST':
        report = get_object_or_404(
            HungerReport, id=report_id, assigned_volunteer=request.user, status='verified'
        )
        report.status = 'delivered'
        report.delivered_at = timezone.now()
        report.save(update_fields=['status', 'delivered_at', 'updated_at'])
        messages.success(request, 'Food delivery marked as completed. Thank you!')
    return redirect('hunger_locations')


@login_required
@volunteer_required
@require_POST
def verify_hunger_report_on_site(request, report_id):
    report = get_object_or_404(HungerReport, id=report_id, assigned_volunteer=request.user, status='assigned')
    report.on_site_verified_at = timezone.now()
    report.verification_notes = request.POST.get('verification_notes', '').strip()[:2000]
    report.status = 'verified'
    report.save(update_fields=['on_site_verified_at', 'verification_notes', 'status', 'updated_at'])
    messages.success(request, 'On-site verification saved. You can now mark the food as delivered.')
    return redirect('hunger_locations')


@login_required
@volunteer_required
@require_POST
def flag_hunger_report_spam(request, report_id):
    from .models import HungerReportSpam
    report = get_object_or_404(HungerReport, id=report_id, assigned_volunteer=request.user, status='assigned')
    reason = request.POST.get('reason', '')
    valid_reasons = {choice[0] for choice in HungerReportSpam.REASON_CHOICES}
    if reason not in valid_reasons:
        messages.error(request, 'Choose a valid reason for flagging this report.')
        return redirect('hunger_locations')
    HungerReportSpam.objects.get_or_create(
        report=report, volunteer=request.user,
        defaults={'reason': reason, 'details': request.POST.get('details', '').strip()[:2000]}
    )
    report.status = 'flagged'
    report.save(update_fields=['status', 'updated_at'])
    messages.warning(request, 'Report flagged for admin review. It has not been automatically marked as fraudulent.')
    return redirect('hunger_locations')


# ORGANIZATION REGISTRATION, VOLUNTEER AVAILABILITY, QR PICKUP AND LIVE TRACKING
import io
import json
import qrcode
from django.http import HttpResponse, JsonResponse, HttpResponseForbidden
from django.views.decorators.http import require_POST, require_GET
from django.utils import timezone
from datetime import timedelta
from django.db.models import Count, Q, Sum, Case, When, F, Value, DecimalField, ExpressionWrapper
from django.db.models.functions import TruncMonth
from django.contrib.auth.models import User
from .models import Organization, VolunteerAvailability, DeliveryLocation, Pickup
from .forms import OrganizationForm


def organization_register(request):
    # Public registration: create an account and submit the organization profile together.
    if request.method == 'POST':
        user_form = UserCreationForm(request.POST)
        organization_form = OrganizationForm(request.POST)
        if user_form.is_valid() and organization_form.is_valid():
            user = user_form.save()
            organization = organization_form.save(commit=False)
            organization.user = user
            organization.save()
            messages.success(
                request,
                'Registration submitted. Your organization will be able to request food after admin verification.'
            )
            return redirect('login')
    else:
        user_form = UserCreationForm()
        organization_form = OrganizationForm()

    return render(request, 'core/organization_register.html', {
        'user_form': user_form,
        'form': organization_form,
    })


@login_required
@volunteer_required
def volunteer_availability(request):
    profile, _ = VolunteerAvailability.objects.get_or_create(user=request.user)
    if request.method == 'POST':
        profile.is_available = request.POST.get('is_available') == 'on'
        if not profile.is_available:
            # Stop retaining the volunteer's precise location as soon as they go off duty.
            profile.latitude = None
            profile.longitude = None
            profile.location_updated_at = None
            profile.save(update_fields=[
                'is_available', 'latitude', 'longitude', 'location_updated_at'
            ])
            messages.success(request, 'You are now unavailable. Your saved GPS location has been cleared.')
        else:
            profile.save(update_fields=['is_available'])
            messages.success(request, 'You are marked available. Allow GPS access on this page to receive nearby assignments.')
    return render(request, 'core/volunteer_availability.html', {'profile': profile})


@login_required
@volunteer_required
@require_POST
def update_volunteer_location(request):
    """Receive the logged-in volunteer's GPS point only while they are opted in."""
    from math import isfinite
    profile, _ = VolunteerAvailability.objects.get_or_create(user=request.user)
    if not profile.is_available:
        return JsonResponse({'ok': False, 'message': 'Turn on availability before sharing GPS.'}, status=409)
    try:
        data = json.loads(request.body or '{}')
        latitude = float(data['latitude'])
        longitude = float(data['longitude'])
        if not (isfinite(latitude) and isfinite(longitude)):
            raise ValueError()
        if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
            raise ValueError()
    except (ValueError, KeyError, TypeError, json.JSONDecodeError):
        return JsonResponse({'ok': False, 'message': 'Valid GPS coordinates are required.'}, status=400)

    profile.latitude = latitude
    profile.longitude = longitude
    profile.location_updated_at = timezone.now()
    profile.save(update_fields=['latitude', 'longitude', 'location_updated_at'])
    return JsonResponse({'ok': True, 'message': 'GPS location updated.'})


@login_required
def pickup_qr(request, pickup_id):
    pickup = get_object_or_404(Pickup, id=pickup_id)
    is_donor = pickup.request.food_post.donor_id == request.user.id
    is_assigned_volunteer = pickup.request.volunteer_id == request.user.id
    if not (is_donor or is_assigned_volunteer or request.user.is_staff):
        return HttpResponseForbidden('You are not allowed to view this pickup QR.')
    payload = f'FOODPICKUP:{pickup.qr_token}'
    image = qrcode.make(payload)
    buffer = io.BytesIO()
    image.save(buffer, format='PNG')
    return HttpResponse(buffer.getvalue(), content_type='image/png')


@login_required
@volunteer_required
@require_POST
def verify_pickup_qr(request, token):
    pickup = get_object_or_404(Pickup, qr_token=token, request__volunteer=request.user)
    if pickup.request.food_post.expiry_time <= timezone.now() or pickup.request.food_post.status == 'Expired':
        return JsonResponse({'ok': False, 'message': 'This food has passed its 7-hour expiry window. Do not collect or distribute it.'}, status=410)
    if pickup.qr_verified_at:
        return JsonResponse({'ok': False, 'message': 'This QR code has already been verified.'}, status=409)
    pickup.qr_verified_at = timezone.now()
    pickup.delivery_status = 'Picked'
    pickup.donor_pickup_latitude = None
    pickup.donor_pickup_longitude = None
    pickup.donor_location_shared_at = None
    pickup.save(update_fields=['qr_verified_at', 'delivery_status', 'donor_pickup_latitude', 'donor_pickup_longitude', 'donor_location_shared_at'])
    return JsonResponse({'ok': True, 'message': 'Pickup verified.'})


@login_required
@volunteer_required
@require_POST
def update_delivery_location(request, pickup_id):
    pickup = get_object_or_404(Pickup, id=pickup_id, request__volunteer=request.user)
    if pickup.delivery_status != 'Picked':
        return JsonResponse({'ok': False, 'message': 'Pickup must be verified before delivery tracking starts.'}, status=409)
    if not (pickup.destination_hunger_report_id or pickup.alternate_destination):
        return JsonResponse({'ok': False, 'message': 'Choose a delivery destination first.'}, status=409)
    try:
        data = json.loads(request.body)
        lat, lng = float(data['latitude']), float(data['longitude'])
        if not (-90 <= lat <= 90 and -180 <= lng <= 180):
            raise ValueError()
    except (ValueError, KeyError, TypeError, json.JSONDecodeError):
        return JsonResponse({'ok': False, 'message': 'Valid latitude and longitude are required.'}, status=400)
    DeliveryLocation.objects.create(
        pickup=pickup, volunteer=request.user, latitude=lat, longitude=lng
    )
    if not pickup.delivery_started_at:
        pickup.delivery_started_at = timezone.now()
        pickup.save(update_fields=['delivery_started_at'])
    return JsonResponse({'ok': True, 'message': 'Live location updated.'})


@login_required
@login_required
@donor_required
@require_POST
def share_donor_pickup_location(request, pickup_id):
    # One-time donor GPS snapshot, only after accepting this volunteer.
    pickup = get_object_or_404(Pickup, id=pickup_id, request__food_post__donor=request.user)
    if pickup.request.status != 'Accepted' or pickup.delivery_status != 'Pending':
        return JsonResponse({'ok': False, 'message': 'Location sharing is available only for an accepted, not-yet-picked pickup.'}, status=409)
    try:
        data = json.loads(request.body or '{}')
        lat, lng = float(data['latitude']), float(data['longitude'])
        if not (-90 <= lat <= 90 and -180 <= lng <= 180):
            raise ValueError()
    except (ValueError, KeyError, TypeError, json.JSONDecodeError):
        return JsonResponse({'ok': False, 'message': 'Valid GPS coordinates are required.'}, status=400)
    pickup.donor_pickup_latitude = lat
    pickup.donor_pickup_longitude = lng
    pickup.donor_location_shared_at = timezone.now()
    pickup.save(update_fields=['donor_pickup_latitude', 'donor_pickup_longitude', 'donor_location_shared_at'])
    return JsonResponse({'ok': True, 'message': 'Your pickup location was shared with the accepted volunteer.'})


def delivery_tracking(request, pickup_id):
    pickup = get_object_or_404(Pickup, id=pickup_id)
    is_volunteer = pickup.request.volunteer_id == request.user.id
    is_donor = pickup.request.food_post.donor_id == request.user.id
    if not (is_volunteer or is_donor or request.user.is_staff):
        return HttpResponseForbidden('You are not allowed to view this delivery.')
    latest = pickup.tracking_points.first()
    destinations = HungerReport.objects.filter(
        Q(status='approved') |
        Q(status__in=['assigned', 'verified'], assigned_volunteer=request.user)
    ).order_by('-urgency', '-created_at')
    return render(request, 'core/delivery_tracking.html', {
        'pickup': pickup,
        'latest': latest,
        'can_share': is_volunteer and pickup.delivery_status == 'Picked',
        'can_choose_destination': is_volunteer and pickup.delivery_status == 'Picked',
        'destinations': destinations,
        'is_volunteer': is_volunteer,
        'is_donor': is_donor,
        'donor_private_location': bool(
            is_volunteer and pickup.request.status == 'Accepted'
            and pickup.delivery_status == 'Pending'
            and pickup.donor_pickup_latitude is not None
            and pickup.donor_pickup_longitude is not None
        ),
        'donor_phone': (
            getattr(getattr(pickup.request.food_post.donor, 'userprofile', None), 'phone_number', '')
            if is_volunteer and pickup.request.status == 'Accepted' and pickup.delivery_status == 'Pending'
            else ''
        ),
    })


@login_required
@volunteer_required
@require_POST
def set_pickup_destination(request, pickup_id):
    pickup = get_object_or_404(Pickup, id=pickup_id, request__volunteer=request.user)
    if pickup.delivery_status != 'Picked':
        messages.error(request, 'Scan and verify the donor QR code before choosing a destination.')
        return redirect('delivery_tracking', pickup_id=pickup.id)

    destination_type = request.POST.get('destination_type', 'report')
    if destination_type == 'report':
        report_id = request.POST.get('destination_hunger_report')
        report = get_object_or_404(
            HungerReport,
            Q(status='approved') |
            Q(status__in=['assigned', 'verified'], assigned_volunteer=request.user),
            id=report_id,
        )
        pickup.destination_hunger_report = report
        pickup.alternate_destination = ''
        pickup.destination_latitude = report.latitude
        pickup.destination_longitude = report.longitude
    elif destination_type == 'other':
        address = request.POST.get('alternate_destination', '').strip()
        if not address:
            messages.error(request, 'Enter the other hunger location.')
            return redirect('delivery_tracking', pickup_id=pickup.id)
        try:
            lat_raw = request.POST.get('destination_latitude', '').strip()
            lng_raw = request.POST.get('destination_longitude', '').strip()
            lat = float(lat_raw) if lat_raw else None
            lng = float(lng_raw) if lng_raw else None
            if (lat is None) != (lng is None):
                raise ValueError()
            if lat is not None and not (-90 <= lat <= 90 and -180 <= lng <= 180):
                raise ValueError()
        except ValueError:
            messages.error(request, 'Enter valid map coordinates, or leave both coordinates blank.')
            return redirect('delivery_tracking', pickup_id=pickup.id)
        pickup.destination_hunger_report = None
        pickup.alternate_destination = address
        pickup.destination_latitude = lat
        pickup.destination_longitude = lng
    else:
        messages.error(request, 'Choose a valid delivery destination.')
        return redirect('delivery_tracking', pickup_id=pickup.id)

    pickup.save(update_fields=[
        'destination_hunger_report', 'alternate_destination',
        'destination_latitude', 'destination_longitude'
    ])
    messages.success(request, 'Delivery destination saved.')
    return redirect('delivery_tracking', pickup_id=pickup.id)


@login_required
@require_GET
def delivery_location_data(request, pickup_id):
    pickup = get_object_or_404(Pickup, id=pickup_id)
    if not (
        pickup.request.volunteer_id == request.user.id
        or pickup.request.food_post.donor_id == request.user.id
        or request.user.is_staff
    ):
        return HttpResponseForbidden('Not allowed')
    point = pickup.tracking_points.first()
    if not point:
        return JsonResponse({'available': False})
    destination = None
    if pickup.destination_latitude is not None and pickup.destination_longitude is not None:
        destination = {
            'latitude': float(pickup.destination_latitude),
            'longitude': float(pickup.destination_longitude),
            'label': pickup.destination_hunger_report.location if pickup.destination_hunger_report_id else pickup.alternate_destination,
        }
    return JsonResponse({
        'available': True,
        'latitude': float(point.latitude),
        'longitude': float(point.longitude),
        'recorded_at': point.recorded_at.isoformat(),
        'destination': destination,
    })


def _distance_km(lat1, lon1, lat2, lon2):
    """Haversine straight-line distance between two GPS points."""
    from math import asin, cos, radians, sin, sqrt
    earth_radius_km = 6371.0088
    d_lat = radians(lat2 - lat1)
    d_lon = radians(lon2 - lon1)
    a = sin(d_lat / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(d_lon / 2) ** 2
    return 2 * earth_radius_km * asin(sqrt(min(1, a)))


# Approved hunger reports are assigned to the nearest volunteer with a fresh opt-in GPS point.
def assign_hunger_report(report):
    from datetime import timedelta
    from decimal import Decimal

    if report.status != 'approved' or report.assigned_volunteer_id:
        return None
    # A destination GPS point is required to calculate nearest volunteer.
    if report.latitude is None or report.longitude is None:
        return None

    now = timezone.now()
    fresh_after = now - timedelta(minutes=15)
    candidates = VolunteerAvailability.objects.filter(
        is_available=True,
        latitude__isnull=False,
        longitude__isnull=False,
        location_updated_at__gte=fresh_after,
        user__userprofile__role='volunteer',
    ).annotate(
        active_count=Count(
            'user__assigned_hunger_reports',
            filter=Q(user__assigned_hunger_reports__status='assigned')
        )
    ).select_related('user')

    ranked = []
    for candidate in candidates:
        distance = _distance_km(
            float(report.latitude), float(report.longitude),
            float(candidate.latitude), float(candidate.longitude),
        )
        last_assigned = candidate.last_assigned_at.timestamp() if candidate.last_assigned_at else 0
        # Distance is primary; current workload and last assignment break ties.
        ranked.append((distance, candidate.active_count, last_assigned, candidate))
    if not ranked:
        return None

    ranked.sort(key=lambda item: (item[0], item[1], item[2]))
    distance, _active_count, _last_assigned, candidate = ranked[0]
    report.assigned_volunteer = candidate.user
    report.assignment_distance_km = Decimal(str(round(distance, 2)))
    report.status = 'assigned'
    report.save(update_fields=[
        'assigned_volunteer', 'assignment_distance_km', 'status', 'updated_at'
    ])
    candidate.last_assigned_at = now
    candidate.save(update_fields=['last_assigned_at'])
    return candidate.user


@login_required
@require_POST
def auto_assign_hunger_report(request, report_id):
    if not request.user.is_staff:
        return HttpResponseForbidden('Admin access required.')
    report = get_object_or_404(HungerReport, id=report_id, status='approved')
    volunteer = assign_hunger_report(report)
    if volunteer:
        messages.success(request, f'Report assigned to {volunteer.username}.')
    else:
        messages.warning(request, 'No volunteer with a fresh GPS location is available, or the report has no map coordinates. The report remains approved.')
    return redirect('/admin/core/hungerreport/')


# When an admin changes a report to approved in Django admin, assignment can be triggered manually
# from the admin action added in core/admin.py. This function keeps assignment explicit/auditable.


# STAFF-ONLY ANALYTICS DASHBOARD
@login_required
@user_passes_test(lambda user: user.is_staff)
def analytics_dashboard(request):
    """Show operational statistics calculated from the existing project records."""
    from datetime import date
    from .models import HungerReportSpam

    total_food_posts = FoodPost.objects.count()
    available_food_posts = FoodPost.objects.filter(status='Available').count()
    accepted_food_posts = FoodPost.objects.filter(status='Accepted').count()
    delivered_food_posts = FoodPost.objects.filter(status='Delivered').count()
    delivered_food_ids = Pickup.objects.filter(delivery_status='Delivered').values('request__food_post_id').distinct()
    food_kg_saved = FoodPost.objects.filter(
        pk__in=delivered_food_ids, quantity_value__isnull=False
    ).aggregate(
        total=Sum(Case(
            When(quantity_unit='kg', then=F('quantity_value')),
            When(quantity_unit='g', then=ExpressionWrapper(
                F('quantity_value') * Value(0.001),
                output_field=DecimalField(max_digits=14, decimal_places=5),
            )),
            default=Value(0),
            output_field=DecimalField(max_digits=14, decimal_places=5),
        ))
    )['total'] or 0

    total_requests = Request.objects.count()
    pending_requests = Request.objects.filter(status='Requested').count()
    accepted_requests = Request.objects.filter(status='Accepted').count()
    rejected_requests = Request.objects.filter(status='Rejected').count()

    total_pickups = Pickup.objects.count()
    delivered_pickups = Pickup.objects.filter(delivery_status='Delivered').count()
    pending_pickups = Pickup.objects.filter(delivery_status='Pending').count()

    total_hunger_reports = HungerReport.objects.count()
    delivered_hunger_reports = HungerReport.objects.filter(status='delivered').count()
    flagged_hunger_reports = HungerReport.objects.filter(status='flagged').count()
    pending_hunger_reports = HungerReport.objects.filter(status='pending').count()
    people_reached = HungerReport.objects.filter(status='delivered').aggregate(
        total=Sum('people_count')
    )['total'] or 0

    volunteers = UserProfile.objects.filter(role='volunteer').count()
    donors = UserProfile.objects.filter(role='donor').count()
    available_volunteers = VolunteerAvailability.objects.filter(
        is_available=True, user__userprofile__role='volunteer'
    ).count()
    total_organizations = Organization.objects.count()
    verified_organizations = Organization.objects.filter(status='verified').count()
    spam_flags = HungerReportSpam.objects.count()

    # Build a six-month timeline, including months with zero activity.
    today = timezone.localdate()
    month_starts = []
    year, month = today.year, today.month
    for _ in range(5, -1, -1):
        month_starts.append(date(year, month, 1))
        month -= 1
        if month == 0:
            month, year = 12, year - 1
    month_keys = [d.strftime('%Y-%m') for d in month_starts]
    month_labels = [d.strftime('%b %Y') for d in month_starts]

    hunger_monthly = {
        row['month'].strftime('%Y-%m'): row['total']
        for row in HungerReport.objects.annotate(month=TruncMonth('created_at'))
        .values('month').annotate(total=Count('id')).order_by('month')
        if row['month'] is not None
    }
    delivery_monthly = {
        row['month'].strftime('%Y-%m'): row['total']
        for row in Pickup.objects.filter(delivery_status='Delivered')
        .annotate(month=TruncMonth('pickup_time')).values('month')
        .annotate(total=Count('id')).order_by('month')
        if row['month'] is not None
    }

    context = {
        'total_food_posts': total_food_posts,
        'available_food_posts': available_food_posts,
        'accepted_food_posts': accepted_food_posts,
        'delivered_food_posts': delivered_food_posts,
        'food_kg_saved': food_kg_saved,
        'total_requests': total_requests,
        'pending_requests': pending_requests,
        'accepted_requests': accepted_requests,
        'rejected_requests': rejected_requests,
        'total_pickups': total_pickups,
        'delivered_pickups': delivered_pickups,
        'pending_pickups': pending_pickups,
        'total_hunger_reports': total_hunger_reports,
        'delivered_hunger_reports': delivered_hunger_reports,
        'flagged_hunger_reports': flagged_hunger_reports,
        'pending_hunger_reports': pending_hunger_reports,
        'people_reached': people_reached,
        'volunteers': volunteers,
        'donors': donors,
        'available_volunteers': available_volunteers,
        'total_organizations': total_organizations,
        'verified_organizations': verified_organizations,
        'spam_flags': spam_flags,
        'month_labels': month_labels,
        'hunger_monthly': [hunger_monthly.get(k, 0) for k in month_keys],
        'delivery_monthly': [delivery_monthly.get(k, 0) for k in month_keys],
        'food_status_labels': ['Available', 'Accepted', 'Delivered'],
        'food_status_values': [available_food_posts, accepted_food_posts, delivered_food_posts],
        'hunger_status_labels': ['Pending', 'Delivered', 'Flagged'],
        'hunger_status_values': [pending_hunger_reports, delivered_hunger_reports, flagged_hunger_reports],
    }
    return render(request, 'core/analytics_dashboard.html', context)




def role_based_login(request):
    """Sign users in and route NGO accounts straight to the NGO portal."""
    if request.user.is_authenticated:
        return _redirect_after_login(request.user)

    form = AuthenticationForm(request, data=request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.get_user()
        login(request, user)
        return _redirect_after_login(user)
    return render(request, 'registration/login.html', {'form': form})


def _redirect_after_login(user):
    organization = Organization.objects.filter(user=user).first()
    if organization:
        if organization.status == 'verified':
            return redirect('ngo_dashboard')
        return redirect('ngo_verification_status')
    return redirect('home')


@login_required
def ngo_verification_status(request):
    organization = get_object_or_404(Organization, user=request.user)
    return render(request, 'core/ngo_verification_status.html', {
        'organization': organization,
    })

# NGO MANAGEMENT PORTAL
@login_required
def ngo_dashboard(request):
    organization = get_object_or_404(Organization, user=request.user)
    if organization.status != 'verified':
        return redirect('ngo_verification_status')
    available_foods = FoodPost.objects.filter(
        status='Available', expiry_time__gt=timezone.now()
    ).order_by('expiry_time')
    food_requests = OrganizationFoodRequest.objects.filter(
        organization=organization
    ).select_related('food_post', 'volunteer')
    stats = {
        'total': food_requests.count(),
        'active': food_requests.filter(status__in=['Requested', 'Accepted', 'Assigned', 'Delivered']).count(),
        'received': food_requests.filter(status='Received').count(),
    }
    return render(request, 'core/ngo_dashboard.html', {
        'organization': organization, 'available_foods': available_foods,
        'food_requests': food_requests, 'stats': stats,
    })


@login_required
@require_POST
def ngo_request_food(request, food_id):
    organization = get_object_or_404(Organization, user=request.user, status='verified')
    expire_old_food_posts()
    food = get_object_or_404(FoodPost, id=food_id, status='Available', expiry_time__gt=timezone.now())
    obj, created = OrganizationFoodRequest.objects.get_or_create(
        organization=organization, food_post=food
    )
    if created:
        messages.success(request, f'Request submitted for {food.food_name}. The donor must accept it.')
    else:
        messages.info(request, 'You have already requested this food.')
    return redirect('ngo_dashboard')


@login_required
@require_POST
def manage_ngo_food_request(request, request_id, action):
    food_request = get_object_or_404(
        OrganizationFoodRequest, id=request_id, food_post__donor=request.user
    )
    if food_request.food_post.expiry_time <= timezone.now():
        food_request.food_post.status = 'Expired'
        food_request.food_post.save(update_fields=['status'])
        food_request.status = 'Rejected'
        food_request.save(update_fields=['status'])
        messages.error(request, 'This food has expired; the request cannot be accepted.')
    elif action == 'accept' and food_request.status == 'Requested':
        food_request.status = 'Accepted'
        food_request.save(update_fields=['status'])
        food_request.food_post.status = 'Accepted'
        food_request.food_post.save(update_fields=['status'])
        messages.success(request, 'NGO request accepted. A volunteer can now claim the delivery.')
    elif action == 'reject' and food_request.status == 'Requested':
        food_request.status = 'Rejected'
        food_request.save(update_fields=['status'])
        messages.success(request, 'NGO request rejected.')
    return redirect('manage_ngo_requests')


@login_required
@donor_required
def manage_ngo_requests(request):
    ngo_requests = OrganizationFoodRequest.objects.filter(
        food_post__donor=request.user
    ).select_related('organization', 'food_post', 'volunteer')
    return render(request, 'core/manage_ngo_requests.html', {'ngo_requests': ngo_requests})


@login_required
@volunteer_required
@require_POST
def claim_ngo_delivery(request, request_id):
    food_request = get_object_or_404(OrganizationFoodRequest, id=request_id, status='Accepted', volunteer__isnull=True)
    if food_request.food_post.expiry_time <= timezone.now():
        food_request.status = 'Rejected'
        food_request.save(update_fields=['status'])
        messages.error(request, 'The food has expired; this delivery is no longer available.')
    else:
        food_request.volunteer = request.user
        food_request.status = 'Assigned'
        food_request.save(update_fields=['volunteer', 'status'])
        messages.success(request, 'You are assigned to deliver this food to the organization.')
    return redirect('ngo_volunteer_tasks')


@login_required
@volunteer_required
def ngo_volunteer_tasks(request):
    available = OrganizationFoodRequest.objects.filter(status='Accepted', volunteer__isnull=True).select_related('organization', 'food_post')
    assigned = OrganizationFoodRequest.objects.filter(volunteer=request.user).exclude(status__in=['Received', 'Rejected']).select_related('organization', 'food_post')
    return render(request, 'core/ngo_volunteer_tasks.html', {'available': available, 'assigned': assigned})


@login_required
@volunteer_required
@require_POST
def complete_ngo_delivery(request, request_id):
    food_request = get_object_or_404(OrganizationFoodRequest, id=request_id, volunteer=request.user, status='Assigned')
    if food_request.food_post.expiry_time <= timezone.now():
        messages.error(request, 'The food expiry time has passed. Do not deliver it.')
    else:
        food_request.status = 'Delivered'
        food_request.delivered_at = timezone.now()
        food_request.save(update_fields=['status', 'delivered_at'])
        food_request.food_post.status = 'Delivered'
        food_request.food_post.save(update_fields=['status'])
        messages.success(request, 'Delivery marked as delivered. The NGO can confirm receipt.')
    return redirect('ngo_volunteer_tasks')


@login_required
@require_POST
def confirm_ngo_receipt(request, request_id):
    organization = get_object_or_404(Organization, user=request.user, status='verified')
    food_request = get_object_or_404(OrganizationFoodRequest, id=request_id, organization=organization, status='Delivered')
    food_request.status = 'Received'
    food_request.received_at = timezone.now()
    food_request.save(update_fields=['status', 'received_at'])
    messages.success(request, 'Food receipt confirmed and added to your received-food history.')
    return redirect('ngo_dashboard')
