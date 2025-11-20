import pandas as pd
from core.greek_calculator import calculate_greeks

class IndicatorEngine:
    def __init__(self, indices):
        self.indices = indices
        self.open_greeks = {}
        self.live_greeks = {}
        self.strength_indicator = pd.DataFrame(
            columns=['Vega Put', 'Vega Call', 'Theta Put', 'Theta Call', 'Delta Put', 'Delta Call'],
            index=indices
        ).fillna(0)

    def set_open_greeks(self, index, option_chain, underlying_price, interest_rate):
        self.open_greeks[index] = self._calculate_total_greeks(option_chain, underlying_price, interest_rate)

    def update_live_greeks(self, index, option_chain, underlying_price, interest_rate):
        self.live_greeks[index] = self._calculate_total_greeks(option_chain, underlying_price, interest_rate)
        self._calculate_strength()

    def _calculate_total_greeks(self, option_chain, underlying_price, interest_rate):
        greeks = {'Vega Put': 0, 'Vega Call': 0, 'Theta Put': 0, 'Theta Call': 0, 'Delta Put': 0, 'Delta Call': 0}
        for option in option_chain:
            iv = option['iv'] # Use real IV
            # Use the days_to_expiry specific to this option
            days_to_expiry = option['days_to_expiry']
            calculated_greeks = calculate_greeks(underlying_price, option['strike_price'], interest_rate, days_to_expiry, iv, option['option_type'])
            if calculated_greeks:
                if option['option_type'] == 'CE':
                    greeks['Vega Call'] += calculated_greeks['vega']
                    greeks['Theta Call'] += calculated_greeks['theta']
                    greeks['Delta Call'] += calculated_greeks['delta']
                elif option['option_type'] == 'PE':
                    greeks['Vega Put'] += calculated_greeks['vega']
                    greeks['Theta Put'] += calculated_greeks['theta']
                    greeks['Delta Put'] += calculated_greeks['delta']
        return greeks

    def _calculate_strength(self):
        for index in self.indices:
            if index in self.open_greeks and index in self.live_greeks:
                for greek in self.strength_indicator.columns:
                    self.strength_indicator.loc[index, greek] = self.live_greeks[index][greek] - self.open_greeks[index][greek]
