'''
REPORTING & DASHBOARD GENERATION (MAIN)
---------------------------------------
This is the central orchestrator the "front-end" presentation within Google Sheets.

KEY NOTES:
- Dashboard as Code: Instead of manual charting, this script treats GSheets 
  as a UI canvas, using the batch_update API to control layouts, colors (RGB), 
  and cell dimensions programmatically.
  
- Hybrid Visualization: 
    1. Direct Grid Logic: Renders complex, styled tables (e.g., Expense Breakdowns) 
       directly into cells with alternating row colors and custom number formats.
    2. Infographic Display: Uses Plotly to generate high-fidelity Donut and Bar 
       charts, which are hosted via ImgBB and injected back into the sheet 
       using the =IMAGE() function for a "SaaS-like" dashboard feel.

- Data Source: pulls data directly from Supabase, ensuring reports always reflect the most recent ingestion run.

- Additional: Uses a wrapper (run_report) to ensure that if one report fails 
  (e.g., an API timeout or plotting error), the remaining dashboard updates 
  continue uninterrupted.
'''

import sys
import time
import config
from output_logging import setup_logging
from reporting.expenses_overall import generate_expenses_overall_report as expenses_overall_report
from reporting.expenses_02 import generate_executive_pulse as expenses_02_report

sys.path.append(str(config.shared_root))
log_file_path = setup_logging('main_reporting')

def run_report(name, func):
    width = 90
    start_time = time.time()
    print(f"\n{'-'*width}\nREPORT: {name.upper()}\n{'-'*width}")
    try:
        if func():
            elapsed = round(time.time() - start_time, 2)
            print(f"STATUS: DEPLOYED in {elapsed}s")
            return 1
    except Exception as e:
        print(f"STATUS: FAILED - {str(e)}")
        return 0

def main():
    print(f"\n{'-'*90}\n{' STATUS: EXPENSES DASHBOARD HAS STARTED  '.center(90, '-')}\n{'#'*90}")
    
    run_report("EXPENSES OVERALL 1.0", expenses_overall_report)
    run_report("EXPENSES 2.0 REPORT", expenses_02_report)

    log_display = log_file_path.relative_to(config.shared_root) if hasattr(config, 'shared_root') else log_file_path
    print(f"\n{'='*90}\n LOG: {log_display}")

if __name__ == '__main__':
    main()