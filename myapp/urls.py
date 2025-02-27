from django.urls import path
from .views import client_list, client_detail, assign_client, home, add_client, my_clients, weekly_calendar, assign_client_to_day, my_clients_by_day, optimized_route, home, create_post, add_comment, chat_page, delete_client, start_day, edit_client, schedule_day, schedule_client, unassign_client
from django.contrib.auth import views as auth_views


urlpatterns = [
    path('', home, name='home'),
    path('start-day/', start_day, name='start_day'),
    path('clients/<int:client_id>/edit/', edit_client, name='edit_client'),
    path('clients/<int:client_id>/delete/', delete_client, name='delete_client'),
    path('create-post/', create_post, name='create_post'),
    path("chat/", chat_page, name="chat"),
    path('add-comment/<int:post_id>/', add_comment, name='add_comment'),
    path('calendar/', weekly_calendar, name='weekly_calendar'),
    path('optimized-route/', optimized_route, name='optimized_route'),
    path('calendar/assign/<str:day_of_week>/', assign_client_to_day, name='assign_client_to_day'),
    path('calendar/my-clients/<str:day_of_week>/', my_clients_by_day, name='my_clients_by_day'),
    path('home/', home, name='home'),
    path('clients/', client_list, name='client_list'),
    path("schedule/unassign/<int:assignment_id>/", unassign_client, name="unassign_client"),
    path('schedule/<str:day_of_week>/', schedule_day, name='schedule_day'),
    path('schedule/<str:day_of_week>/<str:time_slot>/', schedule_client, name='schedule_client'),
    path('my-clients/', my_clients, name='my_clients'),
    path('clients/<int:client_id>/', client_detail, name='client_detail'),
    path('clients/add/', add_client, name='add_client'),
    path('clients/<int:client_id>/assign/', assign_client, name='assign_client'),  # ✅ Ensure this is present
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
]
