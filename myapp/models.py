from django.db import models
from django.contrib.auth.models import User


from django.db import models
from django.contrib.auth.models import User

from django.db import models
from django.contrib.auth.models import User

class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    is_client = models.BooleanField(default=False)

    def __str__(self):
        return f"Profile for {self.user.username}"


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

    owner_name = models.CharField(max_length=200, blank=True, null=True)  # 🐾 New
    dog_name = models.CharField(max_length=200, blank=True, null=True)    # 🐶 New

    name = models.CharField(max_length=200)  # (Keep for full display name if you want)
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

from django.db import models
from django.contrib.auth.models import User

class WorkerDogRelationship(models.Model):
    worker = models.ForeignKey(User, on_delete=models.CASCADE)
    dog = models.ForeignKey('Client', on_delete=models.CASCADE)
    has_met = models.BooleanField(default=False)

    class Meta:
        unique_together = ('worker', 'dog')  # prevents duplicate records

    def __str__(self):
        return f"{self.worker.username} - {self.dog.name} - {'Met' if self.has_met else 'Not Met'}"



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
    created_at = models.DateTimeField(auto_now_add=True)  # ✅ Stores comment date/time

    def __str__(self):
        return f"Comment by {self.user.username} on {self.post.title}"


class Message(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    text = models.TextField(blank=True)  # ✅ Messages can be text or images
    image = models.ImageField(upload_to='chat_images/', blank=True, null=True)  # ✅ Image upload support
    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username}: {self.text[:20]}"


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
