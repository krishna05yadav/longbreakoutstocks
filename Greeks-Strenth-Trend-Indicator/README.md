# Greeks Strength Trend Indicator

This is a Python application that calculates and displays the Vega-Theta-Delta Strength Indicator, as conceptualized by Vibhore Gupta, in a live-updating Excel dashboard. The application is built with a multi-broker architecture, with the initial implementation focused on the Shoonya (Finvasia) broker.

## Features

- **Live Data:** Real-time calculation of Vega, Theta, and Delta strength.
- **Excel Dashboard:** A live-updating Excel dashboard (`Vibhore_Delta_Vega_Theta_Dashboard.xlsx`) with conditional formatting.
- **Multi-Broker Architecture:** Designed to be easily extensible to other brokers like Dhan, Zerodha, etc.
- **Automated Login:** Supports TOTP-based two-factor authentication for Shoonya.
- **Sound Alerts:** Beep notifications when the indicator shows strong bullish or bearish signals.
- **Logging:** Daily log files to monitor the application's activity.

## Tech Stack

- Python 3.11+
- norenapi
- pandas
- numpy
- mibian
- xlwings
- openpyxl
- pyyaml
- schedule
- pyotp

## Setup and Installation

1.  **Clone the repository:**
    ```bash
    git clone <repository_url>
    cd Greeks-Strenth-Trend-Indicator
    ```

2.  **Create a virtual environment (recommended):**
    ```bash
    python -m venv venv
    source venv/bin/activate  # On Windows, use `venv\Scripts\activate`
    ```

3.  **Install the required dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

4.  **Configure your broker credentials:**
    - Open the `config/brokers.yaml` file.
    - Fill in your Shoonya (Finvasia) API credentials under the `shoonya` section. This includes your `user`, `password`, `vendor_code`, `api_key`, and `imei`.
    - **Important:** Add your TOTP secret key to the `totp_secret` field to enable automated login.

## How to Run

1.  **Make sure you have Excel installed on your system.**

2.  **Run the application from the root directory of the project:**
    ```bash
    python main.py
    ```

3.  **Follow the on-screen prompts:**
    - After a successful login, you will be prompted to press Enter to capture the baseline "Open Greeks" (typically done at 9:20 AM IST).

4.  **View the live dashboard:**
    - The application will automatically create and open the `Vibhore_Delta_Vega_Theta_Dashboard.xlsx` file.
    - The dashboard will start updating every 5 seconds with the live indicator values.

## Project Structure

```
Greeks-Strenth-Trend-Indicator/
├── main.py
├── config/
│   └── brokers.yaml
├── brokers/
│   ├── __init__.py
│   ├── base_broker.py
│   ├── shoonya_broker.py
│   └── placeholder_brokers.py
├── core/
│   ├── greek_calculator.py
│   ├── indicator_engine.py
│   └── strike_selector.py
├── excel/
│   └── excel_updater.py
├── utils/
│   ├── logger.py
│   └── helpers.py
├── logs/
├── requirements.txt
└── README.md
```
