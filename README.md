# IoT Sentinel

IoT Sentinel is a local network inventory and security review tool. It combines a mobile-friendly web dashboard with a Python command-line interface.

## Features

- Show this computer's hostname, active private IPv4 address, interface, and MAC address when available.
- Browse and search devices already saved in the local inventory.
- Review stored risk labels, device details, and demo records.
- Switch between dark and light themes; the browser remembers the preference.
- Discover devices on an authorized private network from the CLI.
- Review potential CVEs, lifecycle evidence, recommendations, and scan history from the CLI.

The dashboard is read-only. It does not start scans or change inventory data. Network discovery remains an explicit CLI operation.

## Run the web app

### 1. Install Python dependencies

From the project root, create and activate a virtual environment, then install the project:

**Fedora, macOS, and other Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e .
```

**Windows PowerShell**

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e .
```

### 2. Start the local API

In a terminal at the project root, with the virtual environment active:

```bash
python -m uvicorn app.web:app --reload
```

Using `python -m uvicorn` ensures Uvicorn runs in the same environment as FastAPI and the project dependencies. Leave this terminal open. The API listens on `127.0.0.1:8000`.

### 3. Start the frontend

Open a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open the URL printed by Vite, usually [http://localhost:5173](http://localhost:5173). Vite forwards local `/api` requests to the API.

### Dashboard sections

- **Network:** shows this computer, detected private network details, and an overview of saved inventory.
- **Devices:** searches saved device records and opens each device's details.
- **More:** explains the local data source and provides theme controls.
- **Quick actions:** refreshes the displayed inventory data, copies this computer's IP and MAC, or opens About.

If IP or MAC is unavailable, check that the computer has an active network interface. A MAC address may not be exposed by virtual, privacy-randomized, or restricted interfaces.

## Use the CLI

Install the Python dependencies as above, then run commands from the project root with the virtual environment active:

```bash
python -m app.main --help
python -m app.main demo
python -m app.main inventory
python -m app.main discover-devices
python -m app.main history
```

The default database is local SQLite at `iot_sentinel.db`. Use PostgreSQL only when you need a shared database; configure it with `DATABASE_URL` in a local `.env` file. Do not commit credentials.

## Network scanning and security notes

Only scan a private network you own or are authorized to assess. The discovery command shows the target range and asks for confirmation before scanning. Install Nmap for discovery. The default scan checks for live hosts; `--services` adds limited top-100 TCP service detection. It does not exploit devices, attempt credentials, or perform a full port sweep.

NVD keyword matches are potential findings, not confirmation that a device is vulnerable. Verify the exact product and version before confirming a CVE. Synthetic records loaded by `demo` are illustrative and are labelled as demo data.

## Development

- Python 3.11 or newer
- Node.js 20.19+ or 22.12+
- Nmap for network discovery

Useful commands:

```bash
# Python CLI
python -m app.main

# Frontend production build
cd frontend
npm run build
```

## Project layout

- `app/main.py`: CLI
- `app/web.py`: local read-only dashboard API
- `app/services/`: discovery, inventory, identification, and security review
- `app/models/`: SQLAlchemy data models
- `migrations/`: Alembic database migrations
- `frontend/src/`: React dashboard
- `tests/`: automated tests
