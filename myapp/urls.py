from django.urls import path
from .views import *
from django.contrib.auth import views as auth_views

urlpatterns = [
    # Authentication
    path('login/', CustomLoginView.as_view(template_name='login.html'), name='login'),
    path('accounts/login/', CustomLoginView.as_view(template_name='login.html')),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),

    # Home & Dashboard
    path('', home, name='home'),
    path('home/', home),
    path('client-dashboard/', client_dashboard, name='client_dashboard'),



    # Admin: Dog Approvals & User Assignments
    path('admin-panel/review-dogs/', review_pending_dogs, name='review-pending-dogs'),
    path('admin-panel/approve-dog/<int:dog_id>/', approve_dog, name='approve-dog'),
    path('admin-panel/appointment/<int:appointment_id>/decline/', decline_appointment, name='decline_appointment'),

    path('admin-panel/appointment/<int:appointment_id>/action/', approve_appointment, name='approve_appointment'),
    path('admin-panel/deny-dog/<int:dog_id>/', deny_dog, name='deny-dog'),
    path('admin-panel/assign-user/', assign_user_to_client, name='assign-user-to-client'),
    path('admin-panel/review-dog-forms/', review_uploaded_dog_forms, name='review-dog-forms'),
    path('admin-panel/add-client/', add_client_user, name='add_client_user'),
    path('schedule/save/', save_schedule, name='save_schedule'),
    path('autosave-schedule/', autosave_schedule, name='autosave_schedule'),
    path('admin-panel/appointment-inbox/', appointment_inbox, name='appointment_inbox'),



    # Admin Panel
    path('admin-panel/', admin_panel, name='admin_panel'),
    path('admin-panel/add-worker/', add_worker, name='add_worker'),
    path('admin-panel/manage-workers/', manage_workers, name='manage_workers'),
    path('admin-panel/delete-worker/<int:user_id>/', delete_worker, name='delete_worker'),
    path('admin-panel/history/', admin_history, name='admin_history'),
    path('manage-workers/', manage_workers, name='manage_workers'),
    path('manage-clients/', manage_clients, name='manage_clients'),
    path('admin-panel/inbox/', review_uploaded_dog_forms, name='review_uploaded_dog_forms'),



    # Client Management
    path('clients/', client_list, name='client_list'),
    path('clients/add/', add_client, name='add_client'),
    path('clients/<int:client_id>/', client_detail, name='client_detail'),
    path('clients/<int:client_id>/edit/', edit_client, name='edit_client'),
    path('clients/<int:client_id>/delete/', delete_client, name='delete_client'),
    path('clients/<int:client_id>/assign/', assign_client, name='assign_client'),
    path('my-clients/', my_clients, name='my_clients'),

    # Scheduling & Assignments
    path('calendar/', weekly_calendar, name='weekly_calendar'),
    path('calendar/assign/<str:day_of_week>/', assign_client_to_day, name='assign_client_to_day'),
    path('calendar/my-clients/<str:day_of_week>/', my_clients_by_day, name='my_clients_by_day'),
    path('calendar/end_day_and_save_met/<str:day_of_week>/', end_day_and_save_met, name='end_day_and_save_met'),

    # Daily Schedule & Routing
    path('schedule/<str:day_of_week>/', schedule_day, name='schedule_day'),
    path('schedule/<str:day_of_week>/<str:time_slot>/', schedule_client, name='schedule_client'),
    path("reassign-dog/", reassign_dog, name="reassign_dog"),

    path('schedule/unassign/<int:assignment_id>/', unassign_client, name='unassign_client'),
    path('optimized-route/', optimized_route, name='optimized_route'),
    path('optimized-route/<str:day_of_week>/', optimized_route_view, name='optimized_route_view'),

    # Mileage Tracking
    path('start-day/', start_day, name='start_day'),
    path('end-day/', end_day, name='end_day'),

    # Blog & Posts
    path('post/<int:post_id>/', post_detail, name='post_detail'),
    path('post/<int:post_id>/edit/', edit_post, name='edit_post'),
    path('post/<int:post_id>/delete/', delete_post, name='delete_post'),
    path('create-post/', create_post, name='create_post'),
    path('add-comment/<int:post_id>/', add_comment, name='add_comment'),
    path("send-alert/", send_alert, name="send_alert"),
    path("send-alert/", send_alert, name="send_alert"),



    # Client: Dog Info & Forms
    path('client/my-dog/', my_dog, name='my-dog'),
    path('client/my-dog/edit/', edit_dog_info, name='edit_dog_info'),
    path('client/upload-dog-form/', upload_dog_form, name='upload-dog-form'),
    path('select-service/', select_service, name='select_service'),
    path("book/overnight/", overnight_booking_view, name="overnight_booking"),
    path('confirm/', confirm_service, name='confirm_service'),
    path('client/schedule/<str:service_type>/', service_calendar, name='service_calendar'),
    path('client/schedule/', client_schedule, name='client_schedule'),
    path('client/schedule-calendar/', client_schedule_calendar, name='client_schedule_calendar'),
    path('client/schedule/<str:service_type>/<str:date>/', schedule_time_slots, name='schedule_time_slots'),
    path('client/choose-other-service/', choose_other_service, name='choose_other_service'),

    # Chat
    path('chat/', chat_page, name='chat'),

    # AJAX / Toggle
    path('update-has-met/', update_has_met, name='update_has_met'),
]