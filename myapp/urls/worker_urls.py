from django.urls import path
from django.contrib import admin
from django.views.generic import TemplateView
from ..views.worker_views import (
    home,
    # Admin Dashboard & Management
    admin_panel, admin_history, admin_worker_history,
    manage_workers, add_worker, delete_worker,
    manage_clients,
    assign_user_to_client,
    add_client_user,
    review_uploaded_dog_forms, approve_dog, deny_dog,
    review_uploaded_dog_forms, appointment_inbox, approve_appointment, decline_appointment,

    # Client Management
    client_list, add_client, client_detail, edit_client, delete_client, assign_client, my_clients,

    # Calendar / Scheduling
    weekly_calendar, my_clients_by_day, end_day_and_save_met,
    schedule_day, reassign_dog,
    admin_appointment_calendar, appointments_by_day,


    # Invoices
    client_invoice_detail, send_all_invoices, send_single_invoice, invoice_summary,delete_invoice_line_item, mark_invoice_paid,

    # Mileage
    start_day, end_day,

    # Blog / Posts
    post_detail, edit_post, delete_post, create_post, add_comment, send_alert,

    # Schedule autosave
    autosave_schedule


)

app_name = "worker"

urlpatterns = [

    path('admin/', admin.site.urls),

    # Home & Dashboard

    path('home/', home, name='home'),

    # Admin Panel
    path('admin-panel/', admin_panel, name='admin_panel'),
    path('admin-panel/history/', admin_history, name='admin_history'),
    path('admin-history/worker/<int:worker_id>/', admin_worker_history, name='admin_worker_history'),

    path('admin-panel/manage-workers/', manage_workers, name='manage_workers'),
    path('admin-panel/add-worker/', add_worker, name='add_worker'),
    path('admin-panel/delete-worker/<int:user_id>/', delete_worker, name='delete_worker'),
    path('admin-panel/manage-clients/', manage_clients, name='manage_clients'),
    path('admin-panel/add-client/', add_client_user, name='add_client_user'),

    # Dog Approvals & Assignments
    path('admin-panel/review-dogs/', review_uploaded_dog_forms, name='review_uploaded_dog_forms'),
    path('admin-panel/approve-dog/<int:form_id>/', approve_dog, name='approve_dog'),
    path('admin-panel/deny-dog/<int:form_id>/', deny_dog, name='deny_dog'),

    path('admin-panel/assign-user/', assign_user_to_client, name='assign-user-to-client'),
    path('admin-panel/review-dog-forms/', review_uploaded_dog_forms, name='review-dog-forms'),
    path('admin-panel/appointment-inbox/', appointment_inbox, name='appointment_inbox'),
    path('admin-panel/appointment/<int:appointment_id>/action/', approve_appointment, name='approve_appointment'),
    path('admin-panel/appointment/<int:appointment_id>/decline/', decline_appointment, name='decline_appointment'),

    # Invoicing
    path('admin-panel/invoices/<int:client_id>/', client_invoice_detail, name='client_invoice_detail'),
    path('admin-panel/invoices/', invoice_summary, name='invoice_summary'),
    path('admin-panel/invoice-line-item/delete/<int:line_item_id>/', delete_invoice_line_item, name='delete_invoice_line_item'),


    path("admin-panel/send-invoices/", send_all_invoices, name="send_all_invoices"),
    path("admin-panel/invoice/<int:invoice_id>/send/", send_single_invoice, name="send_single_invoice"),
    path('admin-panel/invoice/<int:invoice_id>/mark-paid/', mark_invoice_paid, name='mark_invoice_paid'),


    # Client Management
    path('clients/', client_list, name='client_list'),
    path('clients/add/', add_client, name='add_client'),
    path('clients/<int:client_id>/', client_detail, name='client_detail'),
    path('clients/<int:client_id>/edit/', edit_client, name='edit_client'),
    path('clients/<int:client_id>/delete/', delete_client, name='delete_client'),
    path('clients/<int:client_id>/assign/', assign_client, name='assign_client'),
    path('my-clients/', my_clients, name='my_clients'),

    # Calendar & Scheduling
    path('calendar/', weekly_calendar, name='weekly_calendar'),
    path('calendar/my-clients/<str:day_of_week>/', my_clients_by_day, name='my_clients_by_day'),
    path('calendar/end_day_and_save_met/<str:day_of_week>/', end_day_and_save_met, name='end_day_and_save_met'),
    path("schedule/", schedule_day, name="schedule_day"),
    path("reassign-dog/", reassign_dog, name="reassign_dog"),
    path('autosave-schedule/', autosave_schedule, name='autosave_schedule'),
    path("appointment-calendar/", admin_appointment_calendar, name="admin_appointment_calendar"),
    path("appointments/<str:selected_date>/", appointments_by_day, name="appointments_by_day"),


    # Mileage Tracking
    path('start-day/', start_day, name='start_day'),
    path('end-day/', end_day, name='end_day'),

    # Posts & Alerts
    path('post/<int:post_id>/', post_detail, name='post_detail'),
    path('post/<int:post_id>/edit/', edit_post, name='edit_post'),
    path('post/<int:post_id>/delete/', delete_post, name='delete_post'),
    path('create-post/', create_post, name='create_post'),
    path('add-comment/<int:post_id>/', add_comment, name='add_comment'),
    path("send-alert/", send_alert, name="send_alert"),

    path(
        "privacy/",
        TemplateView.as_view(template_name="legal/privacy_policy.html"),
        name="privacy",
    ),
]
