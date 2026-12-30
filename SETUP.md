# VinnuOS local setup (Windows)

This starter has a React + Vite frontend and a FastAPI backend. The backend talks to **SQL Server** through Microsoft's ODBC Driver. SSMS is the app for administering SQL Server; it is not the database server itself.

## 1. Install the prerequisites

1. Install Node.js (LTS) from [nodejs.org](https://nodejs.org/). It includes npm.
2. Install Python 3.11 or newer from [python.org](https://www.python.org/downloads/). During setup, enable **Add Python to PATH**.
3. Install SQL Server Express or Developer (Database Engine Services) if a SQL Server database engine is not already installed. SSMS alone cannot host a database. In SQL Server Configuration Manager, confirm the SQL Server service is running. Express commonly uses the instance name `SQLEXPRESS`.
4. Install Microsoft's [ODBC Driver 18 for SQL Server](https://learn.microsoft.com/en-us/sql/connect/odbc/download-odbc-driver-for-sql-server). The driver name in the config must match the installed driver.
5. Open PowerShell in this workspace and check `node --version`, `npm.cmd --version`, and `py --version`. On this computer, `npm` is blocked by the PowerShell script policy, so use `npm.cmd` in PowerShell commands below.

## 2. Create the database in SSMS

1. Open SSMS and connect to your local Database Engine. Try `localhost\SQLEXPRESS` for SQL Server Express or `localhost` for a default local instance. Choose **Windows Authentication** if that is how you installed it.
2. Click **New Query**, paste this SQL, and click **Execute** (or press F5):

   ```sql
   IF DB_ID(N'VinnuOS') IS NULL
       CREATE DATABASE [VinnuOS];
   GO
   ```

3. In Object Explorer, expand **Databases** and confirm `VinnuOS` is listed.

## 3. Configure and run the backend

In PowerShell:

```powershell
cd C:\Vinnu\VinnuOS\backend
Copy-Item .env.example .env
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Open `backend/.env` and set `SQL_SERVER` to the exact server name that worked in SSMS. Keep `SQL_DATABASE=VinnuOS`. The starter defaults to Windows Authentication, so Python runs as your signed-in Windows user. That user needs permission to access the database. For SQL Server Express the usual value is `localhost\SQLEXPRESS`; for a default instance it is `localhost`.

If PowerShell blocks virtual environment activation, run this once for the current terminal and activate again:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

Start FastAPI:

```powershell
python -m uvicorn app.main:app --reload
```

Leave that terminal open. Visit [http://localhost:8000/api/health](http://localhost:8000/api/health), then [http://localhost:8000/api/db-health](http://localhost:8000/api/db-health). The second should show `connected` and `VinnuOS`. FastAPI's interactive API page is [http://localhost:8000/docs](http://localhost:8000/docs).

## 4. Run the frontend

Open a **second** PowerShell terminal:

```powershell
cd C:\Vinnu\VinnuOS\frontend
npm.cmd install
npm.cmd run dev
```

Open the URL Vite prints (usually [http://localhost:5173](http://localhost:5173)). The dashboard sample checks both API and database connection status. Keep both terminals running while using it.

## If the database check fails

- **Connection refused / server not found:** start the SQL Server service and compare `SQL_SERVER` with the server name used in SSMS. For named instances, SQL Server Browser or a fixed TCP port may also be needed.
- **Login failed:** with `SQL_AUTH=windows`, ensure the Windows user running the backend can connect to the database in SSMS. SQL Server permissions may need to be granted by an administrator.
- **ODBC driver not found:** install ODBC Driver 18 and check the exact installed driver name in Windows **ODBC Data Sources (64-bit)**, under the Drivers tab.
- **Certificate error:** for local development, keep `SQL_TRUST_SERVER_CERTIFICATE=yes`. For production, configure a trusted SQL Server certificate and set this to `no`.
- **Using SQL Authentication:** only if SQL Server is configured for mixed mode and you have a SQL login, set `SQL_AUTH=sql`, then set `SQL_USERNAME` and `SQL_PASSWORD` in `.env`. Do not share or commit `.env`.

The API only checks connectivity right now. It does not create application tables yet; that is the next step once the connection is working.
