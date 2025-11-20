import logging
import time
from NorenRestApiPy.NorenApi import NorenApi
from .base_broker import BaseBroker
import yaml
from concurrent.futures import ThreadPoolExecutor, as_completed
import pyotp


class ShoonyaBroker(BaseBroker):
    def __init__(self, config_path='config/brokers.yaml'):
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)['shoonya']
        self.user_id = config['user_id']
        self.password = config['password']
        self.api_key = config['api_key']
        self.vendor_code = config['vendor_code']
        self.totp_secret = config.get('totp_secret') # It's optional
        self.host = config['host']
        self.websocket = config['websocket']
        self.api = NorenApi(host=self.host, websocket=self.websocket)
        self.socket_opened = False
        self.live_prices = {}
        self.logged_in = False

    def login(self, totp=None):
        logging.info("Logging into Shoonya...")

        # Determine the twoFA value
        if self.totp_secret:
            # Automated TOTP generation
            try:
                twoFA = pyotp.TOTP(self.totp_secret).now()
                logging.info("Generated TOTP automatically.")
            except Exception as e:
                logging.error(f"Error generating TOTP: {e}. Please check your totp_secret.")
                self.logged_in = False
                return
        else:
            # Manual TOTP prompt
            twoFA = input("Enter your TOTP: ")
            if not twoFA:
                twoFA = '0000'

        ret = self.api.login(userid=self.user_id, password=self.password, twoFA=twoFA,
                             vendor_code=self.vendor_code, api_secret=self.api_key, imei='ABC12345')
        if ret and ret['stat'] == 'Ok':
            logging.info("Shoonya login successful.")
            self.logged_in = True
        else:
            logging.error(f"Shoonya login failed: {ret}")
            self.logged_in = False

    def get_option_chain(self, index, expiry):
        if not self.logged_in:
            return self._get_dummy_option_chain(index, expiry)

        logging.info(f"Fetching option chain for {index} with expiry {expiry}")

        contracts_to_fetch = []
        for opt_type in ['CE', 'PE']:
            ret = self.api.searchscrip(exchange='NFO', searchtext=f"{index} {expiry} {opt_type}")
            if ret and ret.get('values'):
                contracts_to_fetch.extend(ret['values'])

        if not contracts_to_fetch:
            logging.warning(f"No contracts found for {index} {expiry}.")
            return []

        option_chain = []
        with ThreadPoolExecutor(max_workers=10) as executor:
            future_to_contract = {executor.submit(self.api.get_quotes, 'NFO', contract['token']): contract for contract in contracts_to_fetch}
            for future in as_completed(future_to_contract):
                contract = future_to_contract[future]
                try:
                    quote_ret = future.result()
                    if quote_ret and quote_ret.get('iv'):
                        option_chain.append({
                            'strike_price': float(contract['strike']),
                            'option_type': contract['optt'],
                            'iv': float(quote_ret['iv']),
                            'token': contract['token'],
                            'symbol': contract['tsym'],
                            'ltp': float(quote_ret.get('lp', 0))
                        })
                except Exception as exc:
                    logging.error(f'{contract["tsym"]} generated an exception: {exc}')

        if not option_chain:
            return self._get_dummy_option_chain(index, expiry)
        return option_chain

    def _get_dummy_option_chain(self, index, expiry):
        logging.warning(f"Using dummy option chain for {index} {expiry}.")
        return [
            {'strike_price': 18000, 'option_type': 'CE', 'iv': 25, 'ltp': 100, 'token': 'dummy1'},
            {'strike_price': 18100, 'option_type': 'CE', 'iv': 24, 'ltp': 50, 'token': 'dummy2'},
            {'strike_price': 18000, 'option_type': 'PE', 'iv': 26, 'ltp': 20, 'token': 'dummy3'},
            {'strike_price': 18100, 'option_type': 'PE', 'iv': 27, 'ltp': 70, 'token': 'dummy4'},
        ]

    def subscribe_option_chain_websocket(self, tokens):
        self.api.start_websocket(
            order_update_callback=self.on_order_update,
            subscribe_callback=self.on_tick,
            socket_open_callback=self.on_socket_open,
            socket_close_callback=self.on_socket_close,
            socket_error_callback=self.on_socket_error
        )
        time.sleep(2)  # Wait for socket to open
        self.api.subscribe(tokens)

    def on_tick(self, tick):
        # logging.info(f"Tick: {tick}")
        if 'tk' in tick and 'lp' in tick:
            self.live_prices[tick['tk']] = float(tick['lp'])

    def on_socket_open(self):
        logging.info("WebSocket opened.")
        self.socket_opened = True

    def on_socket_close(self):
        logging.warning("WebSocket closed.")
        self.socket_opened = False

    def on_socket_error(self, err):
        logging.error(f"WebSocket error: {err}")

    def on_order_update(self, order):
        logging.info(f"Order update: {order}")

    def get_ltp(self, instrument_token, exchange='NSE'):
        if not self.logged_in:
            logging.warning(f"Not logged in. Using dummy LTP for token {instrument_token}.")
            return 18000.0

        # First, try to get the price from the WebSocket cache
        if instrument_token in self.live_prices:
            return self.live_prices[instrument_token]

        # If not in cache, fall back to a REST API call
        logging.warning(f"LTP for token {instrument_token} not in WebSocket cache. Fetching via REST.")
        ret = self.api.get_quotes(exchange=exchange, token=instrument_token)
        if ret and ret.get('lp'):
            price = float(ret['lp'])
            self.live_prices[instrument_token] = price # Update cache
            return price
        else:
            logging.error(f"Could not fetch LTP for token {instrument_token}: {ret}. Using dummy LTP.")
            return 18000.0 # Return a dummy LTP
