from core.greek_calculator import calculate_greeks

def select_strikes(option_chain, underlying_price, interest_rate, days_to_expiry):
    """
    Selects strikes from the option chain based on a Delta range, using dynamic IV.
    """
    selected_strikes = []
    for option in option_chain:
        try:
            option_price = float(option.get('lp', 0))
            if option_price <= 0:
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

        except (ValueError, KeyError) as e:
            logging.warning(f"Could not process option {option}. Error: {e}")
            continue

    logging.info(f"Selected {len(selected_strikes)} strikes out of {len(option_chain)} for Delta range [0.05, 0.60].")
    return selected_strikes
