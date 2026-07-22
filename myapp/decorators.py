import logging
from functools import wraps
import requests
from datetime import datetime

from django.contrib.auth.models import User
from django.contrib.auth import login as auth_login
from django.views.decorators.cache import never_cache

from django.shortcuts import redirect
from django.contrib.auth.views import LoginView
from django.urls import reverse

from myapp.models import Client, UserProfile

logger = logging.getLogger(__name__)

# ==========================
# Custom Decorators
# ==========================

def client_approved_required(redirect_to='client:upload-dog-form'):
    """
    Decorator to check if the logged-in user is linked to a Client
    with a valid google_doc_id (approved client).
    If not approved, redirects to the given path.
    """
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            client = Client.objects.filter(users=request.user).first()
            if not client or not client.google_doc_id:
                return redirect(redirect_to)
            return view_func(request, *args, **kwargs)
        return _wrapped_view
    return decorator


def is_admin(user):
    """
    Check if user is authenticated and staff/admin.
    """
    return user.is_authenticated and user.is_staff


def is_client(user):
    """
    Check if user has a userprofile with is_client=True.
    """
    return hasattr(user, 'userprofile') and user.userprofile.is_client


# ==========================
# Utility Functions
# ==========================

def get_lat_lon(address, timeout=3):
    """
    Use OpenStreetMap Nominatim API to get latitude and longitude for an address.
    Returns (lat, lon) tuple or (None, None) on failure.
    """
    try:
        url = "https://nominatim.openstreetmap.org/search"
        params = {
            'q': address,
            'format': 'json',
            'limit': 1
        }
        response = requests.get(url, params=params, timeout=timeout)
        response.raise_for_status()
        data = response.json()
        if data:
            return float(data[0]['lat']), float(data[0]['lon'])
    except (requests.RequestException, ValueError) as e:
        logger.error(f"Failed to get lat/lon for address '{address}': {e}")
        return None, None


def save_client_coordinates(client):
    """
    If client has an address but missing coordinates, fetch and save them.
    """
    if client.address and (client.latitude is None or client.longitude is None):
        lat, lon = get_lat_lon(client.address)
        if lat and lon:
            client.latitude = lat
            client.longitude = lon
            client.save()


# ==========================
# Custom Login View
# ==========================

class CustomLoginView(LoginView):
    """
    Redirect users after login based on their userprofile role.
    Clients go to client dashboard, others go to worker home.
    Creates UserProfile if missing, defaulting to client.
    """

    def get_success_url(self):
        import sys
        print("=== CustomLoginView HIT ===", file=sys.stderr)

        user = self.request.user

        # Ensure UserProfile exists (safe create if needed)
        profile, created = UserProfile.objects.get_or_create(
            user=user,
            defaults={
                'is_client': True,
                'must_change_password': True
            }
        )

        print(f"User: {user.username}, must_change_password: {profile.must_change_password}", file=sys.stderr)

        if profile.must_change_password:
            return reverse('client:force_password_reset')  # or adjust if needed

        if profile.is_client:
            return reverse('client:client_dashboard')

        return reverse('worker:home')



# ==========================
# Demo Login
# ==========================



DEMO_ROLE_CONFIG = {
    'client': {'is_client': True, 'is_worker': False, 'is_staff': False},
    'worker': {'is_client': False, 'is_worker': True, 'is_staff': False},
    'admin':  {'is_client': False, 'is_worker': True, 'is_staff': True},
}

@never_cache
def demo_login(request, role):
    config = DEMO_ROLE_CONFIG.get(role)
    if not config:
        return redirect('login')

    username = f"demo_{role}"
    user, created = User.objects.get_or_create(
        username=username,
        defaults={'is_staff': config['is_staff']}
    )
    if created:
        user.set_unusable_password()
        user.is_staff = config['is_staff']
        user.save()

    UserProfile.objects.update_or_create(
        user=user,
        defaults={
            'is_client': config['is_client'],
            'is_worker': config['is_worker'],
            'must_change_password': False,
        }
    )

    auth_login(request, user, backend='django.contrib.auth.backends.ModelBackend')

    if config['is_client']:
        return redirect('client:client_dashboard')
    return redirect('worker:home')