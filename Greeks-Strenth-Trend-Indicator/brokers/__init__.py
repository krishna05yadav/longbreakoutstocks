from .base_broker import BaseBroker
from .shoonya_broker import ShoonyaBroker
from .placeholder_brokers import DhanBroker, ZerodhaBroker

BROKER_MAP = {
    "shoonya": ShoonyaBroker,
    "dhan": DhanBroker,
    "zerodha": ZerodhaBroker,
}

def get_broker(broker_name):
    broker_class = BROKER_MAP.get(broker_name.lower())
    if not broker_class:
        raise ValueError(f"Broker '{broker_name}' is not supported.")
    return broker_class()
