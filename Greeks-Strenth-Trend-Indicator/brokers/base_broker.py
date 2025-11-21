from abc import ABC, abstractmethod

class BaseBroker(ABC):
    @abstractmethod
    def login(self):
        """Logs the user into the broker's platform."""
        pass

    @abstractmethod
    def get_option_chain(self, index, expiry):
        """
        Fetches the option chain for a given index and expiry.

        :param index: The name of the index (e.g., 'NIFTY').
        :param expiry: The expiry date of the options.
        :return: A list of option contracts.
        """
        pass

    @abstractmethod
    def start_websocket(self):
        """Initializes the WebSocket connection."""
        pass

    @abstractmethod
    def on_tick(self, tick):
        """
        Callback function to handle incoming ticks from the WebSocket.

        :param tick: The tick data received from the WebSocket.
        """
        pass

    @abstractmethod
    def get_ltp(self, token):
        """
        Retrieves the last traded price (LTP) for a given instrument token.

        :param token: The instrument token.
        :return: The last traded price.
        """
        pass

    @abstractmethod
    def subscribe_and_map_instruments(self, options_list, index_name, underlying_instrument):
        """Subscribes to a list of option contracts and maps them for quick lookup."""
        pass

    @abstractmethod
    def get_quotes(self, tokens):
        """Fetches quotes for a list of tokens."""
        pass
