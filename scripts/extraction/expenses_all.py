import gspread
import polars as pl
from supabase import create_client, Client
import config
from datetime import datetime, timedelta, timezone

def get_supabase_client() -> Client:
    return create_client(config.SUPABASE_URL, config.SUPABASE_KEY)

def get_worksheet() -> gspread.Worksheet:
    creds_path = config.shared_root / config.GOOGLE_SERVICE_ACCOUNT
    gc = gspread.service_account(filename=str(creds_path))
    sh = gc.open_by_key(config.GOOGLE_SHEET_ID)
    try:
        return sh.worksheet(config.EXPENSES_ALL_TAB_NAME)
    except gspread.exceptions.WorksheetNotFound:
        available = [w.title for w in sh.worksheets()]
        raise ValueError(f"Tab '{config.EXPENSES_ALL_TAB_NAME}' not found. Available: {available}")

def sync_data() -> int:
    sb = get_supabase_client()
    response = (
        sb.schema(config.EXPENSES_SCHEMA)
          .table(config.EXPENSES_COMBINED_TABLE)
          .select("*")
          .execute()
    )
    
    if not response.data:
        return 0
        
    df = pl.DataFrame(response.data)
    
    pst_now = datetime.now(timezone.utc) - timedelta(hours=8)
    current_ts = pst_now.strftime("%Y-%m-%d %H:%M:%S")
    
    df = df.with_columns(
        pl.lit(current_ts).alias("extracted_at")
    )
    
    df = df.fill_null("")
    
    headers = df.columns
    data_to_push = [headers] + df.to_numpy().tolist()
    
    ws = get_worksheet()
    
    ws.batch_clear(['A:ZZ'])
    ws.update('A1', data_to_push, value_input_option='USER_ENTERED')
    
    num_rows = len(data_to_push)
    num_cols = len(headers)
    sheet_id = ws.id
    
    midnight_blue = {"red": 0.05, "green": 0.10, "blue": 0.25} 
    white = {"red": 1.0, "green": 1.0, "blue": 1.0}
    dark_grey = {"red": 0.2, "green": 0.2, "blue": 0.2}
    
    requests = [
        {
            "repeatCell": {
                "range": {
                    "sheetId": sheet_id,
                    "startRowIndex": 0,
                    "endRowIndex": num_rows,
                    "startColumnIndex": 0,
                    "endColumnIndex": num_cols
                },
                "cell": {
                    "userEnteredFormat": {
                        "textFormat": {
                            "fontFamily": "Roboto",
                            "fontSize": 10,
                            "foregroundColor": dark_grey
                        },
                        "horizontalAlignment": "LEFT",
                        "verticalAlignment": "MIDDLE",
                        "padding": {
                            "top": 8,
                            "bottom": 8,
                            "left": 12,
                            "right": 12
                        }
                    }
                },
                "fields": "userEnteredFormat(textFormat,horizontalAlignment,verticalAlignment,padding)"
            }
        },
        {
            "repeatCell": {
                "range": {
                    "sheetId": sheet_id,
                    "startRowIndex": 0,
                    "endRowIndex": 1,
                    "startColumnIndex": 0,
                    "endColumnIndex": num_cols
                },
                "cell": {
                    "userEnteredFormat": {
                        "backgroundColor": midnight_blue,
                        "textFormat": {
                            "fontFamily": "Roboto",
                            "fontSize": 11,
                            "bold": True,
                            "foregroundColor": white
                        },
                        "horizontalAlignment": "LEFT",
                        "verticalAlignment": "MIDDLE",
                        "padding": {
                            "top": 8,
                            "bottom": 8,
                            "left": 12,
                            "right": 12
                        }
                    }
                },
                "fields": "userEnteredFormat(backgroundColor,textFormat,horizontalAlignment,verticalAlignment,padding)"
            }
        },
        {
            "updateSheetProperties": {
                "properties": {
                    "sheetId": sheet_id,
                    "gridProperties": {
                        "frozenRowCount": 1
                    }
                },
                "fields": "gridProperties.frozenRowCount"
            }
        },
        {
            "autoResizeDimensions": {
                "dimensions": {
                    "sheetId": sheet_id,
                    "dimension": "COLUMNS",
                    "startIndex": 0,
                    "endIndex": num_cols
                }
            }
        }
    ]
    
    ws.spreadsheet.batch_update({"requests": requests})
    
    return len(df)