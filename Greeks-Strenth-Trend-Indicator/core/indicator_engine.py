import pandas as pd
from datetime import datetime
import logging

class IndicatorEngine:
    def __init__(self, indices, broker, risk_free_rate=10.0):
        self.indices = indices
        self.broker = broker
        self.risk_free_rate = risk_free_rate
        self.instrument_details = {}
        self.baseline_greeks = {}
        self.strength_indicator = self._initialize_strength_df()
        self.last_update_time = datetime.now()

    def _initialize_strength_df(self):
        data = {
            'Vega Put': [0.0] * len(self.indices), 'Vega Call': [0.0] * len(self.indices),
            'Theta Put': [0.0] * len(self.indices), 'Theta Call': [0.0] * len(self.indices),
            'Delta Put': [0.0] * len(self.indices), 'Delta Call': [0.0] * len(self.indices),
        }
        return pd.DataFrame(data, index=[i.split(' ')[0] for i in self.indices])

    def capture_baseline_greeks_for_index(self, index_name, selected_options, underlying_price):
        if index_name not in self.baseline_greeks:
            self.baseline_greeks[index_name] = {}

        for option in selected_options:
            token = option['token']
            strike_price = float(option['strprc'])
            option_type = option['optt']
            option_price = float(option['lp'])
            expiry_str = self.broker.instrument_map[token]['expiry_str']
            expiry_date = datetime.strptime(expiry_str, '%d%b%y').date()
            days_to_expiry = (expiry_date - datetime.now().date()).days + 1

            greeks = self._calculate_greeks_for_option(
                option_price, underlying_price, strike_price, days_to_expiry, option_type
            )
            self.baseline_greeks[index_name][token] = greeks
            self.instrument_details[token] = {
                'strike': strike_price,
                'type': option_type,
                'expiry_date': expiry_date
            }
        logging.info(f"Captured baseline for {len(selected_options)} strikes for {index_name}")

    def update_all_strengths(self):
        self.strength_indicator[:] = 0.0

        for index_name, baseline_map in self.baseline_greeks.items():
            underlying_token = self.broker.instrument_map[next(iter(baseline_map))]['underlying_token']
            underlying_price = self.broker.get_ltp(underlying_token)

            if not underlying_price:
                logging.warning(f"No live underlying price for {index_name}, skipping update.")
                continue

            for token, baseline in baseline_map.items():
                live_ltp = self.broker.get_ltp(token)
                if not live_ltp or live_ltp <= 0:
                    continue

                details = self.instrument_details[token]
                days_to_expiry = (details['expiry_date'] - datetime.now().date()).days + 1

                live_greeks = self._calculate_greeks_for_option(
                    live_ltp, underlying_price, details['strike'], days_to_expiry, details['type']
                )

                self._accumulate_strength(index_name, baseline, live_greeks, details['type'])

        self.last_update_time = datetime.now()

    def _calculate_greeks_for_option(self, option_price, underlying_price, strike_price, days_to_expiry, option_type):
        from .greek_calculator import calculate_greeks
        return calculate_greeks(
            option_price, underlying_price, strike_price, self.risk_free_rate,
            days_to_expiry, option_type
        )

    def _accumulate_strength(self, index_name, baseline, live, option_type):
        delta_vega = live['vega'] - baseline['vega']
        delta_theta = live['theta'] - baseline['theta']
        delta_delta = live['delta'] - baseline['delta']

        clean_index = index_name.split(' ')[0]
        if option_type == 'PE':
            self.strength_indicator.loc[clean_index, 'Vega Put'] += delta_vega
            self.strength_indicator.loc[clean_index, 'Theta Put'] += delta_theta
            self.strength_indicator.loc[clean_index, 'Delta Put'] += delta_delta
        elif option_type == 'CE':
            self.strength_indicator.loc[clean_index, 'Vega Call'] += delta_vega
            self.strength_indicator.loc[clean_index, 'Theta Call'] += delta_theta
            self.strength_indicator.loc[clean_index, 'Delta Call'] += delta_delta

    def get_strength_indicator(self):
        return self.strength_indicator
