from brokers.base_broker import BaseBroker
import logging

class DhanBroker(BaseBroker):
    def login(self):
        logging.info("DhanBroker login not implemented.")
        pass

    def get_option_chain(self, index, expiry):
        logging.info("DhanBroker get_option_chain not implemented.")
        return [], None

    def start_websocket(self):
        logging.info("DhanBroker start_websocket not implemented.")
        pass

    def on_tick(self, tick):
        pass

    def get_ltp(self, token):
        pass

    def subscribe_and_map_instruments(self, options_list, index_name, underlying_instrument):
        logging.info("DhanBroker subscribe_and_map_instruments not implemented.")
        pass

    def get_quotes(self, tokens):
        logging.info("DhanBroker get_quotes not implemented.")
        return None

class ZerodhaBroker(BaseBroker):
    def login(self):
        logging.info("ZerodhaBroker login not implemented.")
        pass

    def get_option_chain(self, index, expiry):
        logging.info("ZerodhaBroker get_option_chain not implemented.")
        return [], None

    def start_websocket(self):
        logging.info("ZerodhaBroker start_websocket not implemented.")
        pass

    def on_tick(self, tick):
        pass

    def get_ltp(self, token):
        pass

    def subscribe_and_map_instruments(self, options_list, index_name, underlying_instrument):
        logging.info("ZerodhaBroker subscribe_and_map_instruments not implemented.")
        pass

    def get_quotes(self, tokens):
        logging.info("ZerodhaBroker get_quotes not implemented.")
        return None
