from .models import UserProfile, VolunteerAvailability


def volunteer_gps_context(request):
    """Expose only an opt-in boolean; never expose a volunteer's coordinates in page context."""
    active = False
    if request.user.is_authenticated:
        is_volunteer = UserProfile.objects.filter(user=request.user, role='volunteer').exists()
        if is_volunteer:
            active = VolunteerAvailability.objects.filter(
                user=request.user, is_available=True
            ).exists()
    return {'volunteer_gps_active': active}
