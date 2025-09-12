from django.db import models
from django.contrib.auth.models import User
from decimal import Decimal, ROUND_HALF_UP
from datetime import timedelta, time
from django.utils import timezone
from datetime import date
from .pricing import BATH_BLOWDRY_PRICES, HAIRCUT_PRICES, HAIRCUT_DOODLE_PRICES
from myapp.utils.constants import TIME_SLOT_CHOICES




HOLIDAYS_2025 = [
    date(2025, 1, 1),  # New Year's Day
    date(2025, 5, 26),  # Memorial Day
    date(2025, 7, 4),  # Independence Day
    date(2025, 9, 1),  # Labor Day
    date(2025, 11, 27),  # Thanksgiving
    date(2025, 12, 25),  # Christmas Day
]

# -------------------------------
# User Profile Extension
# -------------------------------
class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    is_client = models.BooleanField(default=False)
    is_worker = models.BooleanField(default=False)
    phone_number = models.CharField(max_length=20, blank=True, null=True)
    must_change_password = models.BooleanField(default=False)

    def __str__(self):
        return f"Profile for {self.user.username}"

class Tag(models.Model):
    name = models.CharField(max_length=50, unique=True)

    def __str__(self):
        return self.name
# -------------------------------
# Client Model (Represents Dog + Owner Info)
# -------------------------------
class Client(models.Model):
    CATEGORY_CHOICES = [
        ('one', 'One'),
        ('two', 'Two'),
        ('three', 'Three'),
    ]

    TIME_WINDOW_CHOICES = [
        ('8-10', '8 AM - 10 AM'),
        ('10-12', '10 AM - 12 PM'),
        ('11-1', '11 AM - 1 PM'),
        ('12-2', '12 PM - 2 PM'),
        ('1-3', '1 PM - 3 PM'),
        ('2-4', '2 PM - 4 PM'),
    ]

    def save(self, *args, **kwargs):
        if self.address:
            if not self.latitude or not self.longitude:
                lat, lng = geocode_address(self.address)
                if lat and lng:
                    self.latitude = lat
                    self.longitude = lng
        super().save(*args, **kwargs)

    # models.py — inside Client class
    CATEGORY_CHOICES = [
        ('lagrange', 'Lagrange Pocket'),
        ('chicago', 'Chicago Pocket'),
        ('oak lawn', 'Oak Lawn Pocket'),
    ]

    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, blank=True, null=True)

    dog_name = models.CharField(max_length=200, blank=True, null=True)
    users = models.ManyToManyField(User, blank=True, related_name="dogs")

    name = models.CharField(max_length=200)
    num_dogs = models.PositiveIntegerField(default=1, verbose_name="Number of Dogs")

    code_or_key = models.CharField(max_length=50, blank=True, null=True)
    google_doc_id = models.CharField("Google Doc ID", max_length=255, blank=True, null=True)
    address = models.CharField(max_length=255, blank=True, null=True)
    latitude = models.FloatField(blank=True, null=True)
    longitude = models.FloatField(blank=True, null=True)
    tags = models.ManyToManyField(Tag, blank=True, related_name="clients")

    @property
    def is_approved(self):
        return bool(self.google_doc_id)

    def __str__(self):
        return self.name

# -------------------------------
# Worker-Dog Relationship (Tracks who has met whom)
# -------------------------------
class WorkerDogRelationship(models.Model):
    worker = models.ForeignKey(User, on_delete=models.CASCADE)
    dog = models.ForeignKey(Client, on_delete=models.CASCADE)
    has_met = models.BooleanField(default=False)

    class Meta:
        unique_together = ('worker', 'dog')

    def __str__(self):
        return f"{self.worker.username} - {self.dog.name} - {'Met' if self.has_met else 'Not Met'}"

# -------------------------------
# Blog Post + Comments
# -------------------------------
class Post(models.Model):
    title = models.CharField(max_length=255)
    body = models.TextField()
    image = models.ImageField(upload_to='blog_images/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    author = models.ForeignKey(User, on_delete=models.CASCADE)

    def __str__(self):
        return self.title

class Comment(models.Model):
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="comments")
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Comment by {self.user.username} on {self.post.title}"

# -------------------------------
# Worker Messaging
# -------------------------------
class Message(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    text = models.TextField(blank=True)
    image = models.ImageField(upload_to='chat_images/', blank=True, null=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username}: {self.text[:20]}"

# -------------------------------
# Worker Mileage Tracking
# -------------------------------
class MileageEntry(models.Model):
    ENTRY_TYPE_CHOICES = [
        ('start', 'Start of Day'),
        ('end', 'End of Day'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    mileage = models.DecimalField(max_digits=6, decimal_places=1)
    date = models.DateField(auto_now_add=True)
    entry_type = models.CharField(max_length=5, choices=ENTRY_TYPE_CHOICES, default='start')

    def __str__(self):
        return f"{self.user.username} - {self.mileage} miles on {self.date} ({self.get_entry_type_display()})"

# -------------------------------
# Form Uploads by Clients
# -------------------------------
from myapp.models import Client  # adjust if needed

class SubmittedDogForm(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('denied', 'Denied'),
    ]

    client = models.ForeignKey(Client, on_delete=models.CASCADE)
    uploaded_file = models.FileField(upload_to='submitted_dog_forms/')
    submitted_at = models.DateTimeField(auto_now_add=True)

    # Formerly from PendingDog
    dog_name = models.CharField(max_length=200, blank=True, null=True)
    walk_length = models.DurationField(blank=True, null=True)
    time_window = models.CharField(max_length=20, blank=True, null=True)
    instructions = models.TextField(blank=True, null=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending')

    def __str__(self):
        return f"{self.dog_name or self.client.name} ({self.status})"



# -------------------------------
# Scheduling different services.
# -------------------------------
class WalkAppointment(models.Model):
    client = models.ForeignKey(Client, on_delete=models.CASCADE)
    dog_name = models.CharField(max_length=100)
    date = models.DateField()
    time_slot = models.CharField(max_length=10, choices=TIME_SLOT_CHOICES)
    created_at = models.DateTimeField(auto_now_add=True)
    num_dogs = models.PositiveIntegerField(default=1)
    walk_length = models.DurationField(blank=True, null=True)
    completed = models.BooleanField(default=False)
    billed = models.BooleanField(default=False)
    worker = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)

    walk_durations = {
        timedelta(minutes=15): Decimal('16.00'),
        timedelta(minutes=20): Decimal('18.00'),
        timedelta(minutes=30): Decimal('25.00'),
    }

    def get_appointment_type(self):
        return "Walk"

    @property
    def is_weekend(self):
        return self.date.weekday() >= 5  # 5 = Saturday, 6 = Sunday

    @property
    def is_last_minute(self):
        return self.created_at.date() == self.date

    @property
    def is_holiday(self):
        return self.date in HOLIDAYS_2025

    @property
    def is_night_walk(self):
        return self.time_slot in ['8-10']

    def get_price(self):
        if self.num_dogs == 2:
            base_price = Decimal('30.00')
        elif self.num_dogs == 3:
            base_price = Decimal('50.00')
        else:
            base_duration = self.walk_length
            base_price = self.walk_durations.get(base_duration, Decimal('25.00'))

            if self.is_weekend:
                base_price += Decimal('5.00')

            if self.is_night_walk:
                base_price += Decimal('5.00')

            if self.is_holiday:
                base_price += Decimal('5.00')

            if self.is_last_minute:
                base_price += Decimal('10.00') * self.num_dogs

        return base_price.quantize(Decimal('.01'), rounding=ROUND_HALF_UP)


from django.db import models


class GroomingAppointment(models.Model):
    client = models.ForeignKey(Client, on_delete=models.CASCADE)
    dog_name = models.CharField(max_length=100)
    date = models.DateField()
    time = models.TimeField()
    created_at = models.DateTimeField(auto_now_add=True)
    completed = models.BooleanField(default=False)
    billed = models.BooleanField(default=False)
    worker = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)

    dog_size = models.CharField(max_length=50, blank=True, null=True)
    is_doodle = models.BooleanField(default=False)
    bath_blowdry = models.BooleanField(default=False)
    haircut = models.BooleanField(default=False)

    def get_appointment_type(self):
        return "Grooming"

    def get_price(self):
        size = self.dog_size or "Under 15 lbs"
        total_price = Decimal('0.00')

        if self.bath_blowdry:
            total_price += BATH_BLOWDRY_PRICES.get(size, Decimal('50.00'))

        if self.haircut:
            if self.is_doodle:
                total_price += HAIRCUT_DOODLE_PRICES.get(size, Decimal('100.00'))
            else:
                total_price += HAIRCUT_PRICES.get(size, Decimal('65.00'))

        return total_price.quantize(Decimal('0.01'))



class BoardingAppointment(models.Model):
    client = models.ForeignKey(Client, on_delete=models.CASCADE)
    dog_count = models.PositiveIntegerField(default=1)
    created_at = models.DateTimeField(auto_now_add=True)
    start_date = models.DateField()
    end_date = models.DateField()
    dropoff_window = models.CharField(max_length=30, blank=True, null=True)
    pickup_window = models.CharField(max_length=30, blank=True, null=True)
    completed = models.BooleanField(default=False)
    billed = models.BooleanField(default=False)
    worker = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)

    def get_appointment_type(self):
        return "Boarding"

    @property
    def is_member(self):
        return any(user.userprofile.is_client for user in self.client.users.all())

    def get_pickup_fee(self):
        if not self.pickup_time:
            return Decimal('0.00')

        if self.pickup_time < time(10, 0):
            return Decimal('0.00')
        elif self.pickup_time < time(12, 0):
            return Decimal('25.00')
        elif self.pickup_time < time(15, 0):
            return Decimal('50.00')
        elif self.pickup_time < time(19, 0):
            return Decimal('75.00')
        else:
            return Decimal('100.00')

    def get_price(self):
        base_price = Decimal('100.00') if self.is_member else Decimal('120.00')

        if self.dog_count > 1:
            extra_fee = Decimal('50.00') if self.is_member else Decimal('60.00')
            base_price += extra_fee * (self.dog_count - 1)

        base_price += self.get_pickup_fee()
        return base_price.quantize(Decimal('.01'), rounding=ROUND_HALF_UP)


class MiscAppointment(models.Model):
    MISC_TYPE_CHOICES = [
        ('nail_trim', 'Nail Trim'),
        ('field_trip', 'Field Trip'),
        ('taxi', 'Taxi Service'),
        ('yard_cleanup', 'Yard Cleanup'),
    ]

    client = models.ForeignKey(Client, on_delete=models.CASCADE)
    dog_name = models.CharField(max_length=100)
    date = models.DateField()
    time_slot = models.CharField(max_length=10, choices=TIME_SLOT_CHOICES)
    created_at = models.DateTimeField(auto_now_add=True)
    completed = models.BooleanField(default=False)
    worker = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)

    misc_type = models.CharField(max_length=50, choices=MISC_TYPE_CHOICES, default="nail_trim")
    dog_count = models.PositiveIntegerField(default=1)
    duration_hours = models.PositiveIntegerField(null=True, blank=True)  # Only for field trips

    def get_appointment_type(self):
        return self.get_misc_type_display()

    def get_price(self):
        if self.misc_type == "nail_trim":
            return Decimal('20.00') * self.dog_count

        elif self.misc_type == "field_trip":
            prices = {
                1: Decimal('45.00'),
                2: Decimal('65.00'),
                3: Decimal('85.00'),
                4: Decimal('105.00'),
            }
            return prices.get(self.duration_hours or 1, Decimal('45.00'))

        elif self.misc_type == "taxi":
            return Decimal('20.00') * self.dog_count

        elif self.misc_type == "yard_cleanup":
            return Decimal('20.00') + Decimal('10.00') * (self.dog_count - 1)

        return Decimal('0.00')


class AppointmentRequest(models.Model):
        SERVICE_TYPES = [
            ("walk", "Walk"),
            ("grooming", "Grooming"),
            ("boarding", "Boarding"),
            ("misc", "Misc"),
        ]

        client = models.ForeignKey(Client, on_delete=models.CASCADE)
        service_type = models.CharField(max_length=20, choices=SERVICE_TYPES)
        date = models.DateField()
        time_slot = models.CharField(max_length=10)
        approved = models.BooleanField(null=True, default=None)
        walk_length = models.DurationField(blank=True, null=True)
        start_date = models.DateField(blank=True, null=True)
        end_date = models.DateField(blank=True, null=True)
        drop_off_window = models.CharField(max_length=20, blank=True, null=True)
        pick_up_window = models.CharField(max_length=20, blank=True, null=True)
        dog_size = models.CharField(max_length=50, blank=True, null=True)
        is_doodle = models.BooleanField(default=False)
        bath_blowdry = models.BooleanField(default=False)
        haircut = models.BooleanField(default=False)

        created_at = models.DateTimeField(auto_now_add=True)

        def __str__(self):
            return f"{self.client.dog_name} | {self.service_type.title()} on {self.date} at {self.time_slot}"

class OvernightAppointment(models.Model):
    client = models.ForeignKey(Client, on_delete=models.CASCADE)
    dog_count = models.PositiveIntegerField(default=1)
    date = models.DateField()  # The night of the stay (8pm–8am next day)
    created_at = models.DateTimeField(auto_now_add=True)
    completed = models.BooleanField(default=False)
    worker = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)

    def get_appointment_type(self):
        return "Overnight"

    @property
    def is_weekend(self):
        return self.date.weekday() >= 5  # 5 = Saturday, 6 = Sunday

    @property
    def num_dogs(self):
        return 1

    @property
    def is_member(self):
        return any(user.userprofile.is_client for user in self.client.users.all())

    def get_price(self):
        base_price = Decimal('85.00') if self.is_member else Decimal('90.00')

        # Add weekend surcharge
        if self.is_weekend:
            base_price += Decimal('5.00')

        # Add $10 per additional dog
        if self.dog_count > 1:
            base_price += Decimal('10.00') * (self.dog_count - 1)

        return base_price.quantize(Decimal('.01'), rounding=ROUND_HALF_UP)


# -------------------------------
# Admin Panel
# -------------------------------

class ClientAlert(models.Model):
    message = models.TextField()
    title = models.CharField(max_length=100)
    tags = models.ManyToManyField(Tag, blank=True, related_name="alerts")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.message[:50]


class Invoice(models.Model):
    client = models.ForeignKey(Client, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    total_amount = models.DecimalField(max_digits=8, decimal_places=2, default=0.00)
    is_paid = models.BooleanField(default=False)
    is_sent = models.BooleanField(default=False)
    sent_at = models.DateTimeField(null=True, blank=True)
    late_fee_amount = models.DecimalField(max_digits=6, decimal_places=2, default=Decimal("5.00"))
    late_fee_applied = models.BooleanField(default=False)

    def __str__(self):
        return f"Invoice #{self.id} for {self.client.name}"

        # Helper: grace period in days (change here if policy changes)

    @property
    def late_fee_grace_days(self) -> int:
        # 4 full days after sent_at
        return 4

    # Helper: the date (not datetime) by which payment is due before late fee
    @property
    def late_fee_deadline_date(self):
        # Returns None if not sent yet
        if not self.sent_at:
            return None
        return (self.sent_at + timedelta(days=self.late_fee_grace_days)).date()

    # Helper: whether a late fee should be applied as of "now"
    def needs_late_fee(self, now=None) -> bool:
        # Only unpaid, sent invoices can become late
        if self.is_paid or not self.is_sent or not self.sent_at:
            return False
        if self.late_fee_applied:
            return False
        if now is None:
            now = timezone.now()
        return now >= (self.sent_at + timedelta(days=self.late_fee_grace_days))

    def days_late(self, today: date | None = None) -> int:
        # Returns how many whole days past the grace window we are.
        if not self.is_sent or not self.sent_at or self.is_paid:
            return 0
        if today is None:
            today = timezone.localdate()
        deadline = (self.sent_at + timedelta(days=self.late_fee_grace_days)).date()
        return max(0, (today - deadline).days)

    def current_late_fee_amount(self, today: date | None = None) -> Decimal:
        # Calculates total late fee owed through 'today' at $5/day.
        dlate = self.days_late(today=today)
        if dlate <= 0:
            return Decimal("0.00")
        # Use per-invoice field to allow future customizations
        per_day = self.late_fee_amount if self.late_fee_amount else Decimal("5.00")
        return per_day * dlate

class InvoiceLineItem(models.Model):
    invoice = models.ForeignKey(Invoice, on_delete=models.CASCADE, related_name="line_items")
    description = models.CharField(max_length=255)
    service_date = models.DateField()
    amount = models.DecimalField(max_digits=6, decimal_places=2)
    service_time = models.CharField(max_length=50, blank=True, null=True)

    def __str__(self):
        return f"{self.description} - ${self.amount}"


def geocode_address(address):
    from django.conf import settings
    api_key = settings.GOOGLE_MAPS_API_KEY
    endpoint = "https://maps.googleapis.com/maps/api/geocode/json"
    params = {"address": address, "key": api_key}
    response = requests.get(endpoint, params=params)
    if response.status_code == 200:
        data = response.json()
        if data["status"] == "OK":
            location = data["results"][0]["geometry"]["location"]
            return location["lat"], location["lng"]
    return None, None

import requests

def get_optimized_route(start_latlng, stops):
    from django.conf import settings

    """
    Given a starting point and a list of stop coordinates [(lat, lng), ...],
    return the optimized stop order based on travel time.
    """
    if not stops or len(stops) < 2:
        return list(range(len(stops)))  # No optimization needed

    base_url = "https://maps.googleapis.com/maps/api/directions/json"
    waypoints = "|".join(f"{lat},{lng}" for lat, lng in stops)
    origin = f"{start_latlng[0]},{start_latlng[1]}"
    destination = origin  # round trip

    params = {
        "origin": origin,
        "destination": destination,
        "waypoints": f"optimize:true|{waypoints}",
        "key": settings.GOOGLE_MAPS_API_KEY,
    }

    response = requests.get(base_url, params=params)
    if response.status_code == 200:
        data = response.json()
        if data["status"] == "OK":
            return data["routes"][0]["waypoint_order"]
    return list(range(len(stops)))


