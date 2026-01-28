import datetime as dt
import gspread

from .settings import get_env, get_json_env


HEADERS = [
    "date",
    "type",
    "amount",
    "currency",
    "category",
    "description",
    "source",
    "user_id",
    "raw_text",
    "receipt_url",
    "receipt_text",
    "created_at",
]


class SheetsClient:
    def __init__(self) -> None:
        self.sheet_id = get_env("GOOGLE_SHEETS_ID", required=True)
        self.creds_file = get_env("GOOGLE_SHEETS_CREDENTIALS_FILE")
        self.creds_json = get_json_env("GOOGLE_SHEETS_CREDENTIALS_JSON")

    def _get_gspread_client(self) -> gspread.Client:
        if self.creds_json:
            return gspread.service_account_from_dict(self.creds_json)
        if self.creds_file:
            return gspread.service_account(filename=self.creds_file)
        raise RuntimeError("Missing Google Sheets credentials in env vars")

    def _get_worksheet(self) -> gspread.Worksheet:
        client = self._get_gspread_client()
        sheet = client.open_by_key(self.sheet_id)
        ws = sheet.sheet1
        headers = ws.row_values(1)
        if not headers:
            ws.insert_row(HEADERS, 1)
        return ws

    def append_transaction(self, row: dict) -> None:
        ws = self._get_worksheet()
        ordered = [row.get(h, "") for h in HEADERS]
        ws.append_row(ordered, value_input_option="USER_ENTERED")

    def read_transactions(self) -> list[dict]:
        ws = self._get_worksheet()
        return ws.get_all_records()


def today_iso() -> str:
    return dt.date.today().isoformat()
