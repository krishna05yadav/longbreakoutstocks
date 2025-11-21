import xlwings as xw
import openpyxl
from datetime import datetime
import winsound
import platform

class ExcelUpdater:
    def __init__(self, indices, filename="Vibhore_Delta_Vega_Theta_Dashboard.xlsx", sheet_name="Live Strength Indicator"):
        self.filename = filename
        self.sheet_name = sheet_name
        self.indices = indices
        self.previous_state = None
        self._create_template()
        self.book = xw.Book(self.filename)
        self.sheet = self.book.sheets[self.sheet_name]

    def _create_template(self):
        """Creates the initial Excel file and sheet with headers."""
        try:
            openpyxl.load_workbook(self.filename)
        except FileNotFoundError:
            workbook = openpyxl.Workbook()
            sheet = workbook.active
            sheet.title = self.sheet_name
            headers = ["Index", "Vega Put", "Vega Call", "Theta Put", "Theta Call", "Delta Put", "Delta Call"]
            sheet.append(headers)
            for index in self.indices:
                sheet.append([index])
            workbook.save(self.filename)

    def update_dashboard(self, data_df):
        """Updates the Excel dashboard with the latest indicator data."""
        self.sheet.range('B2').value = data_df.values
        self.sheet.range('I1').value = f"Last updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        self._apply_conditional_formatting(data_df)
        self.previous_state = data_df.copy()

    def _apply_conditional_formatting(self, data_df):
        """Applies conditional formatting and state-change alerts."""
        for r_idx, row in enumerate(data_df.index, start=2):
            for c_idx, col in enumerate(data_df.columns, start=2):
                cell = self.sheet.range((r_idx, c_idx))
                value = data_df.loc[row, col]
                prev_value = self.previous_state.loc[row, col] if self.previous_state is not None else 0

                cell.color = None
                cell.api.Font.Bold = False
                cell.api.Font.Color = 0x000000

                if abs(value) < 10:
                    cell.color = (255, 255, 0)
                elif value >= 10:
                    cell.color = (0, 255, 0)
                    cell.api.Font.Bold = True
                    cell.api.Font.Color = 0xFFFFFF
                    if not (prev_value >= 10):
                        self._play_sound('bullish')
                elif value <= -10:
                    cell.color = (255, 0, 0)
                    cell.api.Font.Bold = True
                    cell.api.Font.Color = 0xFFFFFF
                    if not (prev_value <= -10):
                        self._play_sound('bearish')

    def _play_sound(self, sound_type):
        if platform.system() == "Windows":
            if sound_type == 'bullish':
                winsound.Beep(1000, 100)
            elif sound_type == 'bearish':
                winsound.Beep(500, 100)
