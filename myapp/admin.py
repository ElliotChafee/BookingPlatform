from django.contrib import admin
from .models import Client, WeeklyAssignment

class ClientAdmin(admin.ModelAdmin):
    list_display = ('name', 'category')  # ✅ Removed 'assigned_user'
    list_filter = ('category',)  # ✅ Removed 'assigned_user' filter
    search_fields = ('name', 'email')  # ✅ Allow searching by name or email

admin.site.register(Client, ClientAdmin)

class WeeklyAssignmentAdmin(admin.ModelAdmin):
    list_display = ('client', 'user', 'day_of_week')  # ✅ Shows assignment info
    list_filter = ('day_of_week', 'user')  # ✅ Allow filtering by day & user
    search_fields = ('client__name', 'user__username')  # ✅ Enable search

admin.site.register(WeeklyAssignment, WeeklyAssignmentAdmin)
