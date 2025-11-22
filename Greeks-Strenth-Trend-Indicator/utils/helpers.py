import platform
from datetime import date, timedelta
import calendar

INDEX_MAPPING = {
    "Nifty 50": "NIFTY",
    "Nifty Bank": "BANKNIFTY",
    "Nifty Fin Services": "FINNIFTY"
}

def get_expiry_dates():
    """
    Calculates the current weekly, next weekly, and current monthly expiry dates
    for NIFTY, BANKNIFTY, and FINNIFTY.
    """
    today = date.today()
    expiries = {
        "NIFTY": [],
        "BANKNIFTY": [],
        "FINNIFTY": [],
    }

    # Helper to find the last weekday of a month
    def get_last_weekday_of_month(year, month, weekday):
        month_cal = calendar.monthcalendar(year, month)
        last_week = month_cal[-1]
        if last_week[weekday] != 0:
            return date(year, month, last_week[weekday])
        else:
            return date(year, month, month_cal[-2][weekday])

    # NIFTY & BANKNIFTY (Thursdays)
    for index in ["NIFTY", "BANKNIFTY"]:
        days_ahead = (3 - today.weekday() + 7) % 7
        current_weekly = today + timedelta(days=days_ahead if days_ahead > 0 else 7)
        expiries[index].append(current_weekly)
        expiries[index].append(current_weekly + timedelta(days=7))
        last_thursday = get_last_weekday_of_month(today.year, today.month, calendar.THURSDAY)
        if last_thursday not in expiries[index]:
             expiries[index].append(last_thursday)

    # FINNIFTY (Tuesdays)
    days_ahead = (1 - today.weekday() + 7) % 7
    current_weekly_finnifty = today + timedelta(days=days_ahead if days_ahead > 0 else 7)
    expiries["FINNIFTY"].append(current_weekly_finnifty)
    expiries["FINNIFTY"].append(current_weekly_finnifty + timedelta(days=7))
    last_tuesday = get_last_weekday_of_month(today.year, today.month, calendar.TUESDAY)
    if last_tuesday not in expiries["FINNIFTY"]:
        expiries["FINNIFTY"].append(last_tuesday)

    for index in expiries:
        expiries[index] = sorted(list(set(expiries[index])))

    return expiries
