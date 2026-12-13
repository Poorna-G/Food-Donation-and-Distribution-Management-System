from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from .models import HungerReport, UserProfile


class PublicHungerReportingTests(TestCase):
    def test_anonymous_user_can_submit_report_and_it_waits_for_review(self):
        response = self.client.post(reverse('report_hunger'), {
            'reporter_name': 'Community member',
            'reporter_phone': '9000000000',
            'location': 'Near public bus stand',
            'people_count': 12,
            'food_needed': 'Dinner packets needed this evening',
            'urgency': 'urgent',
        })
        self.assertEqual(response.status_code, 200)
        report = HungerReport.objects.get()
        self.assertEqual(report.status, 'pending')
        self.assertEqual(report.people_count, 12)

    def test_volunteer_sees_approved_reports_but_not_pending_reports(self):
        volunteer = User.objects.create_user(username='volunteer', password='test-pass-123')
        UserProfile.objects.create(user=volunteer, role='volunteer')
        HungerReport.objects.create(location='Pending area', people_count=2, food_needed='Meals')
        approved = HungerReport.objects.create(
            location='Approved area', people_count=5, food_needed='Lunch', status='approved'
        )
        self.client.login(username='volunteer', password='test-pass-123')
        response = self.client.get(reverse('hunger_locations'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, approved.location)
        self.assertNotContains(response, 'Pending area')

    def test_volunteer_can_claim_and_complete_approved_report(self):
        volunteer = User.objects.create_user(username='helper', password='test-pass-123')
        UserProfile.objects.create(user=volunteer, role='volunteer')
        report = HungerReport.objects.create(
            location='Community centre', people_count=8, food_needed='Dinner', status='approved'
        )
        self.client.login(username='helper', password='test-pass-123')
        claim = self.client.post(reverse('claim_hunger_report', args=[report.id]))
        self.assertEqual(claim.status_code, 302)
        report.refresh_from_db()
        self.assertEqual(report.status, 'assigned')
        self.assertEqual(report.assigned_volunteer, volunteer)
        complete = self.client.post(reverse('complete_hunger_report', args=[report.id]))
        self.assertEqual(complete.status_code, 302)
        report.refresh_from_db()
        self.assertEqual(report.status, 'delivered')
        self.assertIsNotNone(report.delivered_at)


class FoodPostQuantityFormTests(TestCase):
    def test_quantity_must_be_positive(self):
        from .forms import FoodPostForm
        from datetime import timedelta
        from django.utils import timezone
        data = {
            'food_name': 'Rice', 'quantity_value': '0', 'quantity_unit': 'kg',
            'location': 'Hassan', 'expiry_time': (timezone.now() + timedelta(hours=2)).strftime('%Y-%m-%d %H:%M:%S'),
            'description': '',
        }
        form = FoodPostForm(data=data)
        self.assertFalse(form.is_valid())
        self.assertIn('quantity_value', form.errors)

    def test_grams_and_kilograms_are_supported(self):
        from .models import FoodPost
        self.assertEqual(dict(FoodPost.QUANTITY_UNIT_CHOICES), {'kg': 'Kilograms (kg)', 'g': 'Grams (g)'})


class LiveGpsVolunteerAssignmentTests(TestCase):
    def setUp(self):
        from .models import VolunteerAvailability
        self.VolunteerAvailability = VolunteerAvailability

    def _make_volunteer(self, username, latitude, longitude, updated_at=None, available=True):
        from django.utils import timezone
        from .models import VolunteerAvailability
        user = User.objects.create_user(username=username, password='test-pass-123')
        UserProfile.objects.create(user=user, role='volunteer')
        availability = VolunteerAvailability.objects.create(
            user=user,
            is_available=available,
            latitude=latitude,
            longitude=longitude,
            location_updated_at=updated_at or timezone.now(),
        )
        return user, availability

    def test_nearest_volunteer_with_fresh_gps_is_assigned(self):
        from django.utils import timezone
        from .views import assign_hunger_report
        from .models import HungerReport
        now = timezone.now()
        near_user, _ = self._make_volunteer('near', '12.972000', '77.595000', now)
        self._make_volunteer('far', '13.100000', '77.700000', now)
        report = HungerReport.objects.create(
            location='Test hunger location', latitude='12.971600', longitude='77.594600',
            people_count=5, food_needed='Meals', status='approved'
        )

        assigned = assign_hunger_report(report)
        report.refresh_from_db()
        self.assertEqual(assigned, near_user)
        self.assertEqual(report.assigned_volunteer, near_user)
        self.assertIsNotNone(report.assignment_distance_km)
        self.assertEqual(report.status, 'assigned')

    def test_stale_or_unavailable_gps_volunteers_are_not_assigned(self):
        from datetime import timedelta
        from django.utils import timezone
        from .views import assign_hunger_report
        from .models import HungerReport
        stale_user, _ = self._make_volunteer(
            'stale', '12.971600', '77.594600', timezone.now() - timedelta(minutes=30)
        )
        self._make_volunteer('off-duty', '12.971600', '77.594600', available=False)
        report = HungerReport.objects.create(
            location='Test hunger location', latitude='12.971600', longitude='77.594600',
            people_count=5, food_needed='Meals', status='approved'
        )

        self.assertIsNone(assign_hunger_report(report))
        report.refresh_from_db()
        self.assertIsNone(report.assigned_volunteer)
        self.assertEqual(report.status, 'approved')

    def test_volunteer_can_update_gps_only_when_available(self):
        from django.urls import reverse
        from .models import VolunteerAvailability
        user = User.objects.create_user(username='gps-volunteer', password='test-pass-123')
        UserProfile.objects.create(user=user, role='volunteer')
        VolunteerAvailability.objects.create(user=user, is_available=True)
        self.client.login(username='gps-volunteer', password='test-pass-123')

        response = self.client.post(
            reverse('update_volunteer_location'),
            data='{"latitude":12.9716,"longitude":77.5946}',
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 200)
        availability = VolunteerAvailability.objects.get(user=user)
        self.assertIsNotNone(availability.location_updated_at)
        self.assertEqual(float(availability.latitude), 12.9716)

    def test_turning_availability_off_clears_gps_location(self):
        from django.urls import reverse
        from .models import VolunteerAvailability
        user = User.objects.create_user(username='off-volunteer', password='test-pass-123')
        UserProfile.objects.create(user=user, role='volunteer')
        availability = VolunteerAvailability.objects.create(
            user=user, is_available=True, latitude='12.971600', longitude='77.594600'
        )
        self.client.login(username='off-volunteer', password='test-pass-123')
        response = self.client.post(reverse('volunteer_availability'), data={})
        self.assertEqual(response.status_code, 200)
        availability.refresh_from_db()
        self.assertFalse(availability.is_available)
        self.assertIsNone(availability.latitude)
        self.assertIsNone(availability.longitude)
