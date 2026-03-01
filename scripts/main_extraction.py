'''
DATA EXTRACTION PIPELINE (MAIN)
------------------------------
Central orchestrator for pulling processed data FROM Supabase back TO Google Sheets.

KEY NOTES:
- Data Flow: Supabase (View) -> Polars (Transform) -> Google Sheets (Load).
- Orchestration: One failure won't kill the whole run.
- Statistics: Tracks row counts, sync duration, and destination sheet.
'''

import sys
import os
import time
import config
from output_logging import setup_logging

sys.path.append(str(config.shared_root))

log_file_path = setup_logging('main_extractions')

from extraction.expenses_all import sync_data as sync_expenses_all
from extraction.expenses_01 import sync_history_view as sync_expenses_01_history
from extraction.expenses_02 import sync_history_view  as sync_expenses_02_history
from extraction.invoices_01 import sync_history_view as sync_invoices_01_history

def run_extraction_task(name, sync_func, destination):
    width = 90
    start_time = time.time()
    
    print(f"\n{'-'*width}")
    print(f" PROCESS: {name.upper()} ")
    print(f"{'-'*width}")
    
    try:
        row_count = sync_func() 
        
        if row_count is not None:
            duration = round(time.time() - start_time, 2)
            print(f"STATUS: Synced {row_count} rows to {destination} in {duration}s")
            return row_count
        else:
            print(f"STATUS: Skipped (No data to sync)")
            return 0
            
    except Exception as e:
        print(f"STATUS: ERROR - {str(e)}")
        return None

def main():
    width = 90
    total_start = time.time()
    
    print(f"\n{'-' * width}")
    print(f"{' DATA EXTRACTION STARTED '.center(width, '-')}")
    print(f"{'-' * width}")


    tasks = [
        ("Latest Expenses Combined", sync_expenses_all, config.EXPENSES_ALL_TAB_NAME),
        ("Expenses 1.0 History", sync_expenses_01_history, config.EXPENSES01_HISTORY_TAB_NAME),
        ("Expenses 2.0 History", sync_expenses_02_history, config.EXPENSES02_HISTORY_TAB_NAME),
        ("Invoices 1.0 History", sync_invoices_01_history, config.INVOICES01_HISTORY_TAB_NAME)
    ]

    results = []
    for name, func, target in tasks:
        results.append(run_extraction_task(name, func, target))

    print(f"\n{'-' * width}")
    print(f"{' DATA EXTRACTION FINISHED '.center(width, '-')}")
    print(f"{'-' * width}")

    total_duration = round(time.time() - total_start, 2)
    successful_tasks = [r for r in results if r is not None]
    total_rows = sum(filter(None, results))
    
    print(f"STATISTICS:")
    print(f"- Total Time: {total_duration}s")
    print(f"- Tasks: {len(successful_tasks)}/{len(tasks)} syncs completed")
    print(f"- Total Rows Exported: {total_rows}")

    relative_path = log_file_path.relative_to(config.shared_root) if 'shared_root' in dir(config) else log_file_path
    clean_path = str(relative_path).replace("\\", "/")

    print(f"\n{'='*width}")
    print(f" LOG SAVED TO: {clean_path} ".center(width, ' '))
    print(f"{'='*width}\n")

if __name__ == '__main__':
    main()