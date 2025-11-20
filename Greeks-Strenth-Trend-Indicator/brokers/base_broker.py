from abc import ABC, abstractmethod

class BaseBroker(ABC):
    @abstractmethod
    def login(self, totp=None):
        pass

    @abstractmethod
    def get_option_chain(self, index, expiry):
        pass

    @abstractmethod
    def subscribe_option_chain_websocket(self, tokens):
        pass

    @abstractmethod
    def on_tick(self, tick):
        pass

    @abstractmethod
    def get_ltp(self, token):
        pass
