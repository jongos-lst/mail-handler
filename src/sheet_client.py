import logging
from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials

logger = logging.getLogger(__name__)

class SheetsClient:
    def __init__(self, credentials: Credentials, spreadsheet_id: str):
        self.service = build("sheets", "v4", credentials=credentials, cache_discovery=False)
        self.spreadsheet_id = spreadsheet_id

    def append_row(self, tab_name: str, values: list):
        """Appends a row of data to the specified tab."""
        range_name = f"'{tab_name}'!A1"
        body = {"values": [values]}
        
        try:
            self.service.spreadsheets().values().append(
                spreadsheetId=self.spreadsheet_id,
                range=range_name,
                valueInputOption="USER_ENTERED",
                insertDataOption="INSERT_ROWS",
                body=body
            ).execute()
            logger.info(f"Successfully appended data to sheet: {tab_name}")
        except Exception as e:
            logger.error(f"Failed to append row to {tab_name}: {e}")
            raise