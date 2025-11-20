# Greeks Strength Trend Indicator

This project provides a real-time, multi-broker implementation of Vibhore Gupta's Vega-Theta-Delta Strength Indicator, displayed in a live-updating Excel dashboard.

## Features

- **Multi-Broker Architecture:** Designed for scalability, with Shoonya (Finvasia) as the first fully implemented broker.
- **Live Excel Dashboard:** Real-time updates to an Excel file with conditional formatting.
- **Accurate Greek Calculation:** Utilizes the `mibian` library for fast and accurate Black-Scholes calculations.
- **Configurable:** Easily configure your broker API keys in a `brokers.yaml` file.
- **Robust:** Includes features like WebSocket auto-reconnect and graceful shutdown.

## Tech Stack

- Python 3.11+
- norenapi (Shoonya SDK)
- pandas, numpy
- mibian
- xlwings, openpyxl
- pyyaml
- schedule
- winsound

## Setup

1. **Clone the repository:**
   ```bash
   git clone <repository-url>
   cd Greeks-Strenth-Trend-Indicator
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure Shoonya API keys:**
   - Open `config/brokers.yaml` and enter your Shoonya credentials. The file should look like this:
     ```yaml
     shoonya:
       user_id: "YOUR_USER_ID"
       password: "YOUR_PASSWORD"
       api_key: "YOUR_API_KEY"
       vendor_code: "YOUR_VENDOR_CODE"
       totp_secret: "" # Optional: Add your TOTP secret key for fully automated login
       host: "https://api.shoonya.com/NorenWClientTP/"
       websocket: "wss://api.shoonya.com/NorenWSTP/"
     ```
   - **TOTP Handling:** If you have TOTP enabled on your account, you have two options:
     - **Automated:** Paste your TOTP secret key into the `totp_secret` field. The application will automatically generate the code for you.
     - **Manual:** Leave the `totp_secret` field blank. The application will prompt you to manually enter the TOTP from your authenticator app each time you run it.

4. **Run the application:**
   ```bash
   python main.py
   ```

## Disclaimer

This tool is for educational purposes only. Trading in the stock market involves risk. The author is not responsible for any financial losses.
