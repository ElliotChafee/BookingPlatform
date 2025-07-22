from django.contrib import admin
from .models import Client
from .models import ClientAlert


from django.contrib import admin
from .models import MileageEntry

from django.contrib import admin
from .models import (
    WalkAppointment,
    GroomingAppointment,
    BoardingAppointment,
    MiscAppointment,
    OvernightAppointment,
    MileageEntry,
    WorkerDogRelationship,
)

from .models import UserProfile

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'is_client', 'is_worker', 'must_change_password')
    list_filter = ('is_client', 'is_worker', 'must_change_password')
    search_fields = ('user__username', 'user__email')


@admin.register(WalkAppointment)
class WalkAppointmentAdmin(admin.ModelAdmin):
    list_display = ('client', 'dog_name', 'date', 'time_slot', 'completed')
    list_filter = ('completed', 'date')
    search_fields = ('client__name', 'dog_name')

@admin.register(GroomingAppointment)
class GroomingAppointmentAdmin(admin.ModelAdmin):
    list_display = ('client', 'dog_name', 'date', 'time', 'completed')
    list_filter = ('completed', 'date')
    search_fields = ('client__name', 'dog_name')

@admin.register(BoardingAppointment)
class BoardingAppointmentAdmin(admin.ModelAdmin):
    list_display = ('client', 'start_date', 'end_date', 'completed')
    list_filter = ('completed', 'start_date')
    search_fields = ('client__name',)

@admin.register(MiscAppointment)
class MiscAppointmentAdmin(admin.ModelAdmin):
    list_display = ('client', 'dog_name', 'date', 'misc_type', 'completed')
    list_filter = ('completed', 'misc_type', 'date')
    search_fields = ('client__name', 'dog_name')

@admin.register(OvernightAppointment)
class OvernightAppointmentAdmin(admin.ModelAdmin):
    list_display = ('client', 'date', 'dog_count', 'completed')
    list_filter = ('completed', 'date')
    search_fields = ('client__name',)

from django.contrib import admin
from .models import Invoice, InvoiceLineItem

class InvoiceLineItemInline(admin.TabularInline):
    model = InvoiceLineItem
    extra = 0

@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = ('id', 'client', 'created_at', 'total_amount', 'is_paid', 'is_sent')
    inlines = [InvoiceLineItemInline]

@admin.register(InvoiceLineItem)
class InvoiceLineItemAdmin(admin.ModelAdmin):
    list_display = ('invoice', 'description', 'service_date', 'amount')


@admin.register(WorkerDogRelationship)
class WorkerDogRelationshipAdmin(admin.ModelAdmin):
    list_display = ('worker', 'dog', 'has_met')
    list_filter = ('has_met',)
    search_fields = ('worker__username', 'dog__name')


@admin.register(MileageEntry)
class MileageEntryAdmin(admin.ModelAdmin):
    list_display = ('user', 'date', 'entry_type', 'mileage')
    list_filter = ('entry_type', 'user', 'date')

@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):
    list_display = ('name', 'category')
    list_filter = ('category',)
    search_fields = ('name', 'email')



    from .models import AppointmentRequest

    @admin.register(AppointmentRequest)
    class AppointmentRequestAdmin(admin.ModelAdmin):
        list_display = ('client', 'service_type', 'date', 'start_date', 'end_date', 'approved')
        list_filter = ('service_type', 'approved')
        search_fields = ('client__dog_name', 'client__owner_name', 'service_type')