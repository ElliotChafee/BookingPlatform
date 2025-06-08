from django.contrib import admin
from .models import Client, WeeklyAssignment
from .models import ClientAlert



@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):
    list_display = ('name', 'category')
    list_filter = ('category',)
    search_fields = ('name', 'email')

@admin.register(WeeklyAssignment)
class WeeklyAssignmentAdmin(admin.ModelAdmin):
    list_display = ('client', 'user', 'day_of_week')
    list_filter = ('day_of_week', 'user')
    search_fields = ('client__name', 'user__username')