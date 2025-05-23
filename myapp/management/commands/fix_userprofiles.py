from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from myapp.models import UserProfile

class Command(BaseCommand):
    help = "Ensures all users have a UserProfile with is_worker or is_client set."

    def handle(self, *args, **kwargs):
        users = User.objects.all()
        created_count = 0
        updated_count = 0

        for user in users:
            profile, created = UserProfile.objects.get_or_create(user=user)

            if created:
                profile.is_worker = user.is_staff
                profile.is_client = not user.is_staff
                profile.save()
                created_count += 1
            else:
                if not profile.is_worker and not profile.is_client:
                    profile.is_worker = user.is_staff
                    profile.is_client = not user.is_staff
                    profile.save()
                    updated_count += 1

        self.stdout.write(self.style.SUCCESS(
            f"UserProfiles fixed: {created_count} created, {updated_count} updated."
        ))
