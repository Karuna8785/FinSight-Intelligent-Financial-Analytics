# FinSight-Intelligent-Financial-Analytics
financial intelligence platform that helps financial institutions and businesses analyze transactions, identify suspicious payments, monitor financial performance and understand spending patterns.Its main focus is financial data intelligence and fraud analytics.

## Running the website

The React frontend is available at:

- **Website:** http://127.0.0.1:3000
- **API:** http://127.0.0.1:8000
- **Interactive API documentation:** http://127.0.0.1:8000/docs

Start the backend and frontend from separate terminals:

```powershell
cd backend
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

```powershell
cd frontend
cmd.exe /d /c "npm install && npm run dev"
```

Demo analyst login:

- Email: `analyst@finsight.local`
- Password: `FinSightAnalyst!2026`
