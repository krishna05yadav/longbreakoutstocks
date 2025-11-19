import xlwings as xw
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
import pandas as pd
import datetime
import platform
if platform.system() == "Windows":
    import winsound

class ExcelUpdater:
    def __init__(self, filename="Vibhore_Delta_Vega_Theta_Dashboard.xlsx"):
        self.filename = filename
        self.book = None
        self.sheet = None
        self._create_template()

    def _create_template(self):
        try:
            self.book = xw.Book(self.filename)
            self.sheet = self.book.sheets['Live Strength Indicator']
        except FileNotFoundError:
            wb = Workbook()
            ws = wb.active
            ws.title = "Live Strength Indicator"
            ws.append(['Index', 'Vega Put', 'Vega Call', 'Theta Put', 'Theta Call', 'Delta Put', 'Delta Call'])
            for index in ['NIFTY', 'BANKNIFTY', 'FINNIFTY']:
                ws.append([index])
            ws['A9'] = "Last Updated:"
            wb.save(self.filename)
            self.book = xw.Book(self.filename)
            self.sheet = self.book.sheets['Live Strength Indicator']

    def update_data(self, data: pd.DataFrame):
        self.sheet.range('B2').value = data.values
        self.sheet.range('B9').value = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self._apply_formatting()

    def _apply_formatting(self):
        for row in range(2, 5):
            for col in range(2, 8):
                cell = self.sheet.range((row, col))
                value = cell.value
                if value is not None:
                    if abs(value) < 10:
                        cell.color = (255, 255, 0)  # Yellow
                        cell.font.bold = True
                        cell.font.color = (0, 0, 0) # Black
                    elif value >= 10:
                        cell.color = (0, 128, 0)  # Green
                        cell.font.bold = True
                        cell.font.color = (255, 255, 255) # White
                        if platform.system() == "Windows":
                            winsound.Beep(1000, 100) # Beep for bullish
                    elif value <= -10:
                        cell.color = (255, 0, 0)  # Red
                        cell.font.bold = True
                        cell.font.color = (255, 255, 255) # White
                        if platform.system() == "Windows":
                            winsound.Beep(500, 100) # Beep for bearish

    def close(self):
        self.book.save()
        self.book.close()
