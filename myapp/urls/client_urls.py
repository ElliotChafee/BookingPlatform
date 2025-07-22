from django.urls import path
from ..views.client_views import (
    client_dashboard,

    # Dog Info & Forms
    my_dog,
    upload_dog_form,

    # Service Booking
    select_service,
    overnight_booking_view,
    confirm_service,
    choose_other_service,
    schedule_grooming,
    schedule_grooming_time,
    select_boarding_dates,
    boarding_time_selection,

    # Scheduling
    client_schedule,
    service_calendar,
    schedule_time_slots,

    # Invoices
     client_invoice_detail,

    # Passwords
     force_password_reset

)

app_name = "client"

urlpatterns = [
    # Dashboard
    path('dashboard/', client_dashboard, name='client_dashboard'),

    # Dog Info & Forms
    path('my-dog/', my_dog, name='my-dog'),
    path('upload-dog-form/', upload_dog_form, name='upload-dog-form'),

    # Service Selection & Confirmation
    path('select-service/', select_service, name='select_service'),
    path('overnight/', overnight_booking_view, name='overnight_booking'),
    path('confirm/', confirm_service, name='confirm_service'),
    path('choose-other-service/', choose_other_service, name='choose_other_service'),
    path("schedule/grooming/", schedule_grooming, name="schedule_grooming"),
    path("boarding/calendar/", select_boarding_dates, name="boarding_calendar"),
    path("boarding/times/", boarding_time_selection, name="boarding_time_selection"),


    path('schedule_grooming_time/<slug:date>/', schedule_grooming_time, name='schedule_grooming_time'),


    # Scheduling
    path('schedule/', client_schedule, name='client_schedule'),
    path('schedule/<str:service_type>/', service_calendar, name='service_calendar'),
    path('schedule/<str:service_type>/<str:date>/', schedule_time_slots, name='schedule_time_slots'),

    # Invoices
    path("invoice/detail/", client_invoice_detail, name="client_view_detailed_invoice"),

    # Passwords
    path("set-password/", force_password_reset, name="force_password_reset"),

]
