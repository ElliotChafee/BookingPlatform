from django.db import models
from django.contrib.auth.models import User

# -------------------------------
# User Profile Extension
# -------------------------------
class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    is_client = models.BooleanField(default=False)
    is_worker = models.BooleanField(default=False)

    def __str__(self):
        return f"Profile for {self.user.username}"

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

    owner_name = models.CharField(max_length=200, blank=True, null=True)
    dog_name = models.CharField(max_length=200, blank=True, null=True)
    user = models.OneToOneField(User, on_delete=models.SET_NULL, null=True, blank=True)

    name = models.CharField(max_length=200)
    email = models.EmailField(unique=True, blank=True, null=True)
    phone_primary = models.CharField(max_length=20, blank=True, null=True)
    phone_secondary = models.CharField(max_length=20, blank=True, null=True)
    address = models.CharField(max_length=255, default="Unknown Address")
    latitude = models.FloatField(blank=True, null=True)
    longitude = models.FloatField(blank=True, null=True)
    profile_picture = models.ImageField(upload_to='client_pics/', blank=True, null=True)

    category = models.CharField(max_length=10, choices=CATEGORY_CHOICES, default='one')
    time_window = models.CharField(max_length=5, choices=TIME_WINDOW_CHOICES, default='9-11')

    walk_length = models.DurationField(blank=True, null=True)
    code_or_key = models.CharField(max_length=50, blank=True, null=True)
    high_risk = models.BooleanField(default=False)
    instructions = models.TextField(blank=True, null=True)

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
# Weekly Assignment Scheduling
# -------------------------------
class WeeklyAssignment(models.Model):
    DAYS_OF_WEEK = [
        ('monday', 'Monday'),
        ('tuesday', 'Tuesday'),
        ('wednesday', 'Wednesday'),
        ('thursday', 'Thursday'),
        ('friday', 'Friday'),
        ('saturday', 'Saturday'),
        ('sunday', 'Sunday'),
    ]

    TIME_SLOT_CHOICES = [
        ("9-11", "9:00 AM - 11:00 AM"),
        ("11-1", "11:00 AM - 1:00 PM"),
        ("1-3", "1:00 PM - 3:00 PM"),
        ("3-5", "3:00 PM - 5:00 PM"),
    ]

    client = models.ForeignKey(Client, on_delete=models.CASCADE)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    day_of_week = models.CharField(max_length=10, choices=DAYS_OF_WEEK)
    time_slot = models.CharField(max_length=5, choices=TIME_SLOT_CHOICES, default="9-11")
    recurring = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.client.name} → {self.user.username} ({self.day_of_week}, {self.get_time_slot_display()}) {'(Recurring)' if self.recurring else ''}"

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
class SubmittedDogForm(models.Model):
    client = models.ForeignKey(User, on_delete=models.CASCADE)
    uploaded_file = models.FileField(upload_to='submitted_dog_forms/')
    submitted_at = models.DateTimeField(auto_now_add=True)
    reviewed = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.client.username} - Form submitted {self.submitted_at.strftime('%Y-%m-%d')}"

# -------------------------------
# Scheduling different services.
# -------------------------------
class WalkAppointment(models.Model):
    client = models.ForeignKey(Client, on_delete=models.CASCADE)
    dog_name = models.CharField(max_length=100)
    date = models.DateField()
    time_slot = models.CharField(max_length=10, choices=WeeklyAssignment.TIME_SLOT_CHOICES)
    created_at = models.DateTimeField(auto_now_add=True)

    def get_appointment_type(self):
        return "Walk"

class GroomingAppointment(models.Model):
    client = models.ForeignKey(Client, on_delete=models.CASCADE)
    dog_name = models.CharField(max_length=100)
    date = models.DateField()
    time_slot = models.CharField(max_length=10, choices=WeeklyAssignment.TIME_SLOT_CHOICES)
    created_at = models.DateTimeField(auto_now_add=True)

    def get_appointment_type(self):
        return "Grooming"

class BoardingAppointment(models.Model):
    client = models.ForeignKey(Client, on_delete=models.CASCADE)
    dog_name = models.CharField(max_length=100)
    date = models.DateField()
    time_slot = models.CharField(max_length=10, choices=WeeklyAssignment.TIME_SLOT_CHOICES)
    created_at = models.DateTimeField(auto_now_add=True)

    def get_appointment_type(self):
        return "Boarding"

class MiscAppointment(models.Model):
    client = models.ForeignKey(Client, on_delete=models.CASCADE)
    dog_name = models.CharField(max_length=100)
    date = models.DateField()
    time_slot = models.CharField(max_length=10, choices=WeeklyAssignment.TIME_SLOT_CHOICES)
    created_at = models.DateTimeField(auto_now_add=True)

    def get_appointment_type(self):
        return "Misc"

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
        approved = models.BooleanField(null=True, default=None)  # None = pending

        created_at = models.DateTimeField(auto_now_add=True)

        def __str__(self):
            return f"{self.client.dog_name} | {self.service_type.title()} on {self.date} at {self.time_slot}"





class ClientAlert(models.Model):
    message = models.TextField()
    title = models.CharField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.message[:50]




class PendingDog(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('denied', 'Denied'),
    ]

    owner = models.ForeignKey(User, on_delete=models.CASCADE)
    dog_name = models.CharField(max_length=200)
    time_window = models.CharField(max_length=20)
    walk_length = models.DurationField()
    instructions = models.TextField(blank=True, null=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending')

    def __str__(self):
        return f"{self.dog_name} ({self.status})"
