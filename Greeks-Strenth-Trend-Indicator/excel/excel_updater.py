import xlwings as xw
import openpyxl
from datetime import datetime
import winsound
import platform

class ExcelUpdater:
    def __init__(self, indices, filename="Vibhore_Delta_Vega_Theta_Dashboard.xlsx"):
        self.filename = filename
        self.strength_sheet_name = "Live Strength Indicator"
        self.option_chain_sheet_name = "Option Chain"
        self.indices = indices
        self.previous_state = None
        self._create_template()
        self.book = xw.Book(self.filename)
        self.strength_sheet = self.book.sheets[self.strength_sheet_name]
        self.option_chain_sheet = self.book.sheets[self.option_chain_sheet_name]

    def _create_template(self):
        """Creates the initial Excel file and sheets with headers."""
        try:
            wb = openpyxl.load_workbook(self.filename)
        except FileNotFoundError:
            wb = openpyxl.Workbook()
            # Remove the default sheet
            if "Sheet" in wb.sheetnames:
                wb.remove(wb["Sheet"])

        if self.strength_sheet_name not in wb.sheetnames:
            strength_sheet = wb.create_sheet(self.strength_sheet_name)
            headers = ["Index", "Vega Put", "Vega Call", "Theta Put", "Theta Call", "Delta Put", "Delta Call"]
            strength_sheet.append(headers)
            for index in self.indices:
                strength_sheet.append([index])

        if self.option_chain_sheet_name not in wb.sheetnames:
            oc_sheet = wb.create_sheet(self.option_chain_sheet_name)
            oc_headers = ["Symbol", "Type", "Strike", "LTP", "Volume", "Open Interest", "Delta", "Theta", "Vega"]
            oc_sheet.append(oc_headers)

        wb.save(self.filename)

    def update_dashboard(self, strength_df, option_chain_df):
        """Updates both the strength and option chain dashboards."""
        # Update Strength Indicator
        self.strength_sheet.range('B2').value = strength_df.values
        self.strength_sheet.range('I1').value = f"Last updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        self._apply_conditional_formatting(strength_df)
        self.previous_state = strength_df.copy()

        # Update Option Chain
        if not option_chain_df.empty:
            self.option_chain_sheet.clear_contents()
            self.option_chain_sheet.range('A1').value = option_chain_df

    def _apply_conditional_formatting(self, data_df):
        """Applies conditional formatting and state-change alerts."""
        if data_df.empty:
            return  # Don't try to format an empty dataframe

        for r_idx, row in enumerate(data_df.index, start=2):
            for c_idx, col in enumerate(data_df.columns, start=2):
                cell = self.strength_sheet.range((r_idx, c_idx))
                value = data_df.at[row, col]
                prev_value = self.previous_state.at[row, col] if self.previous_state is not None else 0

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
