from django import template
from datetime import datetime


register = template.Library()



@register.filter
def display_appointment_time(value):
    if not value:
        return "—"
    value = str(value).strip()

    if "-" in value:
        return time_slot_display(value)


    for time_format in ("%H:%M:%S", "%H:%M"):
        try:
            t = datetime.strptime(value, time_format).time()
            hour = t.hour % 12 or 12
            minute = t.minute
            suffix = "AM" if t.hour < 12 else "PM"
            return f"{hour}:{minute:02d} {suffix}"
        except ValueError:
            continue

    return value


# Filter 1: Get dictionary item
@register.filter
def get_item(dictionary, key):
    return dictionary.get(key, [])

# Filter 2: Format time slot (e.g., "12-2" → "12:00PM – 2:00PM")
@register.filter
def time_slot_display(value):
    try:
        start, end = map(int, value.split("-"))

        def fmt(hour):
            # Assume all times are PM (12–23) unless explicitly 8, 10, or 11 (morning)
            if hour in [8, 10, 11]:
                suffix = "AM"
                display_hour = hour
            else:
                suffix = "PM"
                display_hour = hour if hour <= 12 else hour % 12
            return f"{display_hour}:00 {suffix}"

        return f"{fmt(start)} – {fmt(end)}"
    except:
        return value or ""


# Filter 3: Duration in minutes
@register.filter
def duration_minutes(value):
    if value:
        total_minutes = round(value.total_seconds() / 60)
        return f"{total_minutes:.0f} Minutes"
    return ""
