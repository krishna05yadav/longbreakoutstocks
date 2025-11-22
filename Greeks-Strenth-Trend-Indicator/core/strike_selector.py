from core.greek_calculator import calculate_greeks

def select_strikes(option_chain, underlying_price, interest_rate, days_to_expiry):
    """
    Selects strikes from the option chain based on a Delta range, using dynamic IV.
    """
    selected_strikes = []
    for i, option in enumerate(option_chain):
        try:
            option_price = float(option.get('lp', 0))
            if option_price <= 0:
                if i < 5: # Log only for the first few to avoid spam
                    logging.debug(f"Skipping strike {option.get('strprc')} due to zero or missing 'lp': {option}")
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
            elif i < 10: # Log delta for first few non-matching strikes
                 logging.debug(f"Strike {option.get('strprc')} with delta {delta:.2f} did not meet selection criteria.")

        except (ValueError, KeyError) as e:
            logging.warning(f"Could not process option {option}. Error: {e}")
            continue

    logging.info(f"Selected {len(selected_strikes)} strikes out of {len(option_chain)} for Delta range [0.05, 0.60].")
    return selected_strikes
