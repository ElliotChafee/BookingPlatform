from django.db import models
from django.contrib.auth.models import User


class Client(models.Model):
    CATEGORY_CHOICES = [
        ('one', 'One'),
        ('two', 'Two'),
        ('three', 'Three'),
    ]
    TIME_WINDOW_CHOICES = [
        ('9-11', '9 AM - 11 AM'),
        ('11-1', '11 AM - 1 PM'),
        ('1-3', '1 PM - 3 PM'),
        ('3-5', '3 PM - 5 PM'),
    ]

    name = models.CharField(max_length=200)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=20, blank=True, null=True)
    address = models.TextField(default="Unknown Address")  # ✅ Set a default value
    latitude = models.FloatField(blank=True, null=True)
    longitude = models.FloatField(blank=True, null=True)
    profile_picture = models.ImageField(upload_to='client_pics/', blank=True, null=True)
    category = models.CharField(max_length=10, choices=CATEGORY_CHOICES, default='one')
    time_window = models.CharField(max_length=5, choices=TIME_WINDOW_CHOICES, default='9-11')
    instructions = models.TextField(blank=True, null=True)

    def __str__(self):
        return self.name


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
    created_at = models.DateTimeField(auto_now_add=True)  # ✅ Stores post date/time
    author = models.ForeignKey(User, on_delete=models.CASCADE)  # ✅ Links post to an admin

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
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    mileage = models.DecimalField(max_digits=6, decimal_places=1)
    date = models.DateField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} - {self.mileage} miles on {self.date}"
