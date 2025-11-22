import time
import schedule
import logging
import sys
from datetime import date
import pandas as pd

from brokers import get_broker
from core.indicator_engine import IndicatorEngine
from core.strike_selector import select_strikes
from excel.excel_updater import ExcelUpdater
from utils.logger import setup_logger
from utils.helpers import get_expiry_dates, INDEX_MAPPING

# --- Configuration ---
INDICES = ["Nifty 50", "Nifty Bank", "Nifty Fin Services"]
RISK_FREE_RATE = 10.0
UPDATE_INTERVAL_SECONDS = 5

def main_task(engine, excel_updater, broker, all_selected_options):
    """The main task to be scheduled for periodic updates."""
    logging.info("Running scheduled update...")
    try:
        # 1. Update Strength Indicator
        engine.update_all_strengths()
        strength_df = engine.get_strength_indicator()

        # 2. Prepare and Update Option Chain Data
        oc_data = []
        for option in all_selected_options:
            token = option['token']
            live_ltp = broker.get_ltp(token)
            oc_data.append({
                "Symbol": option['tsym'],
                "Type": option['optt'],
                "Strike": float(option['strprc']),
                "LTP": live_ltp if live_ltp else 0,
                "Volume": int(option.get('v', 0)),
                "Open Interest": int(option.get('oi', 0)),
                "Delta": option['greeks']['delta'],
                "Theta": option['greeks']['theta'],
                "Vega": option['greeks']['vega']
            })

        option_chain_df = pd.DataFrame(oc_data)

        # 3. Update Excel with both DataFrames
        excel_updater.update_dashboard(strength_df, option_chain_df)
        logging.info("Dashboard updated successfully.")

    except Exception as e:
        logging.error(f"An error occurred in the main task: {e}", exc_info=True)

def run_app():
    """Main application function to set up and run the indicator."""
    setup_logger()
    logging.info("Starting Greeks Strength Trend Indicator...")

    broker_name = input("Select your broker (e.g., 'shoonya'): ").strip().lower()
    try:
        broker = get_broker(broker_name)
    except ValueError as e:
        logging.error(e)
        sys.exit(1)

    if not broker.login():
        logging.error("Could not log in to the broker. Exiting.")
        sys.exit(1)

    logging.info("Login successful.")
    input("--> Press Enter at 9:20 AM IST to capture baseline Greeks and start the live indicator...")

    engine = IndicatorEngine(indices=INDICES, broker=broker, risk_free_rate=RISK_FREE_RATE)
    excel_updater = ExcelUpdater(indices=[i.split(' ')[0] for i in INDICES])

    expiries_to_track = get_expiry_dates()
    logging.info(f"Will track the following expiries: {expiries_to_track}")

    all_selected_options = []
    for index_name in INDICES:
        short_index_name = INDEX_MAPPING.get(index_name)
        if not short_index_name or short_index_name not in expiries_to_track:
            logging.warning(f"Could not find matching short name or expiries for '{index_name}'. Skipping.")
            continue

        for expiry_date in expiries_to_track[short_index_name]:
            option_chain, underlying_instrument = broker.get_option_chain(index_name, expiry_date)

            if option_chain and underlying_instrument:
                underlying_price = broker.get_ltp(underlying_instrument['token'])
                if not underlying_price:
                    logging.error(f"Could not get initial LTP for {index_name}. Skipping this expiry.")
                    continue

                days_to_expiry = (expiry_date - date.today()).days + 1

                selected_options = select_strikes(
                    option_chain, underlying_price, RISK_FREE_RATE,
                    days_to_expiry
                )

                if selected_options:
                    all_selected_options.extend(selected_options)
                    broker.subscribe_and_map_instruments(selected_options, index_name, underlying_instrument)
                    engine.capture_baseline_greeks_for_index(index_name, selected_options, underlying_price)
                else:
                    logging.warning(f"No strikes selected for {index_name} on {expiry_date} based on Delta criteria.")
            else:
                logging.error(f"Could not fetch option chain for {index_name} on {expiry_date}.")

    broker.start_websocket()
    logging.info("WebSocket connection initiated. Allowing 2 seconds for initial ticks...")
    time.sleep(2)

    # Pre-populate LTP cache with a direct API call to avoid race condition
    tokens_to_fetch = [opt['token'] for opt in all_selected_options]
    if tokens_to_fetch:
        quotes = broker.get_quotes(tokens_to_fetch)
        if quotes and quotes['stat'] == 'Ok':
            for quote in quotes['values']:
                broker.ltp_data[quote['token']] = float(quote['lp'])
            logging.info(f"Pre-populated LTP for {len(quotes['values'])} instruments.")

    logging.info("Starting live updates to Excel.")
    schedule.every(UPDATE_INTERVAL_SECONDS).seconds.do(main_task, engine, excel_updater, broker, all_selected_options)

    try:
        while True:
            schedule.run_pending()
            time.sleep(1)
    except KeyboardInterrupt:
        logging.info("Shutdown signal received. Exiting gracefully.")
        sys.exit(0)
    except Exception as e:
        logging.critical(f"A critical error occurred in the main loop: {e}", exc_info=True)
        sys.exit(1)

if __name__ == "__main__":
    run_app()
