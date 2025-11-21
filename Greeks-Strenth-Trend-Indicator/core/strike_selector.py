from core.greek_calculator import calculate_greeks

def select_strikes(option_chain, underlying_price, interest_rate, days_to_expiry):
    """
    Selects strikes from the option chain based on a Delta range, using dynamic IV.
    """
    selected_strikes = []
    for option in option_chain:
        option_price = float(option['lp'])
        if option_price <= 0: # Skip options with no price data
            continue

        greeks = calculate_greeks(
            option_price=option_price,
            underlying_price=underlying_price,
            strike_price=float(option['strprc']),
            interest_rate=interest_rate,
            days_to_expiry=days_to_expiry,
            option_type=option['optt']
        )
        delta = greeks['delta']
        if 0.05 <= abs(delta) <= 0.60:
            option['greeks'] = greeks
            selected_strikes.append(option)
    return selected_strikes
