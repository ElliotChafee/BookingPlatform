from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from .models import Client, WeeklyAssignment, Post, Comment, Message
from .forms import ClientForm, AssignClientForm, PostForm, CommentForm
from geopy.geocoders import Nominatim
from geopy.distance import geodesic
from geopy.exc import GeocoderTimedOut
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.utils.timezone import now
from .models import MileageEntry
from datetime import datetime, timedelta




def is_admin(user):  # Checks if the user is an admin
    return user.is_staff

def home(request):  # Homepage
    return render(request, 'home.html')


@login_required
def client_list(request):  # List of all clients, grouped by category
    clients = Client.objects.all().order_by('category')
    grouped_clients = {}
    for client in clients:
        category_display = client.get_category_display()
        if category_display not in grouped_clients:
            grouped_clients[category_display] = []
        grouped_clients[category_display].append(client)
    return render(request, 'client_list.html', {'grouped_clients': grouped_clients})


@login_required
def my_clients(request):  # Displays clients assigned to the logged-in user
    clients = Client.objects.filter(assigned_user=request.user).order_by('category')
    grouped_clients = {}
    for client in clients:
        category_display = client.get_category_display()
        if category_display not in grouped_clients:
            grouped_clients[category_display] = []
        grouped_clients[category_display].append(client)
    return render(request, 'my_clients.html', {'grouped_clients': grouped_clients})


def client_detail(request, client_id):  # Displays details of a specific client
    client = get_object_or_404(Client, id=client_id)
    return render(request, 'client_detail.html', {'client': client})


@login_required
@user_passes_test(is_admin)  # ✅ Only admins can access this page
def add_client(request):
    """ Allows admins to add new clients with address validation and optional image upload. """
    if request.method == 'POST':
        form = ClientForm(request.POST, request.FILES)
        if form.is_valid():
            client = form.save(commit=False)  # Save client but don't commit to DB yet
            lat, lon = get_lat_lon(client.address)  # Validate address

            if lat and lon:
                client.latitude = lat
                client.longitude = lon
                client.save()  # ✅ Now save with valid address
                return redirect('client_list')
            else:
                form.add_error('address', "Invalid address. Please enter a valid location.")
    else:
        form = ClientForm()

    return render(request, 'add_client.html', {'form': form})


@login_required
@user_passes_test(lambda u: u.is_staff)  # Allows admins to edit existing clients
def edit_client(request, client_id):
    client = get_object_or_404(Client, id=client_id)
    if request.method == 'POST':
        form = ClientForm(request.POST, instance=client)
        if form.is_valid():
            form.save()
            return redirect('client_list')
    else:
        form = ClientForm(instance=client)
    return render(request, 'edit_client.html', {'form': form, 'client': client})



@login_required
@user_passes_test(lambda u: u.is_staff)  # Allows admins to assign clients to users
def assign_client(request, client_id):
    client = get_object_or_404(Client, id=client_id)
    if request.method == 'POST':
        form = AssignClientForm(request.POST, instance=client)
        if form.is_valid():
            form.save()
            return redirect('client_list')
    else:
        form = AssignClientForm(instance=client)
    return render(request, 'assign_client.html', {'form': form, 'client': client})


@login_required
def weekly_calendar(request):  # Displays only the logged-in user's assigned clients
    assignments = WeeklyAssignment.objects.filter(user=request.user)  # Fetch only logged-in user's assignments
    week_data = {day: [] for day, _ in WeeklyAssignment.DAYS_OF_WEEK}

    for assignment in assignments:
        week_data[assignment.day_of_week].append(assignment)

    return render(request, 'weekly_calendar.html', {'week_data': week_data})


@login_required
@user_passes_test(lambda u: u.is_staff)
def assign_client_to_day(request, day_of_week):  # Allows admins to assign clients to a specific day
    query = request.GET.get('q', '')  # Get search query from URL
    clients = Client.objects.filter(name__icontains=query) if query else Client.objects.all()
    users = User.objects.all()

    if request.method == 'POST':
        client_id = request.POST.get('client')
        user_id = request.POST.get('user')

        client = get_object_or_404(Client, id=client_id)
        user = get_object_or_404(User, id=user_id)

        WeeklyAssignment.objects.create(client=client, user=user, day_of_week=day_of_week)

        return redirect('my_clients_by_day', day_of_week=day_of_week)  # Redirect back to My Clients for that day

    return render(request, 'assign_client_day.html', {
        'clients': clients,
        'users': users,
        'day_of_week': day_of_week,
        'query': query
    })




@login_required
def my_clients_by_day(request, day_of_week):
    """ Displays assigned clients for the selected day, sorted by optimal route order. """

    # Fetch clients assigned to the user for the selected day
    assignments = WeeklyAssignment.objects.filter(user=request.user, day_of_week=day_of_week)

    # Extract client locations
    clients = [assignment.client for assignment in assignments if assignment.client.latitude and assignment.client.longitude]

    if not clients:
        return render(request, 'my_clients_by_day.html', {'assignments': [], 'day_of_week': day_of_week, 'error': 'No clients with valid locations found.'})

    # Define the start location (could be company HQ or user's address)
    start_location = (41.8781, -87.6298)  # Example: Chicago HQ

    # Sort clients based on proximity to the start location
    clients = sorted(clients, key=lambda c: geodesic(start_location, (c.latitude, c.longitude)).miles)

    # Recreate assignments list in sorted order
    sorted_assignments = sorted(assignments, key=lambda a: geodesic(start_location, (a.client.latitude, a.client.longitude)).miles)

    return render(request, 'my_clients_by_day.html', {
        'assignments': sorted_assignments,
        'day_of_week': day_of_week
    })



class Command(BaseCommand):  # Resets weekly client assignments every Monday
    help = "Reset weekly client assignments"

    def handle(self, *args, **kwargs):
        today = datetime.date.today()
        if today.weekday() == 0:  # Monday
            WeeklyAssignment.objects.all().delete()
            self.stdout.write(self.style.SUCCESS('Weekly assignments have been reset.'))


def get_lat_lon(address):
    """ Converts an address into latitude and longitude using geopy. """
    geolocator = Nominatim(user_agent="myapp")
    try:
        location = geolocator.geocode(address)
        if location:
            return location.latitude, location.longitude
    except GeocoderTimedOut:
        return None, None
    return None, None

def save_client_coordinates(client):
    if client.address and not client.latitude:
        lat, lon = get_lat_lon(client.address)
        if lat and lon:
            client.latitude = lat
            client.longitude = lon
            client.save()


@login_required
def optimized_route(request):
    """ Sorts clients from closest to farthest based on a starting location """

    clients = Client.objects.exclude(latitude__isnull=True).exclude(
        longitude__isnull=True)  # Only clients with coordinates

    if not clients:
        return render(request, 'route_map.html', {'error': 'No clients with valid addresses found.'})

    # Define the start location (e.g., company headquarters)
    start_location = (41.8781, -87.6298)  # Chicago HQ example

    # Sort clients by distance from the starting location
    clients = sorted(clients, key=lambda c: geodesic(start_location, (c.latitude, c.longitude)).miles)

    return render(request, 'route_map.html', {'clients': clients})


def home(request):  # ✅ Show all posts on the homepage
    posts = Post.objects.all().order_by('-created_at')
    return render(request, 'home.html', {'posts': posts})


@login_required
@user_passes_test(lambda u: u.is_staff)  # ✅ Only admins can create posts
def create_post(request):
    if request.method == 'POST':
        form = PostForm(request.POST, request.FILES)
        if form.is_valid():
            post = form.save(commit=False)
            post.author = request.user
            post.save()
            return redirect('home')
    else:
        form = PostForm()

    return render(request, 'create_post.html', {'form': form})


@login_required
def add_comment(request, post_id):
    post = get_object_or_404(Post, id=post_id)
    if request.method == 'POST':
        form = CommentForm(request.POST)
        if form.is_valid():
            comment = form.save(commit=False)
            comment.user = request.user
            comment.post = post
            comment.save()
            return redirect('home')
    else:
        form = CommentForm()

    return render(request, 'add_comment.html', {'form': form, 'post': post})

def chat_page(request):
    messages = Message.objects.order_by("-timestamp")[:50]  # Show last 50 messages
    return render(request, "chat.html", {"messages": messages})


@login_required
@user_passes_test(lambda u: u.is_staff)  # ✅ Only staff can delete clients
def delete_client(request, client_id):
    client = get_object_or_404(Client, id=client_id)

    if request.method == 'POST':
        client.delete()
        messages.success(request, f"Client '{client.name}' has been deleted.")
        return redirect('client_list')  # ✅ Redirect to client list after deletion

    return render(request, 'delete_client.html', {'client': client})


@login_required
def start_day(request):
    """ Prompt user to enter current mileage and redirect to today's client list """

    if request.method == 'POST':
        mileage = request.POST.get('mileage')

        if mileage:
            MileageEntry.objects.create(user=request.user, mileage=mileage, date=now().date())
            today = datetime.today().strftime('%A').lower()  # Get today's day name in lowercase
            return redirect('my_clients_by_day', day_of_week=today)  # ✅ Redirect to today's clients

    return render(request, 'start_day.html')


@login_required
@user_passes_test(lambda u: u.is_staff)  # ✅ Only admins can edit clients
def edit_client(request, client_id):
    client = get_object_or_404(Client, id=client_id)

    if request.method == 'POST':
        form = ClientForm(request.POST, instance=client)
        if form.is_valid():
            form.save()
            return redirect('client_detail', client_id=client.id)  # ✅ Redirect back to client details page
    else:
        form = ClientForm(instance=client)

    return render(request, 'edit_client.html', {'form': form, 'client': client})

@login_required
@user_passes_test(lambda u: u.is_staff)  # ✅ Admins only
def schedule_day(request, day_of_week):
    """ View to display time slots and assigned clients for a given day. """
    time_slots = ["9-11", "11-1", "1-3", "3-5"]
    schedule = {slot: WeeklyAssignment.objects.filter(day_of_week=day_of_week, time_slot=slot) for slot in time_slots}

    # ✅ Calculate the date for the selected day
    today = datetime.today()
    days_mapping = {
        "monday": 0, "tuesday": 1, "wednesday": 2, "thursday": 3,
        "friday": 4, "saturday": 5, "sunday": 6
    }
    today_weekday = today.weekday()
    selected_date = today + timedelta(days=(days_mapping[day_of_week] - today_weekday) % 7)

    return render(request, 'schedule_day.html', {
        'day_of_week': day_of_week,
        'selected_date': selected_date.strftime("%B %d, %Y"),  # ✅ Format: "March 10, 2025"
        'schedule': schedule,
    })

@login_required
@user_passes_test(lambda u: u.is_staff)  # ✅ Admin-only access
def schedule_client(request, day_of_week, time_slot):
    """ Schedules a client for a specific day and time slot. """

    clients = Client.objects.all()
    workers = User.objects.all()

    if request.method == "POST":
        client_name = request.POST.get("client_name", "").strip()
        worker_id = request.POST.get("worker")
        recurring = "recurring" in request.POST

        # ✅ Try to find the client (case-insensitive)
        client = Client.objects.filter(name__iexact=client_name).first()

        if not client:
            messages.error(request, "No client matches the given name. Please try again.")
            return redirect("schedule_client", day_of_week=day_of_week, time_slot=time_slot)

        # ✅ Get worker from dropdown
        worker = get_object_or_404(User, id=worker_id)

        # ✅ Ensure time_slot is correctly passed and saved
        WeeklyAssignment.objects.create(
            client=client, user=worker, day_of_week=day_of_week,
            time_slot=time_slot, recurring=recurring
        )

        messages.success(request, f"{client.name} has been assigned to {worker.username} on {day_of_week} at {time_slot}.")
        return redirect("schedule_day", day_of_week=day_of_week)

    return render(request, "schedule_client.html", {
        "day_of_week": day_of_week,
        "time_slot": time_slot,
        "clients": clients,
        "workers": workers
    })

@login_required
@user_passes_test(lambda u: u.is_staff)  # Only admins can unassign
def unassign_client(request, assignment_id):
    assignment = get_object_or_404(WeeklyAssignment, id=assignment_id)
    day_of_week = assignment.day_of_week  # Store the day before deleting

    assignment.delete()  # Remove assignment from database

    return redirect("schedule_day", day_of_week=day_of_week)