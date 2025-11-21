import logging
import yaml
from shoonyapy import ShoonyaApi
from shoonyapy.utils import TwoFA
from brokers.base_broker import BaseBroker

class ShoonyaBroker(BaseBroker):
    def __init__(self, config_path='config/brokers.yaml'):
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)['shoonya']

        self.api = ShoonyaApi()
        self.user_id = config['user']
        self.password = config['password']
        self.twofa_answer = config['twofa_answer']
        self.vendor_code = config['vendor_code']
        self.api_key = config['api_key']
        self.imei = config['imei']
        self.ltp_data = {}
        self.instrument_map = {}

    def login(self):
        try:
            ret = self.api.login(
                userid=self.user_id,
                password=self.password,
                twoFA=TwoFA(self.twofa_answer),
                vendor_code=self.vendor_code,
                api_secret=self.api_key,
                imei=self.imei
            )
            if ret:
                logging.info("Shoonya login successful.")
                return True
            else:
                logging.error("Shoonya login failed.")
                return False
        except Exception as e:
            logging.error(f"Exception during Shoonya login: {e}")
            return False

    def get_option_chain(self, index_name, expiry_date):
        logging.info(f"Fetching option chain for {index_name} with expiry {expiry_date}...")
        try:
            search_text = index_name.split(' ')[0]
            search_result = self.api.searchscrip(exchange='NSE', searchtext=search_text)

            if not search_result or not search_result['values']:
                logging.error(f"Could not find underlying instrument for {index_name}")
                return None, None

            underlying_instrument = search_result['values'][0]
            underlying_token = underlying_instrument['token']

            self.api.subscribe(f"NSE|{underlying_token}")
            self.ltp_data[underlying_token] = float(underlying_instrument['lp'])

            # shoonyapy does not have a direct get_option_chain method. We will use searchscrip.
            formatted_expiry = expiry_date.strftime('%d%b%y').upper()
            search_string = f"{search_text} {formatted_expiry}"
            option_chain_result = self.api.searchscrip(exchange='NFO', searchtext=search_string)

            if not option_chain_result or not option_chain_result['values']:
                logging.error(f"Failed to fetch option chain for {search_string}")
                return None, None

            logging.info(f"Fetched {len(option_chain_result['values'])} options for {index_name} expiry {formatted_expiry}")
            return option_chain_result['values'], underlying_instrument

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
