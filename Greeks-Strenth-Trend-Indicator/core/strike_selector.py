from core.greek_calculator import calculate_greeks

def select_strikes(option_chain, underlying_price, interest_rate):
    selected_strikes = []
    for option in option_chain:
        iv = option['iv'] # Use real IV
        # Use the days_to_expiry specific to this option
        days_to_expiry = option['days_to_expiry']
        greeks = calculate_greeks(underlying_price, option['strike_price'], interest_rate, days_to_expiry, iv, option['option_type'])
        if greeks and 0.05 <= abs(greeks['delta']) <= 0.60:
            selected_strikes.append(option)
    return selected_strikes
