import logging
import schedule
import time
from utils.logger import setup_logger
from brokers import ShoonyaBroker
from core.indicator_engine import IndicatorEngine
from core.strike_selector import select_strikes
from excel.excel_updater import ExcelUpdater
from utils.helpers import get_current_weekly_expiry, get_next_weekly_expiry, get_current_monthly_expiry, calculate_days_to_expiry

def main():
    setup_logger()

    # --- Broker Selection ---
    broker_choice = input("Select broker (shoonya): ").lower()
    if broker_choice == 'shoonya':
        broker = ShoonyaBroker()
    else:
        logging.error("Invalid broker selected.")
        return

    # --- Login ---
    broker.login()

    # --- Fail-fast if login is not successful ---
    if not broker.logged_in:
        logging.critical("Login failed. Please check your credentials and API endpoints in config/brokers.yaml. Exiting.")
        return

    # --- Initialization ---
    indices = ['NIFTY', 'BANKNIFTY', 'FINNIFTY']
    engine = IndicatorEngine(indices)
    excel_updater = ExcelUpdater()

    # --- Get Expiries ---
    expiries = {
        'current_weekly': get_current_weekly_expiry(),
        'next_weekly': get_next_weekly_expiry(),
        'current_monthly': get_current_monthly_expiry()
    }
    logging.info(f"Expiries: {expiries}")

    INDEX_TOKENS = {
        'NIFTY': '26000',
        'BANKNIFTY': '26009',
        'FINNIFTY': '26037'
    }

    # --- Open Greeks Capture & WebSocket Subscription ---
    all_filtered_strikes = {}
    all_tokens_to_subscribe = set()

    input("Press Enter to capture Open Greeks at 9:20 AM IST...")
    logging.info("Capturing Open Greeks and preparing for WebSocket subscription...")
    for index in indices:
        full_option_chain = []
        underlying_price = broker.get_ltp(INDEX_TOKENS[index])
        for expiry_type, expiry_date in expiries.items():
            days_to_expiry = calculate_days_to_expiry(expiry_date)
            chain_part = broker.get_option_chain(index, expiry_date)
            for option in chain_part:
                option['days_to_expiry'] = days_to_expiry
            full_option_chain.extend(chain_part)

        filtered_strikes = select_strikes(full_option_chain, underlying_price, 10)
        all_filtered_strikes[index] = filtered_strikes
        engine.set_open_greeks(index, filtered_strikes, underlying_price, 10)

        # Collect tokens for subscription
        for strike in filtered_strikes:
            all_tokens_to_subscribe.add(f"NFO|{strike['token']}")
        all_tokens_to_subscribe.add(f"NSE|{INDEX_TOKENS[index]}")

    # Subscribe to all collected tokens
    broker.subscribe_option_chain_websocket(list(all_tokens_to_subscribe))

    # --- Main Loop ---
    def job():
        logging.info("Updating live greeks using WebSocket data...")
        for index in indices:
            underlying_price = broker.get_ltp(INDEX_TOKENS[index])

            # Update the LTP for each option from the WebSocket cache
            live_option_chain = all_filtered_strikes[index]
            for option in live_option_chain:
                option['ltp'] = broker.get_ltp(option['token'], exchange='NFO')

            engine.update_live_greeks(index, live_option_chain, underlying_price, 10)

        excel_updater.update_data(engine.strength_indicator)

    schedule.every(5).seconds.do(job)

    try:
        while True:
            schedule.run_pending()
            time.sleep(1)
    except KeyboardInterrupt:
        logging.info("Shutting down gracefully...")
        excel_updater.close()

if __name__ == "__main__":
    main()
