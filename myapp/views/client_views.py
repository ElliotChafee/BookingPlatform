# ===== Standard Library =====
from calendar import month_name, monthrange
from collections import defaultdict
from datetime import date, datetime, timedelta, time
import calendar



# ===== Django =====
from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth import login
from django.http import JsonResponse, HttpResponseForbidden
from django.shortcuts import render, redirect, get_object_or_404
from django.utils.timezone import localdate, now
from django.db.models import Q


# ===== MyApp Models =====
from myapp.models import (
    Client, WalkAppointment, GroomingAppointment, MiscAppointment,
    BoardingAppointment, OvernightAppointment, AppointmentRequest, SubmittedDogForm,
    ClientAlert, Invoice
)

# ===== MyApp Forms =====
from myapp.forms import SubmittedDogFormUploadForm
from myapp.forms import ForcedPasswordResetForm


# ===== MyApp Utilities =====
from myapp.decorators import client_approved_required, is_client
from myapp.utils.utils import build_month_calendar, is_even_weekend, build_time_slots, format_hour, format_time_slot
from myapp.utils.google_docs import get_google_doc_content



# ========== 1. Client Dashboard & Profile ==========

from django.utils import timezone

@login_required
def client_dashboard(request):
    user = request.user

    # Resolve the linked client (if any)
    client = Client.objects.filter(users=user).first()

    # Determine if the weekend booking warning should show (Fri–Sun)
    today = date.today()
    is_warning_day = today.weekday() in [4, 5, 6]

    # Alerts: just show the latest 5
    alerts = ClientAlert.objects.order_by('-created_at')[:5]

    unpaid_invoice = None
    latest_invoice = None
    show_invoice_prompt = False

    # Flags for banners
    is_invoice_late = False
    late_banner_text = None
    detail_banner_text = None

    if client:
        unpaid_invoice = (
            Invoice.objects
            .filter(client=client, is_paid=False, is_sent=True)
            .order_by('-created_at')
            .first()
        )

        latest_invoice = (
            Invoice.objects
            .filter(client=client)
            .order_by('-created_at')
            .first()
        )
        show_invoice_prompt = bool(latest_invoice and not latest_invoice.is_paid)

        if unpaid_invoice:
            # Dashboard banner only if late
            if unpaid_invoice.days_late(today=timezone.localdate()) > 0:
                is_invoice_late = True
                late_banner_text = (
                    f"Invoice is late. A late fee of ${unpaid_invoice.late_fee_amount:.2f} "
                    f"per day is being applied."
                )

            # Detail page banner always when sent & unpaid
            deadline = unpaid_invoice.late_fee_deadline_date
            if deadline:
                detail_banner_text = (
                    f"You have until {deadline.strftime('%B %e, %Y').replace('  ', ' ')} "
                    f"to submit payment before a late fee of "
                    f"${unpaid_invoice.late_fee_amount:.2f} per day is applied."
                )

    weekdays = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]

    return render(request, 'client/dashboard.html', {
        'alerts': alerts,
        'is_warning_day': is_warning_day,
        'countdown_days': (6 - today.weekday()),
        'weekdays': weekdays,
        'unpaid_invoice': unpaid_invoice,
        'show_invoice_prompt': show_invoice_prompt,
        'latest_invoice': latest_invoice,
        'client': client,
        'is_invoice_late': is_invoice_late,
        'late_banner_text': late_banner_text,
        'detail_banner_text': detail_banner_text,
    })



@login_required
@client_approved_required()
def my_dog(request):
    if not request.user.userprofile.is_client:
        return redirect('worker:admin_panel')

    client_profile = Client.objects.filter(users=request.user).first()
    google_instructions = None
    google_image = None

    if client_profile and client_profile.google_doc_id:
        doc_data = get_google_doc_content(client_profile.google_doc_id)
        google_instructions = doc_data.get("text")
        google_image = doc_data.get("image_url")

    return render(request, 'client/my_dog_profile.html', {
        'dog': client_profile,
        'google_instructions': google_instructions,
        'google_image': google_image,
    })

# ========== 2. Dog Form Upload ==========

@login_required
def upload_dog_form(request):
    print("🐶 upload_dog_form view called")

    if not request.user.userprofile.is_client:
        return redirect('client:client_dashboard')

    # Get or create a minimal placeholder Client object
    client = Client.objects.filter(users=request.user).first()
    if not client:
        print("🧩 Creating placeholder client")
        client = Client.objects.create(
            name=request.user.get_full_name() or request.user.username,
            dog_name=None,
        )
        client.users.add(request.user)

    # Block re-submission only if it's a GET and last form wasn't denied
    existing_form = SubmittedDogForm.objects.filter(client=client).order_by('-submitted_at').first()
    if request.method == "GET" and existing_form and existing_form.status != "denied":
        return render(request, 'client/dog_form_already_submitted.html', {
            'form': existing_form,
        })

    form = SubmittedDogFormUploadForm(request.POST or None, request.FILES or None)

    if form.is_valid():
        dog_form = form.save(commit=False)
        dog_form.client = client
        dog_form.status = "pending"
        dog_form.save()
        print("Saved form:", dog_form)
        messages.success(request, "Form submitted successfully!")
        return redirect('client:client_dashboard')
    else:
        print("Form is not valid")
        print("Errors:", form.errors)

    return render(request, 'client/upload_dog_form.html', {'form': form})

# ========== 3. Service Selection ==========

@login_required
def select_service(request):
    client = Client.objects.filter(users=request.user).first()
    if not client or not client.google_doc_id:
        return render(request, "client/no_dog_assigned.html")

    try:
        client = Client.objects.filter(users=request.user).first()
        services = [
            {"slug": "walk", "name": "Walk", "icon": "🐾"},
            {"slug": "grooming", "name": "Grooming", "icon": "✂️"},
            {"slug": "boarding", "name": "Boarding", "icon": "🏠"},
            {"slug": "other", "name": "Other", "icon": "📋"},
        ]
        return render(request, "client/select_service.html", {"services": services})
    except AttributeError:
        return render(request, "client/no_dog_assigned.html")

@login_required
@user_passes_test(is_client)
def choose_other_service(request):
    if request.method == "POST":
        selected = request.POST.get("other_service")
        if selected:
            return redirect('client:service_calendar', service_type=selected.lower().replace(" ", "-"))
    return render(request, 'client/choose_other_service.html')

# ========== 4. Service Booking ==========

@login_required
def client_schedule(request):
    client = Client.objects.filter(users=request.user).first()
    if not client or not client.google_doc_id:
        return render(request, "client/no_dog_assigned.html")

    today = date.today()
    year = today.year
    month = today.month

    first_day = date(year, month, 1)
    last_day = date(year, month, monthrange(year, month)[1])

    days, blank_days = build_month_calendar(year, month)

    all_days = []
    current = first_day
    while current <= last_day:
        all_days.append(current)
        current += timedelta(days=1)

    appt_by_day = {}

    # 1️⃣ Regular AppointmentRequests (excluding approved boarding which will be handled below)
    appointments = AppointmentRequest.objects.filter(
        client=client,
        date__range=(first_day, last_day),
    )

    for appt in appointments:
        if appt.service_type == "boarding":
            # Expand pending boarding AppointmentRequest across multiple days
            current_date = appt.start_date or appt.date
            end_date = appt.end_date or current_date

            while current_date <= end_date:
                if current_date == (appt.start_date or appt.date):
                    label = f"Boarding (Drop-off: {format_time_slot(appt.drop_off_window)})"
                elif current_date == (appt.end_date or current_date):
                    label = f"Boarding (Pick-up: {format_time_slot(appt.pick_up_window)})"
                else:
                    label = "Boarding"

                day_appt = {
                    'approved': appt.approved,
                    'service_type': 'Boarding',
                    'label': label,
                }
                appt_by_day.setdefault(current_date, []).append(day_appt)
                current_date += timedelta(days=1)
        else:
            # Non-boarding requests (walk, grooming, misc)
            appt_by_day.setdefault(appt.date, []).append(appt)

    # 2️⃣ GroomingAppointments
    grooming_appointments = GroomingAppointment.objects.filter(
        client=client, date__range=(first_day, last_day)
    )
    for g in grooming_appointments:
        g.approved = True
        g.service_type = "Grooming"
        g.time_slot = g.time.strftime("%I:%M %p").lstrip("0")
        appt_by_day.setdefault(g.date, []).append(g)

    # 3️⃣ Approved BoardingAppointments spanning multiple days
    boarding_appointments = BoardingAppointment.objects.filter(
        client=client, start_date__lte=last_day, end_date__gte=first_day
    )

    for boarding in boarding_appointments:
        current_date = boarding.start_date
        while current_date <= boarding.end_date:
            if current_date == boarding.start_date:
                label = f"Boarding (Drop-off: {boarding.dropoff_window})"
            elif current_date == boarding.end_date:
                label = f"Boarding (Pick-up: {boarding.pickup_window})"
            else:
                label = "Boarding"

            day_appt = {
                'approved': True,
                'service_type': 'Boarding',
                'label': label,
            }
            appt_by_day.setdefault(current_date, []).append(day_appt)
            current_date += timedelta(days=1)

    return render(request, "client/schedule.html", {
        "blank_days": blank_days,
        "days": all_days,
        "appt_by_day": appt_by_day,
        "month_name": today.strftime("%B"),
        "year": year,
    })

@login_required
def overnight_booking_view(request):
    today = now().date()
    year = int(request.GET.get("year", today.year))
    month = int(request.GET.get("month", today.month))

    days, blank_days = build_month_calendar(year, month)

    calendar_today = localdate()
    calendar_days = []
    for d in days:
        is_future = d >= calendar_today
        calendar_days.append({
            "date": d,
            "enabled": is_future,
        })

    if request.method == "POST":
        date_str = request.POST.get("start_date")
        if date_str:
            start_date = datetime.strptime(date_str, "%Y-%m-%d")

            if start_date.date() < localdate():
                messages.error(request, "You cannot book overnight for a past date.")
                return redirect("client:client_dashboard")

            start_dt = start_date.replace(hour=20, minute=0)
            end_dt = start_dt + timedelta(hours=12)
            client = Client.objects.filter(users=request.user).first()
            if not client:
                return render(request, "client/no_dog_assigned.html")

            AppointmentRequest.objects.create(
                client=client,
                service_type="overnight",
                date=start_dt,
                time_slot="8PM–8AM"
            )

            messages.success(request, f"Overnight booked for {start_date.strftime('%B %d')}!")
            return redirect("client:client_dashboard")

    return render(request, "client/overnight_date_picker.html", {
        "month": month,
        "year": year,
        "month_name": month_name[month],
        "days": days,
        "calendar_days": calendar_days,
        "blank_days": blank_days,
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
    blank_days = (first_day_of_week + 1) % 7  # Sunday=0

    days = [date(year, month, day) for day in range(1, days_in_month + 1)]

    today = localdate()
    calendar_days = []
    for d in days:
        is_future = d >= today
        calendar_days.append({
            "date": d,
            "enabled": is_future,
        })

    return render(request, "client/service_calendar.html", {
        "service_type": service_type,
        "month": month,
        "year": year,
        "month_name": month_name[month],
        "days": days,
        "calendar_days": calendar_days,
        "blank_days": range(blank_days),
    })

@login_required
def select_boarding_dates(request):
    today = localdate()
    year = today.year
    month = today.month
    days, blank_days = build_month_calendar(year, month)

    today = localdate()
    calendar_days = []
    for d in days:
        is_future = d >= today
        calendar_days.append({
            "date": d,
            "enabled": is_future,
        })



    if request.method == "POST":
        selected_dates = request.POST.getlist("selected_dates")
        if not selected_dates:
            messages.error(request, "Please select at least one day.")
            return redirect("client:select_boarding_dates")

        start_date = selected_dates[0]
        end_date = selected_dates[-1]
        return redirect(f"/client/boarding/times/?start={start_date}&end={end_date}")


    return render(request, "client/boarding_calendar.html", {
        "days": days,
        "blank_days": blank_days,
        "month_name": calendar.month_name[month],
        "calendar_days": calendar_days,
        "year": year
    })



@login_required
def boarding_time_selection(request):
    client = Client.objects.filter(users=request.user).first()
    if not client:
        return redirect("client:client_dashboard")

    start_date_str = request.GET.get("start")
    end_date_str = request.GET.get("end")

    if not start_date_str or not end_date_str:
        messages.error(request, "Invalid boarding range.")
        return redirect("client:select_boarding_dates")

    start_date = datetime.strptime(start_date_str, "%Y-%m-%d").date()
    end_date = datetime.strptime(end_date_str, "%Y-%m-%d").date()

    if start_date < localdate() or end_date < localdate():
        messages.error(request, "You cannot book boarding for past dates.")
        return redirect("client:select_boarding_dates")

    if request.method == "POST":
        dropoff = request.POST.get("dropoff_time")
        pickup = request.POST.get("pickup_time")

        if not dropoff or not pickup:
            messages.error(request, "Please choose both drop-off and pick-up times.")
            return redirect(request.path)

        AppointmentRequest.objects.create(
            client=client,
            service_type="boarding",
            date=start_date,
            start_date=start_date,
            end_date=end_date,
            drop_off_window=dropoff,
            pick_up_window=pickup,
            time_slot=f"{dropoff}→{pickup}",
        )

        return redirect("client:client_dashboard")

    return render(request, "client/boarding_times.html", {
        "start_date": start_date,
        "end_date": end_date
    })


@login_required
def schedule_grooming_time(request, date):
    client = Client.objects.filter(users=request.user).first()

    if not client:
        return redirect('client:client_dashboard')

    selected_date = datetime.strptime(date, "%Y-%m-%d").date()
    dog_size = request.POST.get("dog_size")
    is_doodle = request.POST.get("is_doodle") == "true"
    bath_blowdry = request.POST.get("bath_blowdry") == "true"
    haircut = request.POST.get("haircut") == "true"

    if request.method == "POST":
        time_str = request.POST.get("confirmed_slot")  # updated field name

        try:
            selected_time = datetime.strptime(time_str, "%H:%M").time()
        except ValueError:
            return JsonResponse({"error": "Invalid time format."}, status=400)

        # Enforce 10:00 AM – 2:30 PM strictly
        if not (time(10, 0) <= selected_time <= time(14, 30)):
            return JsonResponse({"error": "Time must be between 10:00 AM and 2:30 PM."}, status=400)

        if not time_str:
            return JsonResponse({"error": "No time selected"}, status=400)

        AppointmentRequest.objects.create(
            client=client,
            service_type="grooming",
            date=selected_date,
            time_slot=time_str,
            dog_size=dog_size,
            is_doodle=is_doodle,
            bath_blowdry = bath_blowdry,
            haircut = haircut
        )

        return JsonResponse({"status": "ok"})  # so fetch() can redirect

    return render(request, "client/grooming_time.html", {
        "date": selected_date
    })



@login_required
def schedule_grooming(request):
    today = localdate()
    year, month = today.year, today.month
    first_day = date(year, month, 1)

    days, blank_days = build_month_calendar(year, month)


    # Determine first/third weekend logic
    def is_available_weekend(d):
        if d.weekday() not in [5, 6]:  # not Saturday or Sunday
            return True
        week_number = (d.day - 1) // 7 + 1
        return week_number in [1, 3]

    calendar_days = []
    for d in days:
        is_future = d >= today
        is_weekday = d.weekday() < 5
        is_valid_weekend = is_available_weekend(d)
        enabled = is_future and (is_weekday or is_valid_weekend)
        calendar_days.append({
            "date": d,
            "enabled": enabled
        })

    blank_days = (first_day.weekday() + 1) % 7  # align calendar to Sunday start

    return render(request, "client/grooming_calendar.html", {
        "calendar_days": calendar_days,
        "blank_days": range(blank_days),
        "month_name": calendar.month_name[month],
        "year": year
    })



@login_required
def schedule_time_slots(request, service_type, date):
    if not request.user.userprofile.is_client:
        return redirect('client:client_dashboard')

    time_slots = build_time_slots()

    selected_date = datetime.strptime(date, "%Y-%m-%d").date()

    if selected_date < localdate():
        messages.error(request, "You cannot book for a past date.")
        return redirect('client:client_dashboard')

    if request.method == "POST":
        client = Client.objects.filter(users=request.user).first()
        if not client:
            return render(request, "client/no_dog_assigned.html")

        slot = request.POST.get("confirmed_slot")

        existing = AppointmentRequest.objects.filter(
            client=client, service_type=service_type, date=selected_date, time_slot=slot, approved=None
        ).first()

        if not existing:
            kwargs = {
                "client": client,
                "service_type": service_type,
                "date": selected_date,
                "time_slot": slot,
            }

            if service_type == "walk":
                walk_length_str = request.POST.get("walk_length")
                if walk_length_str:
                    try:
                        hours, minutes, seconds = map(int, walk_length_str.split(":"))
                        kwargs["walk_length"] = timedelta(hours=hours, minutes=minutes, seconds=seconds)
                    except:
                        messages.error(request, "Invalid walk length format.")
                        return redirect("client:client_dashboard")

            AppointmentRequest.objects.create(**kwargs)
            messages.success(request, "Appointment request submitted!")
        else:
            messages.warning(request, "You already requested this slot.")

        return redirect('client:client_dashboard')

    return render(request, "client/time_slots.html", {
        "service_type": service_type,
        "date": selected_date,
        "time_slots": time_slots,
    })



@login_required
def confirm_service(request):
    if request.method == "POST":
        service_type = request.POST.get("service_type")
        date_str = request.POST.get("date")

        if not request.user.userprofile.is_client:
            return redirect("client:client_dashboard")

        try:
            client = Client.objects.filter(users=request.user).first()
            if not client:
                return render(request, "client/no_dog_assigned.html")

            selected_date = datetime.strptime(date_str, "%Y-%m-%d").date()

            if selected_date < localdate():
                messages.error(request, "You cannot book for a past date.")
                return redirect("client:select_service")

            if service_type == "overnight":
                start_time = datetime.combine(selected_date, datetime.min.time()).replace(hour=20)
                end_time = start_time + timedelta(hours=12)
                time_slot = "8PM–8AM"
            else:
                time_slot = None
                start_time = selected_date

            AppointmentRequest.objects.create(
                client=client,
                service_type=service_type,
                date=start_time,
                time_slot=time_slot,
            )

            messages.success(request, f"{service_type.title()} scheduled for {selected_date.strftime('%b %d')}!")
            return redirect("client:client_dashboard")

        except Exception as e:
            messages.error(request, f"Error scheduling appointment: {e}")
            return redirect("client:select_service")


# ========== 5. Invoice Views ==========
def client_invoice_detail(request):
    client = get_object_or_404(Client, users=request.user)
    invoice = Invoice.objects.filter(client=client).order_by('-created_at').first()

    invoice.total_amount = sum(item.amount for item in invoice.line_items.all())
    invoice.save()

    if not invoice:
        return render(request, "client/client_view_detailed_invoice.html", {
            "invoice": None,
            "line_items": [],
        })

    return render(request, "client/client_view_detailed_invoice.html", {
        "invoice": invoice,
        "line_items": invoice.line_items.all(),
    })


# ========== 6. Password Management ==========

@login_required
def force_password_reset(request):
    profile = request.user.userprofile

    # Don't let users who already changed their password access this
    if not profile.must_change_password:
        if profile.is_client:
            return redirect('client:client_dashboard')
        else:
            return redirect('worker:home')

    if request.method == "POST":
        form = ForcedPasswordResetForm(request.POST)
        if form.is_valid():
            new_password = form.cleaned_data["new_password"]
            user = request.user
            user.set_password(new_password)
            user.save()

            # Clear the must_change_password flag
            profile.must_change_password = False
            profile.save()

            # Log the user back in
            login(request, user)

            # Redirect to correct home
            if profile.is_client:
                return redirect('client:client_dashboard')
            else:
                return redirect('worker:home')
    else:
        form = ForcedPasswordResetForm()

    return render(request, "client/force_password_reset.html", {"form": form})
