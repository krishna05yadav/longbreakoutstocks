from datetime import datetime, timedelta

def get_current_weekly_expiry():
    today = datetime.today()
    days_to_thursday = (3 - today.weekday() + 7) % 7
    expiry = today + timedelta(days=days_to_thursday)
    return expiry.strftime('%d%b%y').upper()

def get_next_weekly_expiry():
    today = datetime.today()
    days_to_thursday = (3 - today.weekday() + 7) % 7
    expiry = today + timedelta(days=days_to_thursday + 7)
    return expiry.strftime('%d%b%y').upper()

def get_current_monthly_expiry():
    today = datetime.today()
    year = today.year
    month = today.month
    last_day = (datetime(year, month + 1, 1) - timedelta(days=1)) if month < 12 else datetime(year + 1, 1, 1) - timedelta(days=1)

    while last_day.weekday() != 3: # Thursday
        last_day -= timedelta(days=1)

    return last_day.strftime('%d%b%y').upper()

def calculate_days_to_expiry(expiry_str):
    """Calculates days to expiry from a string like '28NOV24'."""
    expiry_date = datetime.strptime(expiry_str, '%d%b%y')
    return (expiry_date - datetime.now()).days + 1
