from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('add-food/', views.add_food, name='add_food'),
    path('register/', views.register, name='register'),
    path('report-hunger/', views.report_hunger, name='report_hunger'),
    path('hunger-locations/', views.hunger_locations, name='hunger_locations'),
    path('organizations/register/', views.organization_register, name='organization_register'),
    path('ngo/dashboard/', views.ngo_dashboard, name='ngo_dashboard'),
    path('ngo/verification-status/', views.ngo_verification_status, name='ngo_verification_status'),
    path('ngo/request-food/<int:food_id>/', views.ngo_request_food, name='ngo_request_food'),
    path('ngo/requests/<int:request_id>/<str:action>/', views.manage_ngo_food_request, name='manage_ngo_food_request'),
    path('donor/ngo-requests/', views.manage_ngo_requests, name='manage_ngo_requests'),
    path('volunteer/ngo-tasks/', views.ngo_volunteer_tasks, name='ngo_volunteer_tasks'),
    path('volunteer/ngo-tasks/<int:request_id>/claim/', views.claim_ngo_delivery, name='claim_ngo_delivery'),
    path('volunteer/ngo-tasks/<int:request_id>/delivered/', views.complete_ngo_delivery, name='complete_ngo_delivery'),
    path('ngo/requests/<int:request_id>/confirm-received/', views.confirm_ngo_receipt, name='confirm_ngo_receipt'),
    path('volunteer/availability/', views.volunteer_availability, name='volunteer_availability'),
    path('volunteer/location/update/', views.update_volunteer_location, name='update_volunteer_location'),
    path('pickups/<int:pickup_id>/qr.png', views.pickup_qr, name='pickup_qr'),
    path('pickups/verify/<uuid:token>/', views.verify_pickup_qr, name='verify_pickup_qr'),
    path('pickups/<int:pickup_id>/track/', views.delivery_tracking, name='delivery_tracking'),
    path('pickups/<int:pickup_id>/share-donor-location/', views.share_donor_pickup_location, name='share_donor_pickup_location'),
    path('pickups/<int:pickup_id>/location/', views.update_delivery_location, name='update_delivery_location'),
    path('pickups/<int:pickup_id>/location-data/', views.delivery_location_data, name='delivery_location_data'),
    path('pickups/<int:pickup_id>/destination/', views.set_pickup_destination, name='set_pickup_destination'),
    path('staff/assign-hunger-report/<int:report_id>/', views.auto_assign_hunger_report, name='auto_assign_hunger_report'),
    path('hunger-locations/<int:report_id>/claim/', views.claim_hunger_report, name='claim_hunger_report'),
    path('hunger-locations/<int:report_id>/complete/', views.complete_hunger_report, name='complete_hunger_report'),
    path('hunger-locations/<int:report_id>/verify-onsite/', views.verify_hunger_report_on_site, name='verify_hunger_report_on_site'),
    path('hunger-locations/<int:report_id>/report-spam/', views.flag_hunger_report_spam, name='flag_hunger_report_spam'),

    path('my-requests/', views.my_requests, name='my_requests'),
    path('request-food/<int:food_id>/', views.request_food, name='request_food'),

    path('manage-requests/', views.manage_requests, name='manage_requests'),
    path('accept-request/<int:request_id>/', views.accept_request, name='accept_request'),
    path('reject-request/<int:request_id>/', views.reject_request, name='reject_request'),

    path('my-pickups/', views.my_pickups, name='my_pickups'),
    path(
    'delivered-pickup/<int:pickup_id>/',
    views.delivered_pickup,
    name='delivered_pickup'
),
]