# IoT Sentinel

IoT Sentinel is a local network inventory and security review tool. It combines a mobile-friendly web dashboard with a Python command-line interface.

## Features

- Show this computer's hostname, active private IPv4 address, interface, and MAC address when available.
- Browse and search devices already saved in the local inventory.
- Review stored risk labels, device details, and demo records.
- Switch between dark and light themes; the browser remembers the preference.
- Discover devices on an authorized private network from the CLI.
- Review potential CVEs, lifecycle evidence, recommendations, and scan history from the CLI.

The dashboard reads saved records and, on a local install, **Refresh devices** displays the target network and asks the operator to confirm authorization before discovery. When multiple private networks are detected, select the Wi-Fi subnet that contains the devices. The scan combines local ARP, ICMP, and common TCP probes; a phone may still be hidden by router client isolation or device privacy settings. **PatchLife** shows lifecycle evidence, support end dates, saved vulnerability findings, and update recommendations. Recommendations are advisory records; IoT Sentinel does not install device firmware. Set `ENABLE_NETWORK_SCANNING=false` for a public cloud deployment because the cloud server cannot scan each visitor's LAN.

The dashboard uses the latest completed scan from the shared SQLAlchemy database, including scans run through the CLI. Web scan results are de-duplicated without changing the CLI's scan pipeline or output. PatchLife uses its public JSON feed and requires no key. `PATCHLIFE_API_URL` can override the default endpoint; `HTTP_TIMEOUT_SECONDS` controls the request timeout. Exact model matches only are imported, so unknown or ambiguous products remain **Unknown**. No migration is required because lifecycle results use the existing `lifecycle_records` table. PatchLife data is available under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) and is attributed in the app.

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
- **PatchLife:** shows recorded support lifecycle evidence, vulnerability findings, and update recommendations.
- **More:** explains the local data source and provides theme controls.
- **Refresh devices:** discovers hosts on the selected network after authorization is confirmed, then updates saved inventory.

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

Only scan a private network you own or are authorized to assess. The CLI and local web dashboard show the target range and ask for confirmation before scanning. Install Nmap for discovery. The default scan checks for live hosts; the CLI's `--services` option adds limited top-100 TCP service detection. Discovery does not exploit devices, attempt credentials, or perform a full port sweep.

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
- `app/web.py`: dashboard API and explicitly authorized local network scanning
- `app/services/`: discovery, inventory, identification, and security review
- `app/models/`: SQLAlchemy data models
- `migrations/`: Alembic database migrations
- `frontend/src/`: React dashboard
- `tests/`: automated tests
