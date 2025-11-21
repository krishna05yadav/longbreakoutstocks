import logging
import yaml
import pyotp
from NorenRestApiProvider.NorenApi import NorenApi
from brokers.base_broker import BaseBroker

class ShoonyaBroker(BaseBroker):
    def __init__(self, config_path='config/brokers.yaml'):
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)['shoonya']

        self.api = NorenApi(host=config['host'])
        self.user_id = config['user_id']
        self.password = config['password']
        self.two_fa = config.get('two_fa', '')
        self.totp_secret = config.get('totp_secret')
        self.vendor_code = config['vendor_code']
        self.api_key = config['api_key']
        self.imei = config['imei']
        self.token = None
        self.websocket_opened = False
        self.ltp_data = {}
        self.instrument_map = {}

    def login(self):
        try:
            if self.totp_secret:
                self.two_fa = pyotp.TOTP(self.totp_secret).now()
                logging.info(f"Generated TOTP: {self.two_fa}")

            response = self.api.login(
                userid=self.user_id,
                password=self.password,
                twoFA=self.two_fa,
                vendor_code=self.vendor_code,
                api_secret=self.api_key,
                imei=self.imei
            )
            if response and response.get('stat') == 'Ok':
                self.token = response.get('susertoken')
                logging.info("Shoonya login successful.")
                return True
            else:
                logging.error(f"Shoonya login failed: {response}")
                return False
        except Exception as e:
            logging.error(f"Exception during Shoonya login: {e}")
            return False

    def get_option_chain(self, index_name, expiry_date):
        logging.info(f"Fetching option chain for {index_name} with expiry {expiry_date}...")
        try:
            search_text = index_name.split(' ')[0]
            exchange = 'NFO'

            search_result = self.api.searchscrip(exchange='NSE', searchtext=search_text)
            if not search_result or search_result['stat'] != 'Ok' or not search_result['values']:
                logging.error(f"Could not find underlying instrument for {index_name}")
                return None, None

            underlying_instrument = next((item for item in search_result['values'] if item['tsym'] == index_name), None)
            if not underlying_instrument:
                underlying_instrument = search_result['values'][0]
                logging.warning(f"Could not find exact match for {index_name}, using {underlying_instrument['tsym']}")

            underlying_token = underlying_instrument['token']
            self.api.subscribe(f"NSE|{underlying_token}")
            self.ltp_data[underlying_token] = float(underlying_instrument['lp'])

            option_chain_result = self.api.get_option_chain(
                exchange=exchange,
                tradingsymbol=underlying_instrument['tsym'],
                strikeprice=float(underlying_instrument['lp']),
                count=40
            )

            if not option_chain_result or option_chain_result['stat'] != 'Ok':
                logging.error(f"Failed to fetch option chain for {index_name}")
                return None, None

            formatted_expiry = expiry_date.strftime('%d%b%y').upper()
            filtered_options = [opt for opt in option_chain_result['values'] if formatted_expiry in opt['tsym']]

            logging.info(f"Fetched {len(filtered_options)} options for {index_name} expiry {formatted_expiry}")
            return filtered_options, underlying_instrument

        except Exception as e:
            logging.error(f"Exception in get_option_chain for {index_name}: {e}", exc_info=True)
            return None, None

    def subscribe_and_map_instruments(self, options_list, index_name, underlying_instrument):
        tokens_to_subscribe = []
        for option in options_list:
            token = option['token']
            tokens_to_subscribe.append(f"NFO|{token}")
            self.instrument_map[token] = {
                'symbol': option['tsym'],
                'strike': float(option['strprc']),
                'type': option['optt'],
                'expiry_str': option['tsym'][len(index_name.split(' ')[0]):len(index_name.split(' ')[0])+7],
                'index_name': index_name,
                'underlying_token': underlying_instrument['token']
            }

        logging.info(f"Subscribing to {len(tokens_to_subscribe)} option tokens for {index_name}.")
        self.api.subscribe(tokens_to_subscribe)

    def start_websocket(self):
        self.api.start_websocket(
            order_update_callback=lambda x: None,
            subscribe_callback=self.on_tick,
            socket_open_callback=self.on_socket_open
        )

    def on_tick(self, tick):
        try:
            token = tick.get('tk')
            ltp = tick.get('lp')
            if token and ltp:
                self.ltp_data[token] = float(ltp)
        except Exception as e:
            logging.warning(f"Could not process tick: {tick}. Error: {e}")

    def on_socket_open(self):
        self.websocket_opened = True
        logging.info("Shoonya WebSocket connection opened.")

    def get_ltp(self, token):
        return self.ltp_data.get(token)

    def get_quotes(self, tokens):
        """Fetches quotes for a list of tokens."""
        instrument_string = ""
        for token in tokens:
            instrument_string += f"NFO|{token}&"

        return self.api.get_quotes(exchange="NFO", instrumentTokens=instrument_string[:-1])
