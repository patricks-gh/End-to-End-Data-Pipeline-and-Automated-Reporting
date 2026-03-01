import os
from pathlib import Path
from dotenv import load_dotenv

this_script = Path(__file__).resolve()
shared_root = this_script.parents[3] 
project_root = this_script.parents[1]
log_path_dir = project_root / 'logs' 
dotenv_path = shared_root / 'keys' / '.env'

if not dotenv_path.exists():
    raise FileNotFoundError(f'Unable to find .env at: {dotenv_path}')

load_dotenv(dotenv_path)


GOOGLE_SERVICE_ACCOUNT = os.getenv('GOOGLE_API_SERVICE_ACCOUNT')
GOOGLE_SHEET_ID = os.getenv('COA_GOOGLE_SHEET_ID')

COA_TAB_NAME = os.getenv('COA_TAB_NAME')
EXPENSES02_TAB_NAME = os.getenv('EXPENSES02_TAB_NAME')
EXPENSES01_TAB_NAME = os.getenv('EXPENSES01_TAB_NAME')
INVOICES01_TAB_NAME = os.getenv('INVOICES01_TAB_NAME')
RECURRING01_TAB_NAME = os.getenv('RECURRING01_TAB_NAME')
EXPENSES_ALL_TAB_NAME = os.getenv('EXPENSES_ALL_TAB_NAME')
EXPENSES01_HISTORY_TAB_NAME = os.getenv('EXPENSES01_HISTORY_TAB_NAME')
EXPENSES02_HISTORY_TAB_NAME = os.getenv('EXPENSES02_HISTORY_TAB_NAME')
INVOICES01_HISTORY_TAB_NAME = os.getenv('INVOICES01_HISTORY_TAB_NAME')

IMGBB_API_KEY = os.getenv('IMGBB_API_KEY')

SUPABASE_URL = os.getenv('SUPABASE_URL')
SUPABASE_KEY = os.getenv('SUPABASE_SERVICE_ROLE_KEY')
EXPENSES_SCHEMA = os.getenv('EXPENSES_SCHEMA')
EXPENSES_COMBINED_TABLE = os.getenv('EXPENSES_COMBINED_TABLE')
EXPENSES02_PREFIX = os.getenv('EXPENSES02_PREFIX')
INVOICES01_PREFIX = os.getenv('INVOICES01_PREFIX')
EXPENSES01_PREFIX = os.getenv('EXPENSES01_PREFIX')