from django.http import HttpResponseForbidden
from django.core.management.base import BaseCommand
from django.shortcuts import get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db.models import Count
import json
from geopy.distance import geodesic
from .models import Client, WeeklyAssignment, Post, Comment, Message, MileageEntry
from .forms import ClientForm, AssignClientForm, PostForm, CommentForm
from django.views.decorators.http import require_POST


@login_required
def client_dashboard(request):
    return render(request, 'client/dashboard.html')


# ========== Utility Functions ==========

def is_admin(user):
    return user.is_staff

import requests

def get_lat_lon(address, timeout=3):
    try:
        url = "https://nominatim.openstreetmap.org/search"
        params = {
            'q': address,
            'format': 'json',
            'limit': 1
        }
        response = requests.get(url, params=params, timeout=timeout)
        response.raise_for_status()  # raise HTTPError for bad responses
        data = response.json()
        if data:
            return float(data[0]['lat']), float(data[0]['lon'])
    except (requests.RequestException, ValueError) as e:
        return None, None


def save_client_coordinates(client):
    if client.address and not client.latitude:
        lat, lon = get_lat_lon(client.address)
        if lat and lon:
            client.latitude = lat
            client.longitude = lon
            client.save()

from django.contrib.auth.views import LoginView
from django.shortcuts import redirect

from django.contrib.auth.views import LoginView
from django.shortcuts import redirect
import logging

logger = logging.getLogger(__name__)

class CustomLoginView(LoginView):
    def get_success_url(self):
        user = self.request.user
        logger.info(f"Login redirect check for user: {user.username}")

        try:
            logger.info(f"UserProfile: {user.userprofile}, is_client: {user.userprofile.is_client}")
            if user.userprofile.is_client:
                return '/client-dashboard/'
        except Exception as e:
            logger.error(f"Error accessing userprofile: {e}")
            UserProfile.objects.create(user=user, is_client=True)
            return '/client-dashboard/'

        return '/admin-panel/'


# ========== Homepage ==========

def home(request):
    posts = Post.objects.all().order_by('-created_at')
    return render(request, 'home.html', {'posts': posts})

@login_required
def delete_post(request, post_id):
    post = get_object_or_404(Post, id=post_id)
    if request.user != post.author and not request.user.is_staff:
        return HttpResponseForbidden()

    if request.method == 'POST':
        post.delete()
        return redirect('home')
    return redirect('home')


# ========== Client Views ==========

@login_required
def client_list(request):
    clients = Client.objects.all().order_by('category')
    grouped_clients = {}
    for client in clients:
        cat = client.get_category_display()
        grouped_clients.setdefault(cat, []).append(client)
    return render(request, 'client_list.html', {'grouped_clients': grouped_clients})

@login_required
def my_clients(request):
    clients = Client.objects.filter(assigned_user=request.user).order_by('category')
    grouped_clients = {}
    for client in clients:
        cat = client.get_category_display()
        grouped_clients.setdefault(cat, []).append(client)
    return render(request, 'my_clients.html', {'grouped_clients': grouped_clients})

def client_detail(request, client_id):
    client = get_object_or_404(Client, id=client_id)
    return render(request, 'client_detail.html', {'client': client})

@login_required
@user_passes_test(is_admin)
def add_client(request):
    if request.method == 'POST':
        form = ClientForm(request.POST, request.FILES, request_user=request.user)
        if form.is_valid():
            client = form.save(commit=False)

            assigned_user = form.cleaned_data.get('assigned_user')
            if assigned_user:
                client.user = assigned_user

            # TEMPORARILY SKIP GEOLOCATION
            # lat, lon = get_lat_lon(client.address)
            # if lat and lon:
            #     client.latitude = lat
            #     client.longitude = lon
            # else:
            #     form.add_error('address', "Invalid address. Please enter a valid location.")

            client.save()
            return redirect('client_list')  # or show a success message

    else:
        form = ClientForm(request_user=request.user)

    return render(request, 'add_client.html', {'form': form})



@login_required
@user_passes_test(is_admin)
def edit_client(request, client_id):
    client = get_object_or_404(Client, id=client_id)
    form = ClientForm(request.POST or None, instance=client)
    if form.is_valid():
        form.save()
        return redirect('client_detail', client_id=client.id)
    return render(request, 'edit_client.html', {'form': form, 'client': client})

@login_required
@user_passes_test(is_admin)
def delete_client(request, client_id):
    client = get_object_or_404(Client, id=client_id)
    if request.method == 'POST':
        client.delete()
        messages.success(request, f"Client '{client.name}' has been deleted.")
        return redirect('client_list')
    return render(request, 'delete_client.html', {'client': client})

@login_required
@user_passes_test(is_admin)
def assign_client(request, client_id):
    client = get_object_or_404(Client, id=client_id)
    form = AssignClientForm(request.POST or None, instance=client)
    if form.is_valid():
        form.save()
        return redirect('client_list')
    return render(request, 'assign_client.html', {'form': form, 'client': client})

# ========== Weekly Assignment Views ==========

@login_required
def weekly_calendar(request):
    assignments = WeeklyAssignment.objects.filter(user=request.user)
    week_data = {day: [] for day, _ in WeeklyAssignment.DAYS_OF_WEEK}

    for assignment in assignments:
        if assignment.day_of_week in week_data:
            week_data[assignment.day_of_week].append(assignment)
        else:
            # Optionally: log or handle invalid day assignments
            print(f"Warning: Skipping assignment with invalid day '{assignment.day_of_week}'")

    today = now().date()
    start_mileage_exists = MileageEntry.objects.filter(user=request.user, date=today, entry_type="start").exists()
    return render(request, 'weekly_calendar.html', {
        'week_data': week_data,
        'start_mileage_exists': start_mileage_exists
    })

from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt

@login_required
@csrf_exempt
def update_has_met(request):
    if request.method == 'POST':
        worker = request.user
        client_id = request.POST.get('client_id')
        has_met = request.POST.get('has_met') == 'true'

        dog = get_object_or_404(Client, id=client_id)
        relationship, _ = WorkerDogRelationship.objects.get_or_create(worker=worker, dog=dog)
        relationship.has_met = has_met
        relationship.save()
        return redirect('weekly_calendar')
    return redirect('weekly_calendar')


@login_required
@user_passes_test(is_admin)
def assign_client_to_day(request, day_of_week):
    query = request.GET.get('q', '')
    clients = Client.objects.filter(name__icontains=query) if query else Client.objects.all()
    users = User.objects.all()
    if request.method == 'POST':
        client_id = request.POST.get('client')
        user_id = request.POST.get('user')
        client = get_object_or_404(Client, id=client_id)
        user = get_object_or_404(User, id=user_id)
        WeeklyAssignment.objects.create(client=client, user=user, day_of_week=day_of_week)
        return redirect('@login_required')


@login_required
def my_clients_by_day(request, day_of_week):
    assignments = WeeklyAssignment.objects.filter(user=request.user, day_of_week=day_of_week)
    clients = [a.client for a in assignments if a.client.latitude and a.client.longitude]

    today = now().date()
    start_mileage_exists = MileageEntry.objects.filter(user=request.user, date=today, entry_type="start").exists()

    if not clients:
        return render(request, 'my_clients_by_day.html', {
            'assignments': [],
            'day_of_week': day_of_week,
            'error': 'No clients with valid locations found.',
            'start_mileage_exists': start_mileage_exists,
        })

    start_location = (41.8781, -87.6298)  # fallback starting point
    sorted_assignments = sorted(assignments,
                                key=lambda a: geodesic(start_location, (a.client.latitude, a.client.longitude)).miles)

    return render(request, 'my_clients_by_day.html', {
        'assignments': sorted_assignments,
        'day_of_week': day_of_week,
        'start_mileage_exists': start_mileage_exists,
    })

    from .models import WorkerDogRelationship
    already_met_ids = WorkerDogRelationship.objects.filter(worker=request.user, has_met=True).values_list('dog_id', flat=True)

    return render(request, 'my_clients_by_day.html', {
        'assignments': assignments,
        'day_of_week': day_of_week,
        'already_met_ids': already_met_ids,
    })

# ========== Daily Scheduling Views ==========

from django.contrib.auth.decorators import login_required, user_passes_test
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
import json

@csrf_exempt
def autosave_schedule(request):
    if request.method != 'POST':
        return JsonResponse({'error': 'Invalid request method'}, status=405)

    try:
        data = json.loads(request.body)
        assignments = data.get('assignments', [])
        day = data.get('day_of_week', 'monday')

        # First, delete all assignments for that day
        WeeklyAssignment.objects.filter(day_of_week=day).delete()

        saved = 0
        for entry in assignments:
            client_id = entry.get('dog_id')
            worker_id = entry.get('worker_id')

            if worker_id:  # Only save if dog is actually assigned to a worker
                try:
                    client = Client.objects.get(id=client_id)
                    user = User.objects.get(id=worker_id)
                    WeeklyAssignment.objects.create(
                        client=client,
                        user=user,
                        day_of_week=day,
                        time_slot=entry.get('time_slot')

                    )
                    saved += 1
                except (Client.DoesNotExist, User.DoesNotExist):
                    continue

        return JsonResponse({'status': 'success', 'saved_count': saved})

    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@login_required
@user_passes_test(is_admin)
def schedule_day(request, day_of_week):
    time_slots = ["9-11", "11-1", "1-3", "3-5"]

    assignments = WeeklyAssignment.objects.filter(day_of_week=day_of_week).select_related("client")

    schedule = {
        slot: WeeklyAssignment.objects.filter(day_of_week=day_of_week, time_slot=slot).select_related("client")
        for slot in time_slots
    }

    assigned_client_ids = set(a.client.id for a in assignments)

    worker_assignments = {}
    for assignment in assignments:
        if assignment.user:
            worker_id = str(assignment.user.id)
            if worker_id not in worker_assignments:
                worker_assignments[worker_id] = []
            worker_assignments[worker_id].append(assignment.client.id)

    all_clients = Client.objects.all()

    dog_list = []
    for client in all_clients:
        matching_assignment = next((a for a in assignments if a.client.id == client.id), None)
        dog_list.append({
            'client': client,
            'time_slot': client.time_window,
        })

    today = datetime.today()
    days_mapping = {
        "monday": 0, "tuesday": 1, "wednesday": 2, "thursday": 3,
        "friday": 4, "saturday": 5, "sunday": 6
    }
    today_weekday = today.weekday()
    selected_date = today + timedelta(days=(days_mapping[day_of_week] - today_weekday) % 7)

    workers = User.objects.filter(userprofile__is_worker=True)
    services = ["Taxi Service", "Grooming", "Overnight", "Boarding", "Field Trip", "Yard Cleanup"]

    dogs_met_by_worker = {
        str(worker.id): list(
            WorkerDogRelationship.objects.filter(worker=worker, has_met=True)
            .values_list('dog_id', flat=True)
        )
        for worker in workers
    }
    dogs_met_by_worker_json = json.dumps(dogs_met_by_worker)

    return render(request, "schedule_day.html", {
        'day_of_week': day_of_week,
        'selected_date': selected_date.strftime("%B %d, %Y"),
        'workers': workers,
        'dogs': Client.objects.all(),
        'services': services,
        'dogs_met_by_worker_json': dogs_met_by_worker_json,
        'assignments': dog_list,
        'worker_assignments': json.dumps(worker_assignments),
    })


@require_POST
@require_POST
@login_required
@user_passes_test(is_admin)
def save_schedule(request):
    data = json.loads(request.POST.get('schedule_data', '[]'))
    day = data[0]["day_of_week"] if data else None

    posted_client_ids = set()
    for item in data:
        client_id = item['client_id']
        posted_client_ids.add(client_id)

        if item['is_worker']:
            worker = User.objects.get(id=item['worker_id'])
            client = Client.objects.get(id=client_id)

            WeeklyAssignment.objects.update_or_create(
                client=client,
                day_of_week=item['day_of_week'],
                time_slot=item['time_slot'],
                defaults={'user': worker, 'recurring': True}
            )

    if day:
        WeeklyAssignment.objects.filter(day_of_week=day).exclude(client_id__in=posted_client_ids).delete()

    messages.success(request, "Schedule saved successfully.")
    return redirect('schedule_day', day_of_week=day)


from django.views.decorators.csrf import csrf_exempt

@login_required
def end_day_and_save_met(request, day_of_week):
    worker = request.user
    today = now().date()

    if request.method == 'POST':
        selected_dog_ids = request.POST.getlist('met_dogs')
        for dog in Client.objects.all():
            relationship, _ = WorkerDogRelationship.objects.get_or_create(worker=worker, dog=dog)
            relationship.has_met = str(dog.id) in selected_dog_ids
            relationship.save()

        if 'mileage' in request.POST:
            mileage = request.POST.get('mileage')
            entry_type = request.POST.get('entry_type')
            if mileage and entry_type in ['start', 'end']:
                MileageEntry.objects.create(user=worker, mileage=mileage, entry_type=entry_type, date=today)
                return redirect('weekly_calendar')
            else:
                messages.error(request, "Mileage or entry type missing.")
                return redirect('weekly_calendar')

    return redirect('weekly_calendar')




@login_required
@user_passes_test(is_admin)
def schedule_client(request, day_of_week, time_slot):
    clients = Client.objects.all()
    workers = User.objects.filter(userprofile__is_worker=True)
    if request.method == "POST":
        client_name = request.POST.get("client_name", "").strip()
        worker_id = request.POST.get("worker")
        recurring = "recurring" in request.POST
        client = Client.objects.filter(name__iexact=client_name).first()
        if not client:
            messages.error(request, "No client matches the given name. Please try again.")
            return redirect("schedule_client", day_of_week=day_of_week, time_slot=time_slot)
        worker = get_object_or_404(User, id=worker_id)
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
@user_passes_test(lambda u: u.is_staff)
def unassign_client(request, assignment_id):
    assignment = get_object_or_404(WeeklyAssignment, id=assignment_id)

    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'delete':
            assignment.delete()
            messages.success(request, f"{assignment.client.name} was removed from the schedule.")
            return redirect('schedule_day', day_of_week=assignment.day_of_week)
        elif action == 'reassign':
            new_user_id = request.POST.get('worker')
            new_user = get_object_or_404(User, id=new_user_id)
            assignment.user = new_user
            assignment.save()
            messages.success(request, f"{assignment.client.name} was reassigned to {new_user.username}.")
            return redirect('schedule_day', day_of_week=assignment.day_of_week)

    workers = User.objects.filter(userprofile__is_worker=True).exclude(id=assignment.user.id)
    return render(request, 'unassign_confirm.html', {
        'assignment': assignment,
        'workers': workers
    })




# ========== Mileage Views ==========

@login_required
def start_day(request):
    today = now().date()
    if MileageEntry.objects.filter(user=request.user, date=today, entry_type="start").exists():
        messages.error(request, "You have already started your day.")
        return redirect('weekly_calendar')
    if request.method == 'POST':
        mileage = request.POST.get('mileage')
        if mileage:
            MileageEntry.objects.create(user=request.user, mileage=mileage, entry_type="start")
            messages.success(request, "Start of day mileage recorded.")
            return redirect('weekly_calendar')
    return render(request, 'start_day.html')

@login_required
def end_day(request):
    today = now().date()
    if MileageEntry.objects.filter(user=request.user, date=today, entry_type="end").exists():
        messages.error(request, "You have already ended your day.")
        return redirect('weekly_calendar')
    if request.method == 'POST':
        mileage = request.POST.get('mileage')
        if mileage:
            MileageEntry.objects.create(user=request.user, mileage=mileage, entry_type="end")
            messages.success(request, "End of day mileage recorded.")
            return redirect('weekly_calendar')
    return render(request, 'end_day.html')

# ========== Route Optimization ==========

def optimized_route(user, day_of_week, start_location):
    assignments = WeeklyAssignment.objects.filter(user=user, day_of_week=day_of_week).select_related("client")
    time_slots = {"9-11": [], "11-1": [], "1-3": [], "3-5": []}
    for assignment in assignments:
        time_slots[assignment.time_slot].append(assignment.client)

    def sort_by_proximity(clients, start_point):
        if not clients:
            return []
        sorted_clients = []
        current_point = start_point
        while clients:
            next_client = min(clients, key=lambda c: geodesic(
                (current_point.latitude, current_point.longitude),
                (c.latitude, c.longitude)).miles)
            sorted_clients.append(next_client)
            current_point = next_client
            clients.remove(next_client)
        return sorted_clients

    route = []
    current_location = start_location
    for slot in ["9-11", "11-1", "1-3", "3-5"]:
        if time_slots[slot]:
            sorted_clients = sort_by_proximity(time_slots[slot], current_location)
            route.extend([(client, slot) for client in sorted_clients])
            current_location = sorted_clients[-1] if sorted_clients else current_location
    return route

@login_required
def optimized_route_view(request, day_of_week):
    user = request.user
    start_location = (user.latitude, user.longitude) if hasattr(user, 'latitude') and hasattr(user, 'longitude') else (0, 0)
    route = optimized_route(user, day_of_week, start_location)
    return render(request, "optimized_route.html", {
        "optimized_route": route,
        "day_of_week": day_of_week
    })

# ========== Blog / Chat ==========

@login_required
def post_detail(request, post_id):
    post = get_object_or_404(Post, id=post_id)

    if request.method == 'POST':
        form = CommentForm(request.POST)
        if form.is_valid():
            comment = form.save(commit=False)
            comment.user = request.user
            comment.post = post
            comment.save()
            return redirect('post_detail', post_id=post.id)
    else:
        form = CommentForm()

    return render(request, 'post_detail.html', {'post': post, 'form': form})

@login_required
@user_passes_test(is_admin)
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
def edit_post(request, post_id):
    post = get_object_or_404(Post, id=post_id)
    if request.user != post.author:
        return HttpResponseForbidden("You are not allowed to edit this post.")

    if request.method == 'POST':
        form = PostForm(request.POST, request.FILES, instance=post)
        if form.is_valid():
            form.save()
            return redirect('home')
    else:
        form = PostForm(instance=post)

    return render(request, 'edit_post.html', {'form': form, 'post': post})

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
    messages = Message.objects.order_by("-timestamp")[:50]
    return render(request, "chat.html", {"messages": messages})

# ========== Admin Panel ==========

from django.contrib.auth.forms import UserCreationForm

from .forms import WorkerCreationForm

@login_required
@user_passes_test(is_admin)
def add_worker(request):
    if request.method == 'POST':
        form = WorkerCreationForm(request.POST)
        if form.is_valid():
            worker = form.save(commit=False)
            worker.is_staff = form.cleaned_data.get('is_staff', False)
            worker.save()
            messages.success(request, f"Worker {worker.username} added.")
            return redirect('manage_workers')
    else:
        form = WorkerCreationForm()
    return render(request, 'add_worker.html', {'form': form})

@login_required
def review_uploaded_dog_forms(request):
    if not request.user.is_staff:
        return redirect('client-dashboard')

    submissions = SubmittedDogForm.objects.all().order_by('-submitted_at')
    return render(request, 'admin/review_uploaded_forms.html', {'submissions': submissions})


def assign_user_to_client(request):
    initial = {}
    client_id = request.GET.get('client_id')
    if client_id:
        try:
            initial['client'] = Client.objects.get(id=client_id)
        except Client.DoesNotExist:
            pass

    form = AssignUserToClientForm(request.POST or None, initial=initial)

    if form.is_valid():
        client = form.cleaned_data['client']
        user = form.cleaned_data['user']
        client.user = user
        client.save()
        messages.success(request, f"{client.dog_name or client.name} was assigned to {user.username}.")
        return redirect('client_detail', client.id)

    return render(request, 'assign_user_to_client.html', {'form': form})

@login_required
def approve_dog(request, dog_id):
    dog = get_object_or_404(PendingDog, id=dog_id)
    dog.status = 'approved'
    dog.save()

    Client.objects.create(
        name=dog.dog_name,
        dog_name=dog.dog_name,
        owner_name=dog.owner.get_full_name() or dog.owner.username,
        email=dog.owner.email,
        time_window=dog.time_window,
        walk_length=dog.walk_length,
        instructions=dog.instructions
    )
    return redirect('review-pending-dogs')


@login_required
def deny_dog(request, dog_id):
    dog = get_object_or_404(PendingDog, id=dog_id)
    dog.status = 'denied'
    dog.save()
    return redirect('review-pending-dogs')

# views.py
from django.contrib.auth.decorators import login_required
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib import messages
from .forms import AssignUserToClientForm
from .models import Client

@staff_member_required
def assign_user_to_client(request):
    initial = {}
    client_id = request.GET.get('client_id')
    if client_id:
        try:
            initial['client'] = Client.objects.get(id=client_id)
        except Client.DoesNotExist:
            pass

    form = AssignUserToClientForm(request.POST or None, initial=initial)

    if form.is_valid():
        client = form.cleaned_data['client']
        user = form.cleaned_data['user']
        client.user = user
        client.save()
        messages.success(request, f"{client.dog_name or client.name} was successfully assigned to {user.username}.")
        return redirect('client_detail', client.id)

    return render(request, 'assign_user_to_client.html', {'form': form})



@login_required
@user_passes_test(is_admin)
def delete_worker(request, user_id):
    user = get_object_or_404(User, id=user_id)
    if request.method == 'POST':
        user.delete()
        messages.success(request, f"Worker {user.username} deleted.")
    return redirect('manage_workers')


from django.contrib.auth.models import User
from .models import WorkerDogRelationship, WeeklyAssignment

@login_required
@user_passes_test(is_admin)
def admin_panel(request):
    users = User.objects.filter(userprofile__is_worker=True)
    mileage_reports = {}
    today = now().date()

    for user in users:
        start = MileageEntry.objects.filter(user=user, entry_type="start", date=today).first()
        end = MileageEntry.objects.filter(user=user, entry_type="end", date=today).first()
        total = max(0, end.mileage - start.mileage) if start and end else "N/A"

        mileage_reports[user.username] = {
            'start_mileage': start.mileage if start else "N/A",
            'end_mileage': end.mileage if end else "N/A",
            'total_miles': total
        }

    client_reports = WeeklyAssignment.objects.filter(date=today).values('user__username').annotate(total_clients=Count('client')) \
                      if hasattr(WeeklyAssignment, 'date') else []

    return render(request, 'admin_panel.html', {
        'mileage_reports': mileage_reports,
        'client_reports': client_reports
    })

@login_required
@user_passes_test(is_admin)
def manage_workers(request):
    workers = User.objects.filter(userprofile__is_worker=True)

    if request.method == 'POST':
        if 'delete_worker_id' in request.POST:
            worker_id = request.POST['delete_worker_id']
            User.objects.filter(id=worker_id).delete()
            messages.success(request, "Worker deleted successfully.")
            return redirect('manage_workers')

    return render(request, 'manage_workers.html', {
        'workers': workers,
        'form': WorkerCreationForm()
    })

@login_required
@user_passes_test(is_admin)
def manage_clients(request):
    clients = Client.objects.all()
    users = User.objects.all()

    if request.method == 'POST':
        if 'delete_client_id' in request.POST:
            client_id = request.POST['delete_client_id']
            Client.objects.filter(id=client_id).delete()
            messages.success(request, "Client deleted successfully.")
            return redirect('manage_clients')

    return render(request, 'manage_clients.html', {
        'clients': clients,
        'users': users,
        'form': UserCreationForm()
    })



@login_required
@user_passes_test(is_admin)
def admin_history(request):
    users = User.objects.filter(userprofile__is_worker=True)
    today = now().date()
    mileage_history = []

    for user in users:
        daily_stats = []
        for i in range(14):
            date = today - timedelta(days=i)
            start = MileageEntry.objects.filter(user=user, entry_type="start", date=date).first()
            end = MileageEntry.objects.filter(user=user, entry_type="end", date=date).first()
            total = (end.mileage - start.mileage) if start and end else None
            client_count = WeeklyAssignment.objects.filter(user=user, date=date).count() \
                            if hasattr(WeeklyAssignment, 'date') else "?"

            daily_stats.append({
                'date': date,
                'start': start.mileage if start else None,
                'end': end.mileage if end else None,
                'miles': total,
                'clients': client_count
            })

        mileage_history.append({
            'user': user,
            'stats': daily_stats
        })

    return render(request, 'admin_history.html', {
        'mileage_history': mileage_history
    })

from django.contrib.auth.forms import UserCreationForm
from .models import UserProfile

@login_required
@user_passes_test(is_admin)
def add_client_user(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            from .models import UserProfile
            profile, created = UserProfile.objects.get_or_create(user=user)
            profile.is_client = True
            profile.save()

            messages.success(request, f"Client account for {user.username} created.")
            return redirect('admin_panel')
    else:
        form = UserCreationForm()
    return render(request, 'add_client_user.html', {'form': form})




# ========== Management Command ==========

class Command(BaseCommand):
    help = "Reset weekly client assignments"

    def handle(self, *args, **kwargs):
        today = datetime.date.today()
        if today.weekday() == 0:
            WeeklyAssignment.objects.all().delete()
            self.stdout.write(self.style.SUCCESS('Weekly assignments have been reset.'))

# ========== Client Side ==========

@login_required
def client_dashboard(request):
    # basic welcome + summary
    return render(request, 'client/dashboard.html')

@login_required
def client_schedule(request):
    try:
        client = Client.objects.get(user=request.user)
    except Client.DoesNotExist:
        return redirect('upload-dog-form')

    assignments = WeeklyAssignment.objects.filter(client=client)
    return render(request, 'client/schedule.html', {'assignments': assignments})


from .models import Client
from .forms import ClientForm

# views.py
from .models import Client, UserProfile

@login_required
def my_dog(request):

    if not request.user.userprofile.is_client:
        return redirect('admin-panel')

    try:
        client_profile = Client.objects.get(user=request.user)
        return render(request, 'client/my_dog_profile.html', {'dog': client_profile})
    except Client.DoesNotExist:
        return redirect('upload-dog-form')


@login_required
def edit_dog_info(request):
    from .forms import ClientForm

    if request.method == 'POST':
        form = ClientForm(request.POST, request.FILES)
        if form.is_valid():
            client = form.save(commit=False)
            client.email = request.user.email  # or other logic to associate
            client.save()
            messages.success(request, "Dog information saved!")
            return redirect('client_dashboard')
    else:
        form = ClientForm()

    return render(request, 'client/submit_dog.html', {'form': form})

import calendar
from datetime import date, datetime, timedelta
from django.shortcuts import render
from django.utils.timezone import now
from calendar import monthrange
from .models import WeeklyAssignment
from django.contrib.auth.decorators import login_required

@login_required
def client_schedule_calendar(request):
    user = request.user
    profile = user.userprofile

    if not profile.is_client:
        return redirect('admin-panel')  # Or a 403 page

    today = now().date()
    year = int(request.GET.get("year", today.year))
    month = int(request.GET.get("month", today.month))

    _, days_in_month = monthrange(year, month)
    start_date = date(year, month, 1)
    end_date = date(year, month, days_in_month)

    assignments = WeeklyAssignment.objects.filter(client__user=user)

    weekday_map = {
        'monday': 0, 'tuesday': 1, 'wednesday': 2, 'thursday': 3,
        'friday': 4, 'saturday': 5, 'sunday': 6
    }

    calendar_data = {}

    for day in range(1, days_in_month + 1):
        current_date = date(year, month, day)
        weekday_num = current_date.weekday()

        matches = []
        for assignment in assignments:
            if weekday_map[assignment.day_of_week] == weekday_num:
                matches.append(assignment)

        if matches:
            calendar_data[current_date] = matches

    context = {
        "calendar_data": calendar_data,
        "month_name": calendar.month_name[month],
        "year": year,
        "month": month,
        "weekday_names": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"],
    }

    return render(request, "client/schedule_calendar.html", context)


@login_required
def client_request(request):
    return render(request, 'client/request_walk.html')

@login_required
def upload_dog_form(request):
    if not request.user.userprofile.is_client:
        return redirect('admin-panel')

    form = SubmittedDogFormUploadForm(request.POST or None, request.FILES or None)
    if form.is_valid():
        dog_form = form.save(commit=False)
        dog_form.client = request.user
        dog_form.save()
        messages.success(request, "Form submitted successfully!")
        return redirect('client-dashboard')

    return render(request, 'client/upload_dog_form.html', {'form': form})

# views.py
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from .forms import SubmittedDogFormUploadForm

@login_required
def submit_dog(request):
    if not request.user.userprofile.is_client:
        return redirect('admin-panel')

    form = SubmittedDogFormUploadForm(request.POST or None, request.FILES or None)
    if form.is_valid():
        dog_form = form.save(commit=False)
        dog_form.client = request.user
        dog_form.save()
        return redirect('client-dashboard')

    return render(request, 'client/upload_dog_form.html', {'form': form})

from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from .models import SubmittedDogForm

@login_required
def review_pending_dogs(request):
    if not request.user.is_staff:
        return redirect('client-dashboard')

    pending_forms = SubmittedDogForm.objects.filter(reviewed=False).order_by('-submitted_at')
    return render(request, 'admin/review_uploaded_forms.html', {
        'submissions': pending_forms
    })
