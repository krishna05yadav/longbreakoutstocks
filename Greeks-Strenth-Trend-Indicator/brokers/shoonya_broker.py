import logging
import yaml
import pyotp
import os
import pandas as pd
from api_helper import ShoonyaApiPy
from brokers.base_broker import BaseBroker
from utils.helpers import INDEX_MAPPING


class ShoonyaBroker(BaseBroker):
    def __init__(self, config_path='config/brokers.yaml'):
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)['shoonya']

        self.api = None
        self.ltp_data = {}
        self.instrument_map = {}
        self.nse_instruments = None
        self.nfo_instruments = None

        try:
            logging.info(f"Attempting to initialize Shoonya API with username: {config.get('username', 'NOT_SET')}")

            # Initialize the official Shoonya API
            self.api = ShoonyaApiPy()

            # Generate TOTP automatically from the secret
            totp_secret = config.get('totp_secret', '')
            if totp_secret:
                totp = pyotp.TOTP(totp_secret)
                twofa_code = totp.now()
                logging.info(f"Generated TOTP code: {twofa_code}")
            else:
                # Fallback to manual twofa_answer if provided
                twofa_code = config.get('twofa_answer', '')
                logging.warning("No TOTP secret found, using manual twofa_answer from config")

            # Log login attempt details (without password)
            logging.info(f"Login attempt with:")
            logging.info(f"  userid: {config['username']}")
            logging.info(f"  twoFA: {twofa_code}")
            logging.info(f"  vendor_code: {config.get('vendor_code', '')}")
            logging.info(f"  imei: {config.get('imei', 'abc1234')}")

            # Perform login with all required parameters
            login_response = self.api.login(
                userid=config['username'],
                password=config['password'],
                twoFA=twofa_code,
                vendor_code=config.get('vendor_code', ''),
                api_secret=config.get('api_key', ''),
                imei=config.get('imei', 'abc1234')
            )

            logging.info(f"Login response type: {type(login_response)}")
            logging.info(f"Login response: {login_response}")

            # Check if there's an error attribute
            if hasattr(self.api, 'susertoken'):
                logging.info(f"susertoken: {self.api.susertoken}")
            if hasattr(self.api, 'error'):
                logging.error(f"API error: {self.api.error}")

            # Check if login was successful
            if login_response and login_response.get('stat') == 'Ok':
                logging.info("Shoonya login successful!")
                self.susertoken = login_response.get('susertoken')
            else:
                error_msg = login_response.get('emsg', 'Unknown error') if login_response else 'No response'
                logging.error(f"Login failed. Error: {error_msg}")
                self.api = None

        except Exception as e:
            logging.error(f"Failed to initialize ShoonyaApi: {str(e)}")
            logging.error(f"Exception type: {type(e).__name__}")
            import traceback
            logging.error(f"Full traceback:\n{traceback.format_exc()}")
            self.api = None

    def _download_instrument_master(self, exchange):
        """Downloads and caches the instrument master file for an exchange."""
        cache_dir = 'cache'
        filepath = os.path.join(cache_dir, f"{exchange}_instruments.csv")

        if os.path.exists(filepath):
            logging.info(f"'{filepath}' already exists. Loading from cache.")
            instrument_df = pd.read_csv(filepath)
        else:
            logging.info(f"Downloading master contracts for {exchange}...")
            try:
                ret = self.api.get_master_contracts(exchange, filepath)
                if ret and ret == 'Ok':
                    logging.info(f"Successfully downloaded and saved master contracts to '{filepath}'")
                    instrument_df = pd.read_csv(filepath)
                else:
                    logging.error(f"Failed to download master contracts for {exchange}. API response: {ret}")
                    return
            except Exception as e:
                logging.error(f"An error occurred while downloading master contracts: {e}", exc_info=True)
                return

        if exchange == 'NSE':
            self.nse_instruments = instrument_df
        elif exchange == 'NFO':
            instrument_df['Expiry'] = pd.to_datetime(instrument_df['Expiry']).apply(lambda x: x.date())
            self.nfo_instruments = instrument_df

    def login(self):
        if self.api and hasattr(self, 'susertoken') and self.susertoken:
            logging.info("Shoonya login successful.")
            self._download_instrument_master('NSE')
            self._download_instrument_master('NFO')
            return True
        else:
            logging.error("Shoonya login failed during initialization.")
            return False

    def get_option_chain(self, index_name, expiry_date):
        logging.info(f"Fetching option chain for {index_name} with expiry {expiry_date}...")
        try:
            short_index_name = INDEX_MAPPING.get(index_name)
            if not short_index_name:
                logging.error(f"No short name mapping found for '{index_name}'")
                return None, None, None

            # 1. Find Spot Instrument and get Spot Price
            if self.nse_instruments is None:
                logging.error("NSE instrument master not loaded.")
                return None, None, None

            spot_df = self.nse_instruments[
                (self.nse_instruments['Symbol'] == short_index_name) &
                (self.nse_instruments['Instrument'] == 'INDEX')
            ]
            if spot_df.empty:
                logging.error(f"Could not find SPOT instrument for '{short_index_name}' in master file.")
                return None, None, None

            spot_instrument = spot_df.iloc[0].to_dict()
            spot_token = spot_instrument['token']
            spot_price_quote = self.api.get_quotes(exchange='NSE', token=str(spot_token))
            spot_price = float(spot_price_quote.get('lp', 0))

            if spot_price == 0:
                logging.warning(f"Got spot price of 0 for {short_index_name}. Using last close price.")
                spot_price = float(spot_price_quote.get('c', 0))

            # 2. Find Underlying Future Instrument (as the base for the option chain)
            if self.nfo_instruments is None:
                logging.error("NFO instrument master not loaded.")
                return None, None, None

            future_df = self.nfo_instruments[
                (self.nfo_instruments['Symbol'] == short_index_name) &
                (self.nfo_instruments['Instrument'] == 'FUTIDX')
            ]
            if future_df.empty:
                logging.error(f"Could not find FUTURE instrument for '{short_index_name}' in master file.")
                return None, None, None

            # Find the future with the closest expiry date
            future_df_sorted = future_df.sort_values(by='Expiry').iloc[0]
            underlying_instrument = future_df_sorted.to_dict()
            underlying_token = underlying_instrument['token']

            # Subscribe to the underlying future
            self.api.subscribe(f"NFO|{underlying_token}")

            # 3. Find the actual option chain contracts for the given expiry
            option_chain_df = self.nfo_instruments[
                (self.nfo_instruments['Symbol'] == short_index_name) &
                (self.nfo_instruments['Expiry'] == expiry_date) &
                (self.nfo_instruments['Instrument'] == 'OPTIDX')
            ]

            if option_chain_df.empty:
                logging.error(f"Could not find any options for {short_index_name} with expiry {expiry_date}.")
                return None, None, None

            option_chain_list = option_chain_df.to_dict('records')
            logging.info(f"Found {len(option_chain_list)} options for {index_name} with expiry {expiry_date}")

            return option_chain_list, underlying_instrument, spot_price

        except Exception as e:
            logging.error(f"Exception in get_option_chain for {index_name}: {e}", exc_info=True)
            return None, None, None

    def subscribe_and_map_instruments(self, options_list, index_name, underlying_instrument):
        tokens_to_subscribe = []
        short_index_name = INDEX_MAPPING.get(index_name, "")
        for option in options_list:
            token = option['token']
            tokens_to_subscribe.append(f"NFO|{token}")
            self.instrument_map[token] = {
                'symbol': option['tsym'],
                'strike': float(option['strprc']),
                'type': option['optt'],
                'expiry_str': option['tsym'][len(short_index_name):len(short_index_name) + 7],
                'index_name': index_name,
                'underlying_token': underlying_instrument['token']
            }
        logging.info(f"Subscribing to {len(tokens_to_subscribe)} option tokens for {index_name}.")
        self.api.subscribe(tokens_to_subscribe)

    def on_tick(self, tick):
        try:
            token = tick.get('tk')
            ltp = tick.get('lp')
            if token and ltp:
                self.ltp_data[token] = float(ltp)
        except Exception as e:
            logging.warning(f"Could not process tick: {tick}. Error: {e}")

    def start_websocket(self):
        self.api.start_websocket(
            order_update_callback=lambda x: None,
            subscribe_callback=self.on_tick,
            socket_open_callback=lambda: logging.info("Shoonya WebSocket connection opened.")
        )

    def get_ltp(self, token):
        return self.ltp_data.get(token)

    def get_quotes(self, tokens):
        quotes = {'stat': 'Ok', 'values': []}
        for token in tokens:
            try:
                quote = self.api.get_quotes(exchange="NFO", token=token)
                if quote and quote.get('stat') == 'Ok':
                    quotes['values'].append(quote)
            except Exception as e:
                logging.warning(f"Could not fetch quote for token {token}: {e}")
        return quotes
