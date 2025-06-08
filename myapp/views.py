from .forms import *
from .models import *
import requests
import json
import logging

from collections import defaultdict
from django.http import HttpResponse
from calendar import monthrange, month_name, weekday
from datetime import date, timedelta, datetime

from django.core.management.base import BaseCommand
from django.db.models import Q
from django.db.models import Count
from geopy.distance import geodesic
from django.views.decorators.http import require_POST
from django.http import JsonResponse
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.decorators import user_passes_test
from django.contrib.auth.views import LoginView
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from django.utils.timezone import now
from django.http import HttpResponseForbidden
from django.shortcuts import render
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, get_object_or_404
from django.utils.timezone import localtime





def client_dashboard(request):
    user = request.user
    client = Client.objects.get(user=user)

    # Box A: Show warning if Friday/Saturday/Sunday
    today = date.today()
    is_warning_day = today.weekday() in [4, 5, 6]  # 4 = Friday

    # Box C: Alerts — global (@everyone) or client-specific
    alerts = ClientAlert.objects.all().order_by('-created_at')[:5]

    weekdays = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]

    return render(request, 'client/dashboard.html', {
        'alerts': alerts,
        'is_warning_day': is_warning_day,
        'countdown_days': (6 - today.weekday()),  # For the Sunday 11:59 PM reminder
        'weekdays': weekdays,
    })





# ========== Utility Functions ==========

def is_admin(user):
    return user.is_authenticated and user.is_staff


def is_client(user):
    return hasattr(user, 'userprofile') and user.userprofile.is_client


def get_lat_lon(address, timeout=3):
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
        return None, None


def save_client_coordinates(client):
    if client.address and not client.latitude:
        lat, lon = get_lat_lon(client.address)
        if lat and lon:
            client.latitude = lat
            client.longitude = lon
            client.save()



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

        return '/home/'


# ========== Homepage ==========

def home(request):
    if not request.user.userprofile.is_worker:
        return render(request, "not_a_worker.html")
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
    if not request.user.userprofile.is_worker:
        return render(request, "not_a_worker.html")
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
    if not request.user.userprofile.is_worker:
        return render(request, "not_a_worker.html")
    assignments = WeeklyAssignment.objects.filter(user=request.user)
    week_data = {day: [] for day, _ in WeeklyAssignment.DAYS_OF_WEEK}

    for assignment in assignments:
        if assignment.day_of_week in week_data:
            week_data[assignment.day_of_week].append(assignment)
        else:
            print(f"Warning: Skipping assignment with invalid day '{assignment.day_of_week}'")

    today = now().date()
    start_mileage_exists = MileageEntry.objects.filter(user=request.user, date=today, entry_type="start").exists()
    return render(request, 'weekly_calendar.html', {
        'week_data': week_data,
        'start_mileage_exists': start_mileage_exists
    })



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


@csrf_exempt
@login_required
def reassign_dog(request):
    if request.method != "POST":
        return JsonResponse({"error": "Invalid method"}, status=405)

    try:
        data = json.loads(request.body.decode("utf-8"))
        dog_id = data.get("dog_id")
        new_worker_id = data.get("new_worker_id")
        day_of_week = data.get("day_of_week")

        if not dog_id or not new_worker_id or not day_of_week:
            return JsonResponse({"error": "Missing data"}, status=400)

        from .models import WeeklyAssignment
        assignment = WeeklyAssignment.objects.filter(client_id=dog_id, day_of_week=day_of_week).first()

        if not assignment:
            return JsonResponse({"error": "Assignment not found"}, status=404)

        assignment.user_id = new_worker_id
        assignment.save()

        return JsonResponse({"status": "ok"})

    except Exception as e:
        return JsonResponse({"error": str(e)}, status=400)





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

    clients = [a.client for a in assignments]

    today = now().date()
    start_mileage_exists = MileageEntry.objects.filter(
        user=request.user, date=today, entry_type="start"
    ).exists()

    workers = User.objects.filter(userprofile__is_worker=True)
    current_worker_id = request.user.id

    if not clients:
        return render(request, 'my_clients_by_day.html', {
            'assignments': [],
            'day_of_week': day_of_week,
            'error': 'No clients assigned today.',
            'start_mileage_exists': start_mileage_exists,
            'current_worker_id': current_worker_id,
            'workers': workers,
        })

    sorted_assignments = assignments

    already_met_ids = WorkerDogRelationship.objects.filter(
        worker=request.user, has_met=True
    ).values_list('dog_id', flat=True)

    return render(request, 'my_clients_by_day.html', {
        'assignments': sorted_assignments,
        'day_of_week': day_of_week,
        'start_mileage_exists': start_mileage_exists,
        'workers': workers,
        'current_worker_id': current_worker_id,
        'already_met_ids': already_met_ids,
    })


# ========== Daily Scheduling Views ==========

@csrf_exempt
def autosave_schedule(request):
    if request.method != 'POST':
        return JsonResponse({'error': 'Invalid request method'}, status=405)

    try:
        data = json.loads(request.body)
        assignments = data.get('assignments', [])
        day = data.get('day_of_week', 'monday')

        WeeklyAssignment.objects.filter(day_of_week=day).delete()

        saved = 0
        for entry in assignments:
            client_id = entry.get('dog_id')
            worker_id = entry.get('worker_id')

            if worker_id:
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
    time_slots = ["8-10", "10-12", "11-1", "12-2", "1-3", "2-4"]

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
        'current_worker_id': request.user.id,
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

@login_required
@user_passes_test(lambda u: u.is_staff)
def send_alert(request):
    if request.method == "POST":
        form = ClientAlertForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('admin_panel')  # or wherever you want to redirect after
    else:
        form = ClientAlertForm()

    return render(request, 'send_alert.html', {'form': form})

@login_required
@user_passes_test(lambda u: u.is_staff)
def appointment_inbox(request):
    pending = AppointmentRequest.objects.filter(approved=None).order_by('date', 'time_slot')
    return render(request, "appointment_inbox.html", {"appointments": pending})




@login_required
@user_passes_test(lambda u: u.is_staff)
@require_POST
def approve_appointment(request, appointment_id):
    action = request.POST.get("action")
    appt = get_object_or_404(AppointmentRequest, id=appointment_id)

    if action == "approve":
        appt.approved = True
        appt.save()

        # Normalize the service type
        service_type = appt.service_type.lower()

        model_map = {
            "walk": WalkAppointment,
            "walks": WalkAppointment,  # handles plural typo
            "grooming": GroomingAppointment,
            "boarding": BoardingAppointment,
            "misc": MiscAppointment
        }

        model_cls = model_map.get(service_type)

        if model_cls:
            model_cls.objects.create(
                client=appt.client,
                dog_name=appt.client.dog_name,
                date=appt.date,
                time_slot=appt.time_slot
            )
        elif service_type == "overnight":
            # Log or store somewhere that overnight requests are separate
            print(f"[INFO] Overnight request approved: {appt}")
            # Optionally: create a dedicated OvernightAppointment model
        else:
            print(f"[WARNING] Unknown service_type '{appt.service_type}' — nothing created.")

    elif action == "decline":
        appt.approved = False
        appt.save()

    return redirect('appointment_inbox')


@login_required
@user_passes_test(is_admin)
def add_worker(request):
    if request.method == 'POST':
        form = WorkerCreationForm(request.POST)
        if form.is_valid():
            worker = form.save(commit=False)
            worker.is_staff = form.cleaned_data.get('is_staff', False)
            worker.save()

            UserProfile.objects.update_or_create(
                user=worker,
                defaults={'is_worker': True}
            )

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
    return render(request, 'review_uploaded_forms.html', {'submissions': submissions})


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

from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from calendar import monthrange, weekday
from datetime import date, timedelta
from .models import AppointmentRequest, Client

@login_required
def client_schedule(request):
    today = date.today()
    year = today.year
    month = today.month

    # Get first and last day of month
    first_day = date(year, month, 1)
    last_day = date(year, month, monthrange(year, month)[1])

    # Padding for calendar layout
    first_weekday = weekday(year, month, 1)  # 0 = Monday
    blank_days = [None] * ((first_weekday + 1) % 7)

    # Generate all days in the month
    all_days = []
    current = first_day
    while current <= last_day:
        all_days.append(current)
        current += timedelta(days=1)

    try:
        client = Client.objects.get(user=request.user)
    except Client.DoesNotExist:
        return render(request, "client/no_dog_assigned.html")  # <- New page!

    appointments = AppointmentRequest.objects.filter(client=client, date__range=(first_day, last_day))
    appt_by_day = {}
    for appt in appointments:
        appt_by_day.setdefault(appt.date, []).append(appt)

    return render(request, "client/schedule.html", {
        "blank_days": blank_days,
        "days": all_days,
        "appt_by_day": appt_by_day,
        "month_name": today.strftime("%B"),
        "year": year,
    })



@login_required
def my_dog(request):

    if not request.user.userprofile.is_client:
        return redirect('admin_panel')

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


@login_required
def client_schedule_calendar(request):
    today = date.today()
    year, month = today.year, today.month
    start_date = date(year, month, 1)
    first_day_of_month = start_date.weekday()

    empty_days = (first_day_of_month + 1) % 7

    # Generate list of all days in the month
    next_month = start_date.replace(day=28) + timedelta(days=4)
    last_day = (next_month - timedelta(days=next_month.day)).day
    days = [date(year, month, d) for d in range(1, last_day + 1)]

    client = Client.objects.get(user=request.user)
    appointments = AppointmentRequest.objects.filter(client=client, date__month=month)

    appointments_by_day = defaultdict(list)
    for appt in appointments:
        appointments_by_day[appt.date].append(appt)

    return render(request, "client/schedule.html", {
        "month_name": start_date.strftime("%B"),
        "year": year,
        "first_day_of_month": range(empty_days),
        "days": days,
        "appointments_by_day": {
            'day_map': appointments_by_day
        }
    })


@login_required
def upload_dog_form(request):
    if not request.user.userprofile.is_client:
        return redirect('client_dashboard')

    form = SubmittedDogFormUploadForm(request.POST or None, request.FILES or None)
    if form.is_valid():
        dog_form = form.save(commit=False)
        dog_form.client = request.user
        dog_form.save()
        messages.success(request, "Form submitted successfully!")
        return redirect('client_dashboard')

    return render(request, 'client/upload_dog_form.html', {'form': form})


@login_required
def review_pending_dogs(request):
    if not request.user.is_staff:
        return redirect('client-dashboard')

    pending_forms = SubmittedDogForm.objects.filter(reviewed=False).order_by('-submitted_at')
    return render(request, 'review_uploaded_forms.html', {
        'submissions': pending_forms
    })




@login_required
def select_service(request):
    try:
        client = request.user.client
        services = [
            {"slug": "walk", "name": "Walk", "icon": "🐾"},
            {"slug": "grooming", "name": "Grooming", "icon": "✂️"},
            {"slug": "boarding", "name": "Boarding", "icon": "🏠"},
            {"slug": "other", "name": "Other", "icon": "📋"},
        ]
        return render(request, "client/select_service.html", {"services": services})
    except AttributeError:
        # This is the fix:
        return render(request, "client/no_dog_assigned.html")


@login_required
@user_passes_test(is_client)
def choose_other_service(request):
    if request.method == "POST":
        selected = request.POST.get("other_service")
        if selected:
            return redirect('service_calendar', service_type=selected.lower().replace(" ", "-"))
    return render(request, 'client/choose_other_service.html')



@login_required
def overnight_booking_view(request):
    today = now().date()
    year = int(request.GET.get("year", today.year))
    month = int(request.GET.get("month", today.month))
    _, days_in_month = monthrange(year, month)

    first_day_of_week = date(year, month, 1).weekday()
    first_day_of_sunday_week = (first_day_of_week + 1) % 7

    days = [date(year, month, day) for day in range(1, days_in_month + 1)]

    if request.method == "POST":
        date_str = request.POST.get("start_date")
        if date_str:
            start_date = datetime.strptime(date_str, "%Y-%m-%d")
            start_dt = start_date.replace(hour=20, minute=0)
            end_dt = start_dt + timedelta(hours=12)
            client = Client.objects.get(user=request.user)

            AppointmentRequest.objects.create(
                client=client,
                service_type="overnight",
                date=start_dt,
                time_slot="8PM–8AM"
            )

            messages.success(request, f"Overnight booked for {start_date.strftime('%B %d')}!")
            return redirect("client_dashboard")

    return render(request, "client/overnight_date_picker.html", {
        "month": month,
        "year": year,
        "month_name": month_name[month],
        "days": days,
        "first_day_of_month": range(first_day_of_sunday_week),
        "service_type": "overnight",
    })



@login_required
def service_calendar(request, service_type):
    profile = getattr(request.user, "userprofile", None)
    if not profile or not profile.is_client:
        return HttpResponseForbidden("You must be a client to access this page.")

    today = now().date()
    year = int(request.GET.get("year", today.year))
    month = int(request.GET.get("month", today.month))
    _, days_in_month = monthrange(year, month)

    first_day_of_week = date(year, month, 1).weekday()  # Monday=0, Sunday=6
    first_day_of_sunday_week = (first_day_of_week + 1) % 7  # Sunday=0

    days = [date(year, month, day) for day in range(1, days_in_month + 1)]

    return render(request, "client/service_calendar.html", {
        "service_type": service_type,
        "month": month,
        "year": year,
        "month_name": month_name[month],
        "days": days,
        "first_day_of_month": range(first_day_of_sunday_week),
    })




@login_required
def schedule_time_slots(request, service_type, date):
    if not request.user.userprofile.is_client:
        return redirect('client_dashboard')

    time_slots = ["8-10", "10-12", "11-1", "12-2", "1-3", "2-4"]

    if request.method == "POST":
        client = Client.objects.get(user=request.user)
        slot = request.POST.get("confirmed_slot")

        # Avoid duplicates (optional)
        existing = AppointmentRequest.objects.filter(
            client=client, service_type=service_type, date=date, time_slot=slot, approved=None
        ).first()
        if not existing:
            AppointmentRequest.objects.create(
                client=client,
                service_type=service_type,
                date=date,
                time_slot=slot,
            )
            messages.success(request, "Appointment request submitted!")
        else:
            messages.warning(request, "You already requested this slot.")

        return redirect('client_dashboard')

    return render(request, "client/time_slots.html", {
        "service_type": service_type,
        "date": date,
        "time_slots": time_slots,
    })



@login_required
def confirm_service(request):
    if request.method == "POST":
        service_type = request.POST.get("service_type")
        date_str = request.POST.get("date")

        if not request.user.userprofile.is_client:
            return redirect("client_dashboard")

        try:
            client = Client.objects.get(user=request.user)
            date = datetime.strptime(date_str, "%Y-%m-%d").date()

            if service_type == "overnight":
                start_time = datetime.combine(date, datetime.min.time()).replace(hour=20)
                end_time = start_time + timedelta(hours=12)
                time_slot = "8PM–8AM"
            else:
                # If other services use this later
                time_slot = None
                start_time = date

            AppointmentRequest.objects.create(
                client=client,
                service_type=service_type,
                date=start_time,
                time_slot=time_slot,
            )

            messages.success(request, f"{service_type.title()} scheduled for {date.strftime('%b %d')}!")
            return redirect("client_dashboard")

        except Exception as e:
            messages.error(request, f"Error scheduling appointment: {e}")
            return redirect("select_service")


@login_required
def decline_appointment(request, appointment_id):
    if request.user.is_staff:
        appointment = get_object_or_404(AppointmentRequest, id=appointment_id)
        appointment.approved = False
        appointment.save()
    return redirect('appointment_inbox')
