import mibian
from py_vollib.black_scholes import implied_volatility as iv

def calculate_iv(option_price, underlying_price, strike_price, days_to_expiry, risk_free_rate, option_type):
    """Calculates the implied volatility of an option."""
    try:
        # Convert days to years for py_vollib
        t = days_to_expiry / 365.0
        flag = 'c' if option_type.upper() == 'CE' else 'p'

        # S=underlying, K=strike, t=time, r=rate, price=option_price
        iv_value = iv.implied_volatility(option_price, underlying_price, strike_price, t, risk_free_rate, flag)
        return iv_value * 100 # Return as percentage
    except Exception:
        # If IV calculation fails, return a default value (e.g., 20%)
        return 20.0

def calculate_greeks(option_price, underlying_price, strike_price, interest_rate, days_to_expiry, option_type):
    """
    Calculates the option Greeks using the mibian library with dynamically calculated IV.
    """
    try:
        volatility = calculate_iv(option_price, underlying_price, strike_price, days_to_expiry, interest_rate / 100, option_type)

        if option_type.upper() == 'CE':
            greeks = mibian.BS([underlying_price, strike_price, interest_rate, days_to_expiry], volatility=volatility)
            return {'vega': greeks.vega, 'theta': greeks.theta, 'delta': greeks.callDelta}
        elif option_type.upper() == 'PE':
            greeks = mibian.BS([underlying_price, strike_price, interest_rate, days_to_expiry], volatility=volatility)
            return {'vega': greeks.vega, 'theta': greeks.theta, 'delta': greeks.putDelta}
        else:
            raise ValueError("option_type must be 'CE' or 'PE'")
    except Exception:
        return {'vega': 0, 'theta': 0, 'delta': 0}
