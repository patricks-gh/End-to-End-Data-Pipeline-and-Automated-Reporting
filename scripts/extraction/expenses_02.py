import gspread
import polars as pl
from supabase import create_client, Client
import config
from datetime import datetime

ACCENT       = {"red": 0.263, "green": 0.380, "blue": 0.933}
HEADER_BLUE  = {"red": 0.286, "green": 0.478, "blue": 0.647}
DARK_TEXT    = {"red": 0.10,  "green": 0.10,  "blue": 0.13}
BORDER_LIGHT = {"red": 0.286, "green": 0.478, "blue": 0.647}
GRAY_BAND    = {"red": 0.96,  "green": 0.96,  "blue": 0.97}
WHITE        = {"red": 1.0,   "green": 1.0,   "blue": 1.0}
FONT         = "Inter"


def get_supabase_client() -> Client:
    return create_client(config.SUPABASE_URL, config.SUPABASE_KEY)


def get_or_create_worksheet(sh: gspread.Spreadsheet, total_rows: int) -> gspread.Worksheet:
    try:
        ws = sh.worksheet(config.EXPENSES02_HISTORY_TAB_NAME)
        ws.resize(rows=total_rows + 1)
        return ws
    except gspread.exceptions.WorksheetNotFound:
        return sh.add_worksheet(title=config.EXPENSES02_HISTORY_TAB_NAME, rows=str(total_rows + 1), cols="5")


def prepare_timeline_data(df: pl.DataFrame):
    if df["date"].dtype == pl.String:
        df = df.with_columns(pl.col("date").str.to_date())

    df = df.sort("date", descending=True)
    grid, section_map = [], []
    curr_idx = 1

    for date_val in df["date"].unique().sort(descending=True):
        day_data = df.filter(pl.col("date") == date_val)
        daily_total = day_data["amount"].sum()

        grid.append([date_val.strftime("%A, %b %d, %Y"), "", "", "", f"${daily_total:,.2f}"])
        section_map.append({"idx": curr_idx, "type": "date_header"})
        curr_idx += 1

        for row in day_data.to_dicts():
            grid.append([
                row.get("transaction_id", ""),
                str(row.get("date", "")),
                float(row.get("amount", 0)),
                row.get("description", ""),
                row.get("sent_by", "")
            ])
            section_map.append({"idx": curr_idx, "type": "expense_row"})
            curr_idx += 1

    return grid, section_map, curr_idx


def style_global_and_grid(sheet_id: int):
    return [
        {
            "updateSheetProperties": {
                "properties": {
                    "sheetId": sheet_id,
                    "gridProperties": {"hideGridlines": True, "frozenRowCount": 1}
                },
                "fields": "gridProperties.hideGridlines,gridProperties.frozenRowCount"
            }
        },
        {
            "repeatCell": {
                "range": {"sheetId": sheet_id, "startColumnIndex": 0, "endColumnIndex": 5},
                "cell": {
                    "userEnteredFormat": {
                        "backgroundColor": WHITE,
                        "textFormat": {
                            "fontFamily": FONT,
                            "fontSize": 9,
                            "foregroundColor": DARK_TEXT,
                            "bold": False
                        },
                        "verticalAlignment": "MIDDLE",
                        "padding": {"top": 10, "bottom": 10, "left": 16, "right": 16}
                    }
                },
                "fields": "userEnteredFormat(backgroundColor,textFormat,verticalAlignment,padding)"
            }
        }
    ]


def style_main_header(sheet_id: int):
    """White bg, #497AA5 text, no border."""
    return [
        {
            "repeatCell": {
                "range": {"sheetId": sheet_id, "startRowIndex": 0, "endRowIndex": 1},
                "cell": {
                    "userEnteredFormat": {
                        "backgroundColor": WHITE,
                        "textFormat": {
                            "fontFamily": FONT,
                            "fontSize": 10,
                            "foregroundColor": HEADER_BLUE,
                            "bold": True
                        },
                        "horizontalAlignment": "LEFT",
                        "verticalAlignment": "MIDDLE"
                    }
                },
                "fields": "userEnteredFormat(backgroundColor,textFormat,horizontalAlignment,verticalAlignment)"
            }
        }
    ]


def style_date_header(sheet_id: int, r_idx: int):
    """Gray band, black text, #497AA5 bottom border only."""
    return [
        {
            "mergeCells": {
                "range": {"sheetId": sheet_id, "startRowIndex": r_idx, "endRowIndex": r_idx + 1, "startColumnIndex": 0, "endColumnIndex": 4},
                "mergeType": "MERGE_ALL"
            }
        },
        {
            "repeatCell": {
                "range": {"sheetId": sheet_id, "startRowIndex": r_idx, "endRowIndex": r_idx + 1, "startColumnIndex": 0, "endColumnIndex": 5},
                "cell": {
                    "userEnteredFormat": {
                        "backgroundColor": GRAY_BAND,
                        "textFormat": {
                            "fontFamily": FONT,
                            "fontSize": 10,
                            "bold": True,
                            "foregroundColor": DARK_TEXT
                        },
                        "horizontalAlignment": "LEFT",
                        "verticalAlignment": "MIDDLE"
                    }
                },
                "fields": "userEnteredFormat(backgroundColor,textFormat,horizontalAlignment,verticalAlignment)"
            }
        },
        {
            "repeatCell": {
                "range": {"sheetId": sheet_id, "startRowIndex": r_idx, "endRowIndex": r_idx + 1, "startColumnIndex": 4, "endColumnIndex": 5},
                "cell": {
                    "userEnteredFormat": {
                        "horizontalAlignment": "RIGHT",
                        "textFormat": {
                            "fontFamily": FONT,
                            "fontSize": 10,
                            "bold": True,
                            "foregroundColor": DARK_TEXT
                        }
                    }
                },
                "fields": "userEnteredFormat(horizontalAlignment,textFormat)"
            }
        },
        {
            "updateBorders": {
                "range": {"sheetId": sheet_id, "startRowIndex": r_idx, "endRowIndex": r_idx + 1, "startColumnIndex": 0, "endColumnIndex": 5},
                "bottom": {"style": "SOLID", "width": 1, "color": BORDER_LIGHT},
                "top": {"style": "NONE"},
                "left": {"style": "NONE"},
                "right": {"style": "NONE"}
            }
        }
    ]


def style_expense_row(sheet_id: int, r_idx: int):
    """White row, uniform Inter 9, bold only on amount, no borders."""
    return [
        {
            "repeatCell": {
                "range": {"sheetId": sheet_id, "startRowIndex": r_idx, "endRowIndex": r_idx + 1, "startColumnIndex": 2, "endColumnIndex": 3},
                "cell": {
                    "userEnteredFormat": {
                        "numberFormat": {"type": "NUMBER", "pattern": "$* #,##0.00"},
                        "horizontalAlignment": "RIGHT",
                        "textFormat": {
                            "fontFamily": FONT,
                            "fontSize": 9,
                            "bold": True,
                            "foregroundColor": DARK_TEXT
                        }
                    }
                },
                "fields": "userEnteredFormat(numberFormat,horizontalAlignment,textFormat)"
            }
        }
    ]


def sync_history_view() -> int:
    sb = get_supabase_client()
    resp = (
        sb.schema(config.EXPENSES_SCHEMA)
        .table(config.EXPENSES_COMBINED_TABLE)
        .select("transaction_id, date, amount, description, sent_by")
        .ilike("transaction_id", f"{config.EXPENSES02_PREFIX}%")
        .execute()
    )

    if not resp.data:
        return 0

    df = pl.DataFrame(resp.data)
    grid, section_map, total_rows = prepare_timeline_data(df)
    main_headers = ["TRANSACTION ID", "DATE", "AMOUNT", "DESCRIPTION", "SENT BY"]

    gc = gspread.service_account(filename=str(config.shared_root / config.GOOGLE_SERVICE_ACCOUNT))
    sh = gc.open_by_key(config.GOOGLE_SHEET_ID)
    ws = get_or_create_worksheet(sh, total_rows)

    ws.batch_clear(["A:E"])
    ws.update("A1", [main_headers] + grid, value_input_option="USER_ENTERED")

    all_requests = []
    all_requests.extend(style_global_and_grid(ws.id))
    all_requests.extend(style_main_header(ws.id))

    for item in section_map:
        if item["type"] == "date_header":
            all_requests.extend(style_date_header(ws.id, item["idx"]))
        else:
            all_requests.extend(style_expense_row(ws.id, item["idx"]))

    all_requests.append({
        "autoResizeDimensions": {
            "dimensions": {"sheetId": ws.id, "dimension": "COLUMNS", "startIndex": 0, "endIndex": 5}
        }
    })

    all_requests.append({
        "updateDimensionProperties": {
            "range": {
                "sheetId": ws.id,
                "dimension": "COLUMNS",
                "startIndex": 2,
                "endIndex": 3
            },
            "properties": {"pixelSize": 135},
            "fields": "pixelSize"
        }
    })

    sh.batch_update({"requests": all_requests})
    return len(df)


if __name__ == "__main__":
    sync_history_view()