# ========================
# Django Core Imports
# ========================
from calendar import monthrange
import calendar
import json
from collections import defaultdict

from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.admin.views.decorators import staff_member_required

from django.db import transaction
from django.db.models import Count

from django.forms import modelformset_factory

from django.http import (
    JsonResponse,
    HttpResponseForbidden,
    HttpResponseBadRequest
)
from django.shortcuts import (
    render,
    get_object_or_404
)
from django.utils.timezone import now
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

# ========================
# App-Specific Imports
# ========================
from myapp.forms import *
from myapp.models import *
from myapp.models import get_optimized_route, geocode_address
from myapp.decorators import *

# ========================
# Utility Functions
# ========================
from myapp.utils.google_docs import get_google_doc_content
from myapp.utils.utils import (
    build_month_calendar,
    format_time_slot
)

# ========================
# Third-Party / Misc
# ========================
import secrets
import string
# ========================
# Constants
# ========================
ROUTE_START_ADDRESS = "301 Blackstone Ave, Willow Springs, IL"
ROUTE_START_COORDS = geocode_address(ROUTE_START_ADDRESS)


# ========== Homepage ==========

def home(request):
    if not request.user.userprofile.is_worker:
        return render(request, "not_a_worker.html")
    posts = Post.objects.all().order_by('-created_at')
    return render(request, 'worker/home.html', {'posts': posts})

@login_required
def delete_post(request, post_id):
    post = get_object_or_404(Post, id=post_id)
    if request.user != post.author and not request.user.is_staff:
        return HttpResponseForbidden()

    if request.method == 'POST':
        post.delete()
        return redirect('worker:home')
    return redirect('worker:home')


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
    return render(request, 'worker/client_list.html', {'grouped_clients': grouped_clients})

@login_required
def my_clients(request):
    clients = Client.objects.filter(assigned_user=request.user).order_by('category')
    grouped_clients = {}
    for client in clients:
        cat = client.get_category_display()
        grouped_clients.setdefault(cat, []).append(client)
    return render(request, 'worker/my_clients.html', {'grouped_clients': grouped_clients})



def client_detail(request, client_id):
    client = get_object_or_404(Client, id=client_id)
    google_instructions = None
    google_image = None

    if client.google_doc_id:
        try:
            doc_data = get_google_doc_content(client.google_doc_id)
            google_instructions = doc_data.get("text")
            google_image = doc_data.get("image_url")
        except Exception as e:
            google_instructions = "Unable to load instructions from Google Docs."

    return render(request, 'worker/client_detail.html', {
        'client': client,
        'google_instructions': google_instructions,
        'google_image': google_image,
    })


@login_required
@user_passes_test(is_admin)
def add_client(request):

    if request.method == 'POST':
        form = ClientForm(request.POST, request.FILES, request_user=request.user)
        if form.is_valid():
            client = form.save(commit=False)

            client = form.save()

            client.save()
            return redirect('worker:client_list')  # or show a success message

    else:
        form = ClientForm(request_user=request.user)



    return render(request, 'worker/add_client.html', {'form': form})

@login_required
@user_passes_test(is_admin)
def edit_client(request, client_id):
    client = get_object_or_404(Client, id=client_id)
    form = ClientForm(request.POST or None, instance=client)
    if form.is_valid():
        form.save()
        return redirect('worker:client_detail', client_id=client.id)
    return render(request, 'worker/edit_client.html', {'form': form, 'client': client})

@login_required
@user_passes_test(is_admin)
def delete_client(request, client_id):
    client = get_object_or_404(Client, id=client_id)
    if request.method == 'POST':
        client.delete()
        messages.success(request, f"Client '{client.name}' has been deleted.")
        return redirect('worker:client_list')
    return render(request, 'worker/delete_client.html', {'client': client})

@login_required
@user_passes_test(is_admin)
def assign_client(request, client_id):
    client = get_object_or_404(Client, id=client_id)
    form = AssignClientForm(request.POST or None, instance=client)
    if form.is_valid():
        form.save()
        return redirect('worker:client_list')
    return render(request, 'worker/assign_client.html', {'form': form, 'client': client})

# ========== Weekly Assignment Views ==========
# View that renders the weekly calendar for a worker showing their appointments
# and whether they have started mileage tracking for the current day.
@login_required
def weekly_calendar(request):
    # Ensure only workers can access this view
    if not request.user.userprofile.is_worker:
        return render(request, "not_a_worker.html")

    worker = request.user
    today = now().date()
    start_str = request.GET.get('start')

    # Determine the start of the week (default is this week's Monday)
    if start_str:
        try:
            start_date = datetime.strptime(start_str, "%Y-%m-%d").date()
        except ValueError:
            start_date = today
    else:
        start_date = today - timedelta(days=today.weekday())  # go back to Monday

    # Generate the list of dates for the 7-day week
    week_dates = [start_date + timedelta(days=i) for i in range(7)]

    # Initialize dictionary keyed by weekday name (e.g., "monday") with empty appointment lists
    week_data = {date.strftime("%A").lower(): [] for date in week_dates}

    # Loop through each date and gather all appointments assigned to this worker
    for date in week_dates:
        walks = WalkAppointment.objects.filter(worker=worker, date=date)
        groomings = GroomingAppointment.objects.filter(worker=worker, date=date)
        boardings = BoardingAppointment.objects.filter(worker=worker, start_date__lte=date, end_date__gte=date)
        miscs = MiscAppointment.objects.filter(worker=worker, date=date)
        overnights = OvernightAppointment.objects.filter(worker=worker, date=date)

        # Combine all appointments into one list for that day
        all_appointments = list(walks) + list(groomings) + list(boardings) + list(miscs) + list(overnights)

        # Store in week_data using lowercase weekday name as key
        week_data[date.strftime("%A").lower()] = all_appointments

    # Check if worker has already entered starting mileage for today
    start_mileage_exists = MileageEntry.objects.filter(user=worker, date=today, entry_type="start").exists()

    # Render the weekly calendar template with all gathered data
    return render(request, 'worker/weekly_calendar.html', {
        'week_data': week_data,
        'start_mileage_exists': start_mileage_exists,
        'week_start': start_date,
        'week_dates': week_dates,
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
        return redirect('worker:weekly_calendar')
    return redirect('worker:weekly_calendar')


@csrf_exempt
@login_required
def reassign_dog(request):
    if request.method != "POST":
        return JsonResponse({"error": "Invalid method"}, status=405)

    try:
        data = json.loads(request.body.decode("utf-8"))
        dog_id = data.get("dog_id")
        new_worker_id = data.get("new_worker_id")
        appointment_date_str = data.get("date")  # Expecting YYYY-MM-DD
        service_type = data.get("service_type", "walk")  # optional for future flexibility

        if not dog_id or not new_worker_id or not appointment_date_str:
            return JsonResponse({"error": "Missing required fields"}, status=400)

        from datetime import datetime
        appointment_date = datetime.strptime(appointment_date_str, "%Y-%m-%d").date()

        # Example: Reassign WalkAppointment only
        appointment = WalkAppointment.objects.filter(
            client_id=dog_id,
            date=appointment_date
        ).first()

        if not appointment:
            return JsonResponse({"error": "Appointment not found"}, status=404)

        appointment.worker_id = new_worker_id
        appointment.save()

        return JsonResponse({"status": "ok"})

    except Exception as e:
        return JsonResponse({"error": str(e)}, status=400)


@login_required
def my_clients_by_day(request, day_of_week):
    worker = request.user
    today = now().date()

    # Map day_of_week (e.g., 'monday') to actual date
    weekday_lookup = {
        'monday': 0, 'tuesday': 1, 'wednesday': 2,
        'thursday': 3, 'friday': 4, 'saturday': 5, 'sunday': 6
    }
    target_weekday = weekday_lookup[day_of_week.lower()]

    # Anchor to Monday of this week, then add offset
    start_of_week = today - timedelta(days=today.weekday())
    target_date = start_of_week + timedelta(days=target_weekday)

    # Gather appointments for this worker on that date
    walks = WalkAppointment.objects.filter(worker=worker, date=target_date)
    groomings = GroomingAppointment.objects.filter(worker=worker, date=target_date)
    boardings = BoardingAppointment.objects.filter(worker=worker, start_date__lte=target_date, end_date__gte=target_date)
    miscs = MiscAppointment.objects.filter(worker=worker, date=target_date)
    overnights = OvernightAppointment.objects.filter(worker=worker, date=target_date)

    all_appointments = list(walks) + list(groomings) + list(boardings) + list(miscs) + list(overnights)

    # If no appointments, show the no-clients message
    if not all_appointments:
        return render(request, 'worker/my_clients_by_day.html', {
            'assignments': [],
            'day_of_week': day_of_week,
            'error': 'No clients assigned today.',
            'start_mileage_exists': False,
            'current_worker_id': worker.id,
            'workers': User.objects.filter(userprofile__is_worker=True),
            'show_mileage_buttons': False,
        })

    # Mileage buttons (only show if looking at today’s appointments)
    today_weekday = today.strftime("%A").lower()
    show_mileage_buttons = (day_of_week.lower() == today_weekday)

    start_mileage_exists = MileageEntry.objects.filter(user=worker, date=today, entry_type="start").exists() if show_mileage_buttons else False
    end_mileage_exists = MileageEntry.objects.filter(user=worker, date=today, entry_type="end").exists() if show_mileage_buttons else False

    already_met_ids = WorkerDogRelationship.objects.filter(worker=worker, has_met=True).values_list('dog_id', flat=True)

    return render(request, 'worker/my_clients_by_day.html', {
        'assignments': all_appointments,
        'day_of_week': day_of_week,
        'start_mileage_exists': start_mileage_exists,
        'end_mileage_exists': end_mileage_exists,
        'workers': User.objects.filter(userprofile__is_worker=True),
        'current_worker_id': worker.id,
        'already_met_ids': already_met_ids,
        'show_mileage_buttons': show_mileage_buttons,
    })


# ========== Daily Scheduling Views ==========

@csrf_exempt
@login_required
@user_passes_test(is_admin)
def autosave_schedule(request):

    if request.method != 'POST':
        return JsonResponse({'error': 'Invalid request method'}, status=405)

    try:
        data = json.loads(request.body)
        assignments = data.get('assignments', [])

        saved = 0
        for entry in assignments:
            client_id = entry.get('dog_id')
            worker_id = entry.get('worker_id')
            date_str = entry.get('date')
            time_slot = entry.get('time_slot', None)

            print(f"DEBUG: client_id={client_id}, worker_id={worker_id}, date_str={date_str}")

            if not (client_id and date_str):
                continue

            print("WE DO NOT MAKE IT HERE")
            date = datetime.strptime(date_str, '%Y-%m-%d').date()


            # Check if WalkAppointment already exists for this dog on this date
            appointment, created = WalkAppointment.objects.get_or_create(
                client_id=client_id,
                date=date,
                defaults={
                    'dog_name': Client.objects.get(id=client_id).dog_name,
                    'time_slot': time_slot or "10-12",  # Optional: provide fallback time
                }
            )
            if worker_id is None:
                appointment.worker_id = None  # Clear the worker when unassigned
            else:
                appointment.worker_id = worker_id  #  Assign worker when present

            print(f"Checking entry: client_id={client_id}, worker_id={worker_id}, date_str={date_str}")

            if time_slot:
                appointment.time_slot = time_slot
                print(f"Saving appointment: client_id={client_id}, worker_id={worker_id}, date={date}")

            print("APPOINTMENT BEFORE SAVE:")
            print(f"  client_id: {appointment.client_id}")
            print(f"  worker_id: {appointment.worker_id}")
            print(f"  date: {appointment.date}")
            print(f"  time_slot: {appointment.time_slot}")

            appointment.save()
            saved += 1

        return JsonResponse({'status': 'success', 'saved_count': saved})

    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@login_required
@user_passes_test(is_admin)
def schedule_day(request):
    time_slots = ["8-10", "10-12", "11-1", "12-2", "1-3", "2-4"]

    # STEP 1: Get ?date=YYYY-MM-DD or fallback to today
    date_str = request.GET.get("date")
    try:
        selected_date = datetime.strptime(date_str, "%Y-%m-%d").date() if date_str else datetime.today().date()
    except ValueError:
        selected_date = datetime.today().date()

    # STEP 2: Convert date to day_of_week string (e.g., "monday")
    day_of_week = selected_date.strftime("%A").lower()

    # STEP 4: Get clients who have appointments on this date
    walk_clients = WalkAppointment.objects.filter(date=selected_date).values_list("client_id", flat=True)
    grooming_clients = GroomingAppointment.objects.filter(date=selected_date).values_list("client_id", flat=True)
    boarding_clients = BoardingAppointment.objects.filter(start_date__lte=selected_date, end_date__gte=selected_date).values_list("client_id", flat=True)
    overnight_clients = OvernightAppointment.objects.filter(date=selected_date).values_list("client_id", flat=True)
    misc_clients = MiscAppointment.objects.filter(date=selected_date).values_list("client_id", flat=True)

    scheduled_client_ids = set(walk_clients) | set(grooming_clients) | set(boarding_clients) | set(overnight_clients) | set(misc_clients)
    all_clients = Client.objects.filter(id__in=scheduled_client_ids)

    # STEP 5: Build dog list with assignments
    dog_list = []
    walk_appointments = WalkAppointment.objects.filter(date=selected_date)
    client_time_slot_map = {wa.client_id: wa.time_slot for wa in walk_appointments}

    for client in all_clients:
        walk_appt = walk_appointments.filter(client=client).first()
        if walk_appt is not None and hasattr(walk_appt, "walk_length"):
            print(f"{client.dog_name} walk_length: {walk_appt.walk_length} (type: {type(walk_appt.walk_length)})")
        else:
            print(f"{client.dog_name} has no walk_length (likely a grooming/boarding appt)")

        dog_list.append({
            'client': client,
            'time_slot': client_time_slot_map.get(client.id, "Unassigned"),
            'walk_length': walk_appt.walk_length if walk_appt else None,
        })

    # STEP 6: Load workers + flags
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

    # Optional: current worker
    current_worker = request.user

    # Get walk appointments for current worker on this day
    walks_today = WalkAppointment.objects.filter(
        date=selected_date,
        completed=False
    ).select_related("client")

    # Create a dictionary of optimized routes per time slot
    optimized_routes = {}

    for slot in time_slots:
        slot_walks = walks_today.filter(time_slot=slot, worker=current_worker)

        slot_walks = [
            walk for walk in slot_walks
            if walk.client.latitude and walk.client.longitude
        ]

        if slot_walks:
            stop_coords = [(w.client.latitude, w.client.longitude) for w in slot_walks]
            order = get_optimized_route(ROUTE_START_COORDS, stop_coords)
            ordered_walks = [slot_walks[i] for i in order]
            optimized_routes[slot] = ordered_walks

    worker_assignments = {}

    for appointment in walk_appointments:
        if appointment.worker:
            worker_id = str(appointment.worker.id)
            worker_assignments.setdefault(worker_id, []).append(appointment.client.id)

    return render(request, "worker/schedule_day.html", {
        'day_of_week': day_of_week,
        'selected_date': selected_date.strftime("%B %d, %Y"),
        'selected_date_iso': selected_date.strftime('%Y-%m-%d'),
        'workers': workers,
        'dogs': all_clients,
        'services': services,
        'dogs_met_by_worker_json': dogs_met_by_worker_json,
        'assignments': dog_list,
        'worker_assignments': json.dumps(worker_assignments),
        'current_worker_id': request.user.id,
        'optimized_routes': optimized_routes,
    })


# View to finalize the day for a worker by marking dogs as "met" and appointments as completed.
# Also handles recording start or end mileage for the day.
@login_required
def end_day_and_save_met(request, day_of_week):
    worker = request.user
    today = now().date()

    if request.method == 'POST':
        # Get list of dog IDs the worker marked as "met"
        selected_dog_ids = request.POST.getlist('met_dogs')

        # Map day_of_week string (e.g., "monday") to an actual date
        weekday_to_int = {
            "monday": 0, "tuesday": 1, "wednesday": 2,
            "thursday": 3, "friday": 4, "saturday": 5, "sunday": 6
        }
        target_weekday = weekday_to_int[day_of_week]
        days_ahead = (target_weekday - today.weekday()) % 7
        target_date = today + timedelta(days=days_ahead)

        # Pull all appointments assigned to this worker for the selected day
        walks = WalkAppointment.objects.filter(worker=worker, date=target_date)
        groomings = GroomingAppointment.objects.filter(worker=worker, date=target_date)
        boardings = BoardingAppointment.objects.filter(worker=worker, start_date__lte=target_date, end_date__gte=target_date)
        miscs = MiscAppointment.objects.filter(worker=worker, date=target_date)
        overnights = OvernightAppointment.objects.filter(worker=worker, date=target_date)

        # Collect all unique clients (dogs) from these appointments
        assigned_clients = set()
        for appt_list in [walks, groomings, boardings, miscs, overnights]:
            assigned_clients.update(appt.client for appt in appt_list)

        # Mark relationships and appointments for selected dogs
        for client in assigned_clients:
            if str(client.id) in selected_dog_ids:
                # Update worker-dog relationship to reflect they've met
                relationship, _ = WorkerDogRelationship.objects.get_or_create(worker=worker, dog=client)
                relationship.has_met = True
                relationship.save()

                # Mark all related appointments as completed
                WalkAppointment.objects.filter(client=client, worker=worker, date=target_date).update(completed=True)
                GroomingAppointment.objects.filter(client=client, worker=worker, date=target_date).update(completed=True)
                BoardingAppointment.objects.filter(client=client, worker=worker, start_date__lte=target_date, end_date__gte=target_date).update(completed=True)
                MiscAppointment.objects.filter(client=client, worker=worker, date=target_date).update(completed=True)
                OvernightAppointment.objects.filter(client=client, worker=worker, date=target_date).update(completed=True)

        # Handle optional mileage entry
        mileage = request.POST.get('mileage')
        entry_type = request.POST.get('entry_type')
        if mileage and entry_type in ['start', 'end']:
            # Create a new mileage record
            MileageEntry.objects.create(user=worker, mileage=mileage, entry_type=entry_type, date=today)
        elif 'mileage' in request.POST:
            # Show error if mileage or type was submitted but incomplete
            messages.error(request, "Mileage or entry type missing.")

    # Redirect back to the weekly calendar view regardless of outcome
    return redirect('worker:weekly_calendar')



# ========== Mileage Views ==========

@login_required
def start_day(request):
    today = now().date()
    if MileageEntry.objects.filter(user=request.user, date=today, entry_type="start").exists():
        messages.error(request, "You have already started your day.")
        return redirect('worker:weekly_calendar')
    if request.method == 'POST':
        mileage = request.POST.get('mileage')
        if mileage:
            MileageEntry.objects.create(user=request.user, mileage=mileage, entry_type="start")
            messages.success(request, "Start of day mileage recorded.")
            return redirect('worker:weekly_calendar')
    return render(request, 'worker/start_day.html')

@login_required
def end_day(request):
    today = now().date()
    if MileageEntry.objects.filter(user=request.user, date=today, entry_type="end").exists():
        messages.error(request, "You have already ended your day.")
        return redirect('worker:weekly_calendar')
    if request.method == 'POST':
        mileage = request.POST.get('mileage')
        if mileage:
            MileageEntry.objects.create(user=request.user, mileage=mileage, entry_type="end")
            messages.success(request, "End of day mileage recorded.")
            return redirect('worker:weekly_calendar')
    return render(request, 'worker/end_day.html')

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
            return redirect('worker:post_detail', post_id=post.id)
    else:
        form = CommentForm()

    return render(request, 'worker/post_detail.html', {'post': post, 'form': form})

@login_required
@user_passes_test(is_admin)
def create_post(request):
    if request.method == 'POST':
        form = PostForm(request.POST, request.FILES)
        if form.is_valid():
            post = form.save(commit=False)
            post.author = request.user
            post.save()
            return redirect('worker:home')
    else:
        form = PostForm()
    return render(request, 'worker/create_post.html', {'form': form})


@login_required
def edit_post(request, post_id):
    post = get_object_or_404(Post, id=post_id)
    if request.user != post.author:
        return HttpResponseForbidden("You are not allowed to edit this post.")

    if request.method == 'POST':
        form = PostForm(request.POST, request.FILES, instance=post)
        if form.is_valid():
            form.save()
            return redirect('worker:home')
    else:
        form = PostForm(instance=post)

    return render(request, 'worker/edit_post.html', {'form': form, 'post': post})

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
            return redirect('worker:home')
    else:
        form = CommentForm()
    return render(request, 'worker/add_comment.html', {'form': form, 'post': post})


# ========== Admin Panel ==========

@login_required
def decline_appointment(request, appointment_id):
    if request.user.is_staff:
        appointment = get_object_or_404(AppointmentRequest, id=appointment_id)
        appointment.approved = False
        appointment.save()
    return redirect('worker:appointment_inbox')

@login_required
@user_passes_test(lambda u: u.is_staff)
def send_alert(request):
    if request.method == "POST":
        form = ClientAlertForm(request.POST)
        if form.is_valid():
            alert = form.save()
            return redirect('worker:admin_panel')
    else:
        form = ClientAlertForm()
    return render(request, 'worker/send_alert.html', {'form': form})

@login_required
@user_passes_test(lambda u: u.is_staff)
def appointment_inbox(request):
    pending = AppointmentRequest.objects.filter(approved=None).order_by('date', 'time_slot')
    return render(request, "worker/appointment_inbox.html", {"appointments": pending})



@login_required
@user_passes_test(lambda u: u.is_staff)
@require_POST
def approve_appointment(request, appointment_id):
    action = request.POST.get("action")
    appt = get_object_or_404(AppointmentRequest, id=appointment_id)

    if action == "approve":
        appt.approved = True
        appt.save()

        service_type = appt.service_type.lower()

        if service_type == "walk":
            WalkAppointment.objects.create(
                client=appt.client,
                dog_name=appt.client.dog_name,
                date=appt.date,
                time_slot=appt.time_slot,
                walk_length=appt.walk_length,
                worker = request.user
            )

        elif service_type == "grooming":
            try:
                hour_str = appt.time_slot.split("-")[0]
                hour_int = int(hour_str)
                converted_time = time(hour_int, 0)

            except Exception:
                converted_time = time(10, 0)

            GroomingAppointment.objects.create(
                client=appt.client,
                dog_name=appt.client.dog_name,
                date=appt.date,
                time=converted_time,
                dog_size=appt.dog_size,
                is_doodle=appt.is_doodle,
                bath_blowdry = appt.bath_blowdry,
                haircut = appt.haircut,
                worker = request.user


            )


        elif service_type == "misc":
            MiscAppointment.objects.create(
                client=appt.client,
                dog_name=appt.client.dog_name,
                date=appt.date,
                time_slot=appt.time_slot,
                worker = request.user

            )

        elif service_type == "overnight":
            OvernightAppointment.objects.create(
                client=appt.client,
                date=appt.date,
                worker = request.user

            )

        elif service_type == "boarding":
            # Directly use start_date and end_date from AppointmentRequest
            start_date = appt.start_date or appt.date
            end_date = appt.end_date or start_date
            BoardingAppointment.objects.create(
                client=appt.client,
                dog_count=appt.client.num_dogs,
                start_date=start_date,
                end_date=end_date,
                dropoff_window=appt.drop_off_window,
                pickup_window=appt.pick_up_window,
                worker=request.user
            )



    elif action == "decline":
        appt.approved = False
        appt.save()

    return redirect('worker:appointment_inbox')


@staff_member_required
def admin_appointment_calendar(request):
    today = now().date()
    year, month = today.year, today.month

    first_day = date(year, month, 1)
    last_day = date(year, month, monthrange(year, month)[1])

    days, blank_days = build_month_calendar(year, month)
    appt_by_day = defaultdict(list)

    # 1. Approved Appointments
    for model in [WalkAppointment, GroomingAppointment, OvernightAppointment, MiscAppointment]:
        for appt in model.objects.filter(date__range=(first_day, last_day)):
            appt.approved = True
            appt_by_day[appt.date].append(appt)

    #1.5 BoardingAppointments span multiple days
    for boarding in BoardingAppointment.objects.filter(start_date__lte=last_day, end_date__gte=first_day):
        boarding.approved = True
        current = boarding.start_date
        while current <= boarding.end_date:
            appt_by_day[current].append(boarding)
            current += timedelta(days=1)

    # 2. Pending AppointmentRequests
    for appt in AppointmentRequest.objects.filter(date__range=(first_day, last_day), approved=None):
        appt.approved = False
        appt_by_day[appt.date].append(appt)

    today_str = today.strftime("%Y-%m-%d")
    return render(request, "worker/appointment_calendar.html", {
        "days": days,
        "blank_days": blank_days,
        "appt_by_day": appt_by_day,
        "month_name": calendar.month_name[month],
        "year": year,
        "today_str": today_str,
    })


@staff_member_required
def appointments_by_day(request, selected_date):
    try:
        day = datetime.strptime(selected_date, "%Y-%m-%d").date()
    except ValueError:
        return HttpResponseBadRequest("Invalid date format.")

    appointments = []

    # Approved appointment models
    for model in [WalkAppointment, GroomingAppointment, OvernightAppointment, MiscAppointment]:
        for appt in model.objects.filter(date=day):
            appt.service_name = appt.get_appointment_type()
            appt.approved = True
            appointments.append(appt)

    # Boarding spans multiple days
    for appt in BoardingAppointment.objects.filter(start_date__lte=day, end_date__gte=day):
        appt.service_name = appt.get_appointment_type()
        appt.approved = True
        appointments.append(appt)

    # Pending requests
    for appt in AppointmentRequest.objects.filter(date=day, approved=None):
        appt.service_name = appt.get_service_type_display()
        appt.approved = False
        appointments.append(appt)

    return render(request, "worker/appointments_by_day.html", {
        "appointments": appointments,
        "day": day
    })




@login_required
@user_passes_test(is_admin)
def add_worker(request):
    if request.method == 'POST':
        form = WorkerCreationForm(request.POST)
        if form.is_valid():
            worker = form.save(commit=False)
            worker.email = form.cleaned_data['email']
            worker.is_staff = form.cleaned_data.get('is_staff', False)
            worker.save()

            UserProfile.objects.update_or_create(
                user=worker,
                defaults={
                    'is_worker': True,
                    'phone_number': form.cleaned_data.get('phone_number')
                }
            )

            messages.success(request, f"Worker {worker.username} added.")
            return redirect('worker:manage_workers')
    else:
        form = WorkerCreationForm()

    return render(request, 'worker/add_worker.html', {'form': form})

@login_required
def review_uploaded_dog_forms(request):
    forms = SubmittedDogForm.objects.filter(status='pending').order_by('-submitted_at')
    return render(request, 'worker/review_uploaded_forms.html', {'forms': forms})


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
        client.users.add(user)
        client.save()

        client.save()
        messages.success(request, f"{client.dog_name or client.name} was assigned to {user.username}.")
        return redirect('worker:client_detail', client.id)

    return render(request, 'worker/assign_user_to_client.html', {'form': form})

@login_required
def approve_dog(request, form_id):
    form = get_object_or_404(SubmittedDogForm, id=form_id)
    form.status = 'approved'
    form.save()

    client = form.client
    client.dog_name = form.dog_name
    client.save()

    return redirect('worker:paperwork_inbox')


@login_required
def deny_dog(request, form_id):
    form = get_object_or_404(SubmittedDogForm, id=form_id)
    form.status = 'denied'
    form.save()
    return redirect('worker:paperwork_inbox')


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
        return redirect('worker:client_detail', client.id)

    return render(request, 'worker/assign_user_to_client.html', {'form': form})

@login_required
@user_passes_test(is_admin)
def delete_worker(request, user_id):
    user = get_object_or_404(User, id=user_id)
    if request.method == 'POST':
        user.delete()
        messages.success(request, f"Worker {user.username} deleted.")
    return redirect('worker:manage_workers')


@login_required
@user_passes_test(is_admin)
def admin_panel(request):
    users = User.objects.filter(userprofile__is_worker=True)
    mileage_reports = {}
    today = now().date()

    # Mileage reports: no change
    for user in users:
        start = MileageEntry.objects.filter(user=user, entry_type="start", date=today).first()
        end = MileageEntry.objects.filter(user=user, entry_type="end", date=today).first()
        total = max(0, end.mileage - start.mileage) if start and end else "N/A"

        mileage_reports[user.username] = {
            'start_mileage': start.mileage if start else "N/A",
            'end_mileage': end.mileage if end else "N/A",
            'total_miles': total
        }

    client_reports = []

    for user in users:
        total_clients = set()

        walks = WalkAppointment.objects.filter(worker=user, date=today).values_list('client_id', flat=True)
        groomings = GroomingAppointment.objects.filter(worker=user, date=today).values_list('client_id', flat=True)
        boardings = BoardingAppointment.objects.filter(worker=user, start_date__lte=today, end_date__gte=today).values_list('client_id', flat=True)
        miscs = MiscAppointment.objects.filter(worker=user, date=today).values_list('client_id', flat=True)
        overnights = OvernightAppointment.objects.filter(worker=user, date=today).values_list('client_id', flat=True)

        for ids in [walks, groomings, boardings, miscs, overnights]:
            total_clients.update(ids)

        client_reports.append({
            'username': user.username,
            'total_clients': len(total_clients)
        })

    return render(request, 'worker/admin_panel.html', {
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
            return redirect('worker:manage_workers')

    return render(request, 'worker/manage_workers.html', {
        'workers': workers,
        'form': WorkerCreationForm()
    })

@login_required
@user_passes_test(is_admin)
def manage_clients(request):
    clients = Client.objects.prefetch_related('users')
    users = User.objects.all()

    if request.method == 'POST':
        if 'delete_client_id' in request.POST:
            client_id = request.POST['delete_client_id']
            Client.objects.filter(id=client_id).delete()
            messages.success(request, "Client deleted successfully.")
            return redirect('worker:manage_clients')

    client_data = []
    for client in clients:
        users = client.users.all()
        if users:
            earliest_joined = min([u.date_joined for u in users])
            joined_display = earliest_joined.strftime("%b %d, %Y")
        else:
            joined_display = "—"

        client_data.append({
            'client': client,
            'joined': joined_display,
        })

    return render(request, 'worker/manage_clients.html', {
        'clients': clients,
        'users': users,
        'form': UserCreationForm(),
        'client_data': client_data,

    })

@login_required
@user_passes_test(lambda u: u.is_staff)
def admin_history(request):
    users = User.objects.filter(userprofile__is_worker=True)
    today = now().date()
    two_weeks_ago = today - timedelta(days=13)

    history_data = []

    for user in users:
        # Mileage
        mileage_entries = MileageEntry.objects.filter(user=user, date__range=(two_weeks_ago, today))
        start_mileages = mileage_entries.filter(entry_type='start').aggregate(total=Count('id'))['total'] or 0
        end_mileages = mileage_entries.filter(entry_type='end').aggregate(total=Count('id'))['total'] or 0

        total_miles = 0
        for day in range(14):
            date = today - timedelta(days=day)
            start = mileage_entries.filter(date=date, entry_type='start').first()
            end = mileage_entries.filter(date=date, entry_type='end').first()
            if start and end:
                total_miles += max(0, float(end.mileage) - float(start.mileage))

        # Appointments
        total_services = (
            WalkAppointment.objects.filter(worker=user, completed=True, date__range=(two_weeks_ago, today)).count() +
            GroomingAppointment.objects.filter(worker=user, completed=True, date__range=(two_weeks_ago, today)).count() +
            BoardingAppointment.objects.filter(worker=user, completed=True, start_date__lte=today, end_date__gte=two_weeks_ago).count() +
            MiscAppointment.objects.filter(worker=user, completed=True, date__range=(two_weeks_ago, today)).count() +
            OvernightAppointment.objects.filter(worker=user, completed=True, date__range=(two_weeks_ago, today)).count()
        )

        history_data.append({
            'user': user,
            'mileage': round(total_miles, 1),
            'services': total_services
        })

    return render(request, 'worker/admin_history.html', {
        'history_data': history_data
    })

@login_required
@user_passes_test(lambda u: u.is_staff)
def admin_worker_history(request, worker_id):
    from django.shortcuts import get_object_or_404
    worker = get_object_or_404(User, id=worker_id)
    today = now().date()
    two_weeks_ago = today - timedelta(days=13)

    date_range = [today - timedelta(days=i) for i in range(14)]

    daily_appointments = []

    for date in date_range:
        walks = WalkAppointment.objects.filter(worker=worker, completed=True, date=date)
        grooming = GroomingAppointment.objects.filter(worker=worker, completed=True, date=date)
        boarding = BoardingAppointment.objects.filter(
            worker=worker,
            completed=True,
            start_date__lte=date,
            end_date__gte=date
        )
        misc = MiscAppointment.objects.filter(worker=worker, completed=True, date=date)
        overnights = OvernightAppointment.objects.filter(worker=worker, completed=True, date=date)

        all_appts = list(walks) + list(grooming) + list(boarding) + list(misc) + list(overnights)

        # 👉 FIX: Add formatted_time_slot BEFORE appending to daily_appointments
        for appt in all_appts:
            if hasattr(appt, 'time_slot') and appt.time_slot:
                appt.formatted_time_slot = format_time_slot(appt.time_slot)
            else:
                appt.formatted_time_slot = None

        daily_appointments.append({
            'date': date,
            'appointments': all_appts
        })

    return render(request, 'worker/admin_worker_history.html', {
        'worker': worker,
        'daily_appointments': daily_appointments
    })


@login_required
@user_passes_test(is_admin)
def add_client_user(request):
    generated_password = None

    if request.method == 'POST':
        form = ClientUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)

            password = form.cleaned_data.get("password1")
            if not password:
                generated_password = ''.join(secrets.choice(string.ascii_letters + string.digits) for _ in range(12))
                user.set_password(generated_password)
            else:
                generated_password = password
                user.set_password(password)

            user.email = ''
            user.save()

            UserProfile.objects.update_or_create(
                user=user,
                defaults={
                    'is_client': True,
                    'must_change_password': True
                }
            )

            messages.success(request, f"Client account for {user.username} created.")
            return redirect('worker:admin_panel')
    else:
        generated_password = ''.join(secrets.choice(string.ascii_letters + string.digits) for _ in range(12))
        form = ClientUserCreationForm(initial={
            'password1': generated_password,
            'password2': generated_password
        })

    return render(request, 'worker/add_client_user.html', {
        'form': form,
        'generated_password': generated_password
    })


# ========== Invoices ==========


def generate_invoice_line_items(invoice):
    client = invoice.client

    def line_item_exists(description, service_date, service_time=None):
        filters = {
            'description': description,
            'service_date': service_date,
        }
        if service_time is not None:
            filters['service_time'] = service_time
        return invoice.line_items.filter(**filters).exists()

    walk_appts = WalkAppointment.objects.filter(client=client, completed=True, billed=False)
    grooming_appts = GroomingAppointment.objects.filter(client=client, billed=False)
    boarding_appts = BoardingAppointment.objects.filter(client=client, completed=True)
    overnight_appts = OvernightAppointment.objects.filter(client=client, completed=True)
    misc_appts = MiscAppointment.objects.filter(client=client, completed=True)

    if not invoice.is_sent:
        for a in walk_appts:
            description = 'Dog Walk'
            if not a.billed and not line_item_exists(description, a.date, a.time_slot):
                InvoiceLineItem.objects.create(
                    invoice=invoice,
                    description=description,
                    service_date=a.date,
                    service_time=a.time_slot,
                    amount=a.get_price()
                )
                a.billed = True
                a.save()

        for a in grooming_appts:
            description_parts = []
            if a.bath_blowdry:
                description_parts.append("Bath & Blowdry")
            if a.haircut:
                description_parts.append("Haircut" + (" (Doodle)" if a.is_doodle else ""))
            service_description = " + ".join(description_parts) if description_parts else "Grooming"
            description = f'Grooming ({service_description})'

            if not a.billed and not line_item_exists(description, a.date, getattr(a, 'time', None)):
                InvoiceLineItem.objects.create(
                    invoice=invoice,
                    description=description,
                    service_date=a.date,
                    amount=Decimal('0.00')
                )
                a.billed = True
                a.save()

        for b in boarding_appts:
            description = 'Boarding'
            if not b.billed and not line_item_exists(description, b.start_date):
                InvoiceLineItem.objects.create(
                    invoice=invoice,
                    description=description,
                    service_date=b.start_date,
                    amount=b.get_price()
                )
                b.billed = True
                b.save()

        for o in overnight_appts:
            description = 'Overnight Stay'
            if not line_item_exists(description, o.date):
                InvoiceLineItem.objects.create(
                    invoice=invoice,
                    description=description,
                    service_date=o.date,
                    amount=o.get_price()
                )
                o.billed = True
                o.save()

        for misc in misc_appts:
            description = misc.get_appointment_type()
            if misc.misc_type == "field_trip":
                description += f" ({misc.duration_hours} hr)"
            elif misc.misc_type == "yard_cleanup":
                description += f" for {misc.dog_count} dog(s)"
            elif misc.misc_type == "nail_trim":
                description += f" ({misc.dog_count} dog{'s' if misc.dog_count > 1 else ''})"

            if not line_item_exists(description, misc.date, getattr(misc, 'time_slot', None)):
                InvoiceLineItem.objects.create(
                    invoice=invoice,
                    description=description,
                    service_date=misc.date,
                    amount=misc.get_price()
                )
                misc.billed = True
                misc.save()

    invoice.total_amount = sum(item.amount for item in invoice.line_items.all())
    invoice.save()



@login_required
@user_passes_test(is_admin)
@require_POST
def delete_invoice_line_item(request, line_item_id):
    item = get_object_or_404(InvoiceLineItem, id=line_item_id)

    item.delete()
    transaction.commit()  # Force commit immediately

    return JsonResponse({"status": "deleted"})


@login_required
@user_passes_test(is_admin)
@require_POST
def mark_invoice_paid(request, invoice_id):
    invoice = get_object_or_404(Invoice, id=invoice_id)
    invoice.is_paid = True
    invoice.save()
    return redirect('worker:client_invoice_detail', client_id=invoice.client.id)

@login_required
@user_passes_test(is_admin)
def client_invoice_detail(request, client_id):
    client = get_object_or_404(Client, id=client_id)
    invoice = Invoice.objects.filter(client=client).order_by('-created_at').first()

    if not invoice:
        invoice = Invoice.objects.create(client=client)

    def line_item_exists(invoice, description, service_date, service_time=None):
        filters = {
            'description': description,
            'service_date': service_date,
        }
        if service_time is not None:
            filters['service_time'] = service_time

        return invoice.line_items.filter(**filters).exists()



    generate_invoice_line_items(invoice)

    invoice.total_amount = sum(item.amount for item in invoice.line_items.all())
    invoice.save()

    InvoiceLineFormSet = modelformset_factory(
        InvoiceLineItem,
        fields=('amount',),
        extra=0,
        can_delete=True
    )

    if request.method == 'POST':
        formset = InvoiceLineFormSet(request.POST, queryset=invoice.line_items.all())
        if formset.is_valid():
            instances = formset.save(commit=False)

            # Delete any items marked for deletion
            for obj in formset.deleted_objects:
                obj.delete()

            # Save any changed amounts
            for instance in instances:
                instance.save()

            # Recalculate total after deletions
            invoice.total_amount = sum(item.amount for item in invoice.line_items.all())
            invoice.save()

            if request.headers.get("x-requested-with") == "XMLHttpRequest":
                return JsonResponse({
                    "status": "saved",
                    "total": f"{invoice.total_amount:.2f}"
                })

            messages.success(request, "Invoice updated successfully.")
            return redirect('worker:client_invoice_detail', client_id=client_id)
        else:
            if request.headers.get("x-requested-with") == "XMLHttpRequest":
                return JsonResponse({"status": "error", "errors": formset.errors}, status=400)

    else:
        formset = InvoiceLineFormSet(queryset=invoice.line_items.all())

    return render(request, 'worker/client_invoice_detail.html', {
        'client': client,
        'invoice': invoice,
        'formset': formset,
    })

from django.utils import timezone

@staff_member_required
def send_all_invoices(request):
    unsent = Invoice.objects.filter(is_paid=False, is_sent=False)
    updated_count = 0
    for inv in unsent:
        inv.is_sent = True
        inv.sent_at = timezone.now()
        inv.save(update_fields=["is_sent", "sent_at"])
        updated_count += 1

    messages.success(request, f"{updated_count} invoices marked as sent.")
    return redirect('worker:invoice_summary')


@staff_member_required
def send_single_invoice(request, invoice_id):
    invoice = get_object_or_404(Invoice, id=invoice_id)

    if not invoice.is_sent:
        invoice.is_sent = True
        invoice.sent_at = timezone.now()
        invoice.save(update_fields=["is_sent", "sent_at"])
        messages.success(request, f"Invoice for {invoice.client.name} has been marked as sent.")
    else:
        messages.info(request, f"Invoice for {invoice.client.name} was already marked as sent.")

    return redirect('worker:client_invoice_detail', client_id=invoice.client.id)




@login_required
def invoice_summary(request):
    clients = Client.objects.prefetch_related('users')
    invoice_totals = []

    for client in clients:
        invoice = Invoice.objects.filter(client=client, is_paid=False).order_by('-created_at').first()

        if not invoice:
            invoice = Invoice.objects.create(client=client)

        generate_invoice_line_items(invoice)

        usernames = ", ".join([u.username for u in client.users.all()]) or None
        has_blank_pricing = any(item.amount == Decimal('0.00') for item in invoice.line_items.all()) if invoice else False

        invoice_totals.append({
            'client': client,
            'total': invoice.total_amount,
            'username': usernames,
            'has_blank_pricing': has_blank_pricing,
        })

    return render(request, 'worker/invoice_summary.html', {
        'invoice_totals': invoice_totals
    })