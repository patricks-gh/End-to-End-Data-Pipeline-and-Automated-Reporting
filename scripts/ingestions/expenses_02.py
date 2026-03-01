import gspread
import polars as pl
from pathlib import Path
from pydantic import ValidationError 
import config
from models.expenses_02 import Expenses02Row

def print_divider(title: str):
    print(f'\n{'-'*90}')
    print(f' PROCESS: {title.upper()} ')
    print(f'{'-'*90}')

def get_worksheet() -> gspread.Worksheet:
    creds_path = config.shared_root / config.GOOGLE_SERVICE_ACCOUNT
    gc = gspread.service_account(filename=str(creds_path))
    sh = gc.open_by_key(config.GOOGLE_SHEET_ID)
    
    try:
        ws = sh.worksheet(config.EXPENSES02_TAB_NAME)
        print(f'Succesfully connected to sheet: {sh.title} | Tab Name: {config.EXPENSES02_TAB_NAME}')
        return ws
    except gspread.exceptions.WorksheetNotFound:
        available = [w.title for w in sh.worksheets()]
        raise ValueError(f'Tab not found. Available: {available}')

def sanitize_record(record: dict) -> dict:
    amt = str(record.get('expense_amount', '0')).replace('$', '').replace(',', '').strip()
    record['expense_amount'] = amt if amt else '0'
    record['account_code'] = str(record.get('account_code', '0')).strip()
    
    for date_field in ['expense_record_date', 'expense_date']:
        if not str(record.get(date_field, '')).strip():
            record[date_field] = None
            
    return record

def validate_sheet_data(raw_records: list[dict]):
    validated_data = []
    error_logs = []
    log_cols = ['expense_record_date','expense_date','account_code','expense_description','expense_amount','expense_sender']

    for i, raw_record in enumerate(raw_records):
        row_number = i + 2 
        record = sanitize_record(raw_record)

        try:
            obj = Expenses02Row(**record)
            validated_data.append(obj.model_dump(mode='json'))
        except ValidationError as e:
            row_values = ' | '.join([f'{col}: {record.get(col,'MISSING')}' for col in log_cols])
            clean_errors = '; '.join([f'{err['loc'][0]}: {err['msg']}' for err in e.errors()])
            error_logs.append(f'(ROW {row_number}) DATA: {row_values}\nERROR: {clean_errors}\n{'-'*100}\n')
            
    return validated_data, error_logs

def write_ingestion_logs(error_logs: list[str]):
    if not error_logs:
        return
    config.log_path_dir.mkdir(exist_ok=True)
    log_file = config.log_path_dir / 'expenses_ingestion.logs'
    with open(log_file, 'w', encoding='utf-8') as f:
        f.writelines(error_logs)
    print(f'NOTE: {len(error_logs)} validation errors found. Check logs/expenses_ingestion.logs')

def add_transaction_ids(df: pl.DataFrame) -> pl.DataFrame:
    return df.with_columns(
        pl.int_range(2, df.height + 2)
        .map_elements(lambda x: f'EXP02-LN-{x:06d}', return_dtype=pl.String)
        .alias('expense_transaction_id')
    )

def get_validated_data():
    print_divider('expenses ingestion')

    worksheet = get_worksheet()
    raw_records = worksheet.get_all_records()
    if not raw_records:
        print('Sheet is empty.')
        return pl.DataFrame()

    validated_data, error_logs = validate_sheet_data(raw_records)
    write_ingestion_logs(error_logs)

    if not validated_data:
        print('No valid data found to process.')
        return pl.DataFrame()

    print(f'Validation complete. {len(validated_data)} rows cleared.')
    
    df = pl.DataFrame(validated_data)
    return add_transaction_ids(df)