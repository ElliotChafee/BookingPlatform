from datetime import date

from calendar import monthrange
from datetime import date, timedelta


def build_month_calendar(year, month):
    """
    Builds a list of dates for the given month and calculates padding for Sunday-start calendars.

    Returns:
        days (list): List of datetime.date objects for each day in the month.
        blank_days (range): Number of leading blank days to align the calendar to Sunday.
    """
    first_day = date(year, month, 1)
    _, num_days = monthrange(year, month)
    days = [first_day + timedelta(days=i) for i in range(num_days)]

    # Correct weekday where Sunday = 0, Monday = 1, ..., Saturday = 6
    weekday = first_day.weekday()  # Monday=0, Sunday=6
    blank_days = (weekday + 1) % 7  # Shift so Sunday = 0

    return days, range(blank_days)



def is_even_weekend(d: date) -> bool:
    return d.weekday() >= 5 and d.isocalendar()[1] % 2 == 0

def format_time_slot(slot):
    try:
        start_str, end_str = slot.split('-')
        start_hour = int(start_str)
        end_hour = int(end_str)

        # Apply PM shift for common afternoon times
        if 1 <= start_hour <= 7:
            start_hour += 12
        if 1 <= end_hour <= 7:
            end_hour += 12

        def format_hour(hour):
            suffix = 'AM' if hour < 12 or hour == 24 else 'PM'
            display_hour = hour % 12
            display_hour = 12 if display_hour == 0 else display_hour
            return f"{display_hour}:00{suffix}"

        return f"{format_hour(start_hour)} – {format_hour(end_hour)}"
    except:
        return slot  # fallback



def format_hour(hour):
    hour = int(hour)
    suffix = "AM" if hour < 12 or hour == 24 else "PM"
    display_hour = hour % 12
    display_hour = 12 if display_hour == 0 else display_hour
    return f"{display_hour}:00 {suffix}"

def build_time_slots():
    raw_slots = [
        "8-10", "10-12", "11-13", "12-14", "13-15", "14-16",
        "15-17", "16-18", "17-19", "18-20", "20-22"
    ]
    formatted = []

    for slot in raw_slots:
        start, end = slot.split("-")
        formatted.append({
            "value": slot,
            "label": f"{format_hour(start)} – {format_hour(end)}"
        })

    return formatted
