@echo off
echo Installing PyInstaller...
python -m pip install pyinstaller --quiet

echo.
echo Building GST Reconciliation .exe...
python -m PyInstaller --noconfirm --onedir ^
  --collect-all streamlit ^
  --name "GST_Reconciliation" ^
  --add-data "app.py;." ^
  --add-data "config.py;." ^
  --add-data "main_pipeline.py;." ^
  --add-data "bank_parser.py;." ^
  --add-data "email_matcher.py;." ^
  --add-data "invoice_mapper.py;." ^
  --add-data "sales_writer.py;." ^
  --add-data "sheets_client.py;." ^
  --add-data "exception_handler.py;." ^
  --add-data "utils;utils" ^
  --hidden-import streamlit.runtime.scriptrunner.magic_funcs ^
  --hidden-import google.oauth2.service_account ^
  --hidden-import googleapiclient.discovery ^
  --hidden-import gspread ^
  launcher.py

echo.
echo Done! Your app is at: dist\GST_Reconciliation\GST_Reconciliation.exe
pause
