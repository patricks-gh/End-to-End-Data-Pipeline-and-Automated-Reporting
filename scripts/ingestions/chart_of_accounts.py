import gspread
import polars as pl
from pathlib import Path
from pydantic import ValidationError
import config
from models.chart_of_accounts import ChartOfAccountsRow

def print_divider(title: str):
    print(f"\n{'-'*90}")
    print(f" PROCESS: {title.upper()} ")
    print(f"{'-'*90}")

def get_worksheet() -> gspread.Worksheet:
    creds_path = config.shared_root / config.GOOGLE_SERVICE_ACCOUNT
    gc = gspread.service_account(filename=str(creds_path))
    sh = gc.open_by_key(config.GOOGLE_SHEET_ID)

    try:
        ws = sh.worksheet(config.COA_TAB_NAME)
        print(f'Successfully connected to sheet: {sh.title} | Tab Name: {config.COA_TAB_NAME}')
        return ws
    except gspread.exceptions.WorksheetNotFound:
        available = [ws.title for ws in sh.worksheets()]
        raise ValueError(f'Tab Name: {config.COA_TAB_NAME} not found, available: {available}')

def validate_coa_data(raw_records: list[dict]):
    validated_data = []
    error_logs = []
    
    log_columns = [
        'account_code', 'account_name', 'account_description', 
        'account_parent', 'account_main_category', 'account_sub_category', 
        'account_coa_category', 'account_in_expense_dashboard', 'account_dup_code'
    ]
    
    for i, record in enumerate(raw_records):
        row_number = i + 2
        try:
            obj = ChartOfAccountsRow(**record)
            validated_data.append(obj.model_dump(mode='json'))
        except ValidationError as e:
            row_values = " | ".join([f'{col}: {record.get(col, "MISSING")}' for col in log_columns])
            clean_errors = "; ".join([f"{err['loc'][0]}: {err['msg']}" for err in e.errors()])

            log_entry = (
                f'(ROW {row_number}) '
                f'DATA: {row_values}\n'
                f'ERROR: {clean_errors}\n'
                f"{'-'*100}\n"
            )
            error_logs.append(log_entry)
            
    return validated_data, error_logs

def write_ingestion_logs(error_logs: list[str]):
    if not error_logs:
        return
        
    config.log_path_dir.mkdir(exist_ok=True)
    log_file = config.log_path_dir / 'coa_ingestion.logs' 

    with open(log_file, 'w', encoding='utf-8') as f:
        f.writelines(error_logs)
        
    print(f'Errors have been encountered, please check {Path(*log_file.parts[-2:])} for more details.')
 
def get_validated_data(): 
    print_divider("chart of accounts")

    worksheet = get_worksheet()

    raw_records = worksheet.get_all_records()
    if not raw_records:
        print("No records found in sheet.")
        return pl.DataFrame()

    validated_data, error_logs = validate_coa_data(raw_records)

    write_ingestion_logs(error_logs)

    if not validated_data:
        print('No valid data found.')
        return pl.DataFrame()

    print(f"Validation complete. {len(validated_data)} rows cleared.")
    return pl.DataFrame(validated_data)