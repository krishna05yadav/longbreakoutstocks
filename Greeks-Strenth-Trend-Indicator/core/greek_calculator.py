import mibian

def calculate_greeks(underlying_price, strike_price, interest_rate, days_to_expiry, iv, option_type):
    if option_type == 'CE':
        c = mibian.BS([underlying_price, strike_price, interest_rate, days_to_expiry], volatility=iv)
        return {
            'delta': c.callDelta,
            'vega': c.vega,
            'theta': c.callTheta
        }
    elif option_type == 'PE':
        p = mibian.BS([underlying_price, strike_price, interest_rate, days_to_expiry], volatility=iv)
        return {
            'delta': p.putDelta,
            'vega': p.vega,
            'theta': p.putTheta
        }
    else:
        return None
