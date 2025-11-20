from .base_broker import BaseBroker

class DhanBroker(BaseBroker):
    def login(self):
        raise NotImplementedError

    def get_option_chain(self, index, expiry):
        raise NotImplementedError

    def subscribe_option_chain_websocket(self, tokens):
        raise NotImplementedError

    def on_tick(self, tick):
        raise NotImplementedError

    def get_ltp(self, token):
        raise NotImplementedError

class ZerodhaBroker(BaseBroker):
    def login(self):
        raise NotImplementedError

    def get_option_chain(self, index, expiry):
        raise NotImplementedError

    def subscribe_option_chain_websocket(self, tokens):
        raise NotImplementedError

    def on_tick(self, tick):
        raise NotImplementedError

    def get_ltp(self, token):
        raise NotImplementedError
