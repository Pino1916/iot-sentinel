# IoT Sentinel

IoT Sentinel is a Python CLI for recording devices found on an authorized local network and reviewing the evidence available for each device. It uses Nmap for discovery, SQLAlchemy for storage, NVD for CVE search, and CISA's KEV catalogue for known exploited vulnerabilities.

The current working interface is the CLI. The `frontend/` folder contains a separately scaffolded React starter and is not connected to the Python services yet.

## What you need

- Windows 11, macOS, or Fedora/Linux
- Python 3.11 or newer
- Git, if you are cloning the project
- Nmap, for network discovery
- PostgreSQL for a team or shared database. The app can run locally with SQLite for a quick demo.

The Python dependencies are installed from `pyproject.toml`. Node.js is not needed for the CLI.

## Get the project

Clone the repository after your team publishes it, or copy the project folder from the handoff archive:

```text
git clone <repository-url>
cd IoT_Sentinal
```

If your local folder has a different name, `cd` into that folder instead.

## Install the tools

### Windows 11

1. Install Python 3.11 or newer from [python.org](https://www.python.org/downloads/windows/). In the installer, select **Add python.exe to PATH** if that option appears. Use the 64-bit installer for a standard Intel or AMD PC. Open a new PowerShell window after installation.
2. Install [Git for Windows](https://git-scm.com/download/win) if you are cloning from GitHub.
3. Install Nmap from its [official Windows download page](https://nmap.org/download.html). Use the standard self-installer and leave **Nmap** selected. Keep **Npcap** selected because it supports Nmap's packet features. Zenmap is optional. Keep the option that adds Nmap to `PATH`, then open a new PowerShell window and check `nmap --version`.
4. To use PostgreSQL, download the Windows installer linked from [PostgreSQL's Windows page](https://www.postgresql.org/download/windows/). Keep **PostgreSQL Server** and **Command Line Tools** selected. pgAdmin is optional. Set and remember the password for the `postgres` administrator account. StackBuilder is not needed for this project.

If you only need to run the demo, skip PostgreSQL and use the SQLite quick start below.

### macOS

1. Install [Homebrew](https://brew.sh/) if it is not already installed. Follow the installer's instructions to add `brew` to your shell path.
2. Install Python, Git, and Nmap in Terminal:

   ```bash
   brew install python git nmap
   ```

   Check that `python3 --version`, `git --version`, and `nmap --version` work in a new Terminal window. Python must be 3.11 or newer.
3. To use PostgreSQL, install and start it:

   ```bash
   brew install postgresql
   brew services start postgresql
   ```

   For a quick demo, skip PostgreSQL and use SQLite.

### Fedora/Linux

Install the system tools with your distribution's package manager. On Fedora:

```bash
sudo dnf install python3 nmap git postgresql-server
```

Start and initialize PostgreSQL according to the Fedora version installed on your machine. The exact service setup can differ by Fedora release. SQLite can be used for a quick demo without a database server.

## Create the Python environment

Run these commands from the project root.

### Windows PowerShell

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e .
```

If PowerShell blocks activation, run this once in that PowerShell window, then activate again:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

This changes policy only for the current PowerShell process.

### macOS or Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e .
```

The virtual environment keeps this project's Python packages separate from the system Python. Activate it again whenever you open a new terminal for this project.

## Start quickly with SQLite

SQLite is the default local database, so no `.env` file or database server is required for a single-machine demo. With the virtual environment active, run:

```text
python -m app.main demo
python -m app.main
```

Choose **9** in the menu to view the synthetic demo dataset. The app creates `iot_sentinel.db` in the project folder. That database is local to your machine and is not included in the project handoff.

To run a real network scan, install Nmap first and follow the authorization notes below.

## Use PostgreSQL

Use PostgreSQL if teammates need to share records across machines. Each teammate can run a local database, or the team can configure an approved shared database. SQLite records stay on the machine where the CLI runs. Do not commit database passwords or `.env` files.

Create a login role and an empty database owned by that role. Choose a local development password made of letters and numbers so it does not need URL escaping.

On Windows, open **SQL Shell (psql)** from the Start menu and connect to the local server as `postgres`. On macOS with Homebrew, run `psql postgres`. At the `psql` prompt, run:

```sql
CREATE ROLE iot_sentinel WITH LOGIN PASSWORD 'choose-a-local-password';
CREATE DATABASE iot_sentinel OWNER iot_sentinel;
\q
```

Create the local environment file by copying `.env.example` to `.env`. On PowerShell:

```powershell
Copy-Item .env.example .env
notepad .env
```

On macOS/Linux:

```bash
cp .env.example .env
nano .env
```

Set `DATABASE_URL` in `.env` to your local connection and password:

```dotenv
DATABASE_URL=postgresql+psycopg://iot_sentinel:choose-a-local-password@127.0.0.1:5432/iot_sentinel
```

Keep `NVD_API_KEY` blank unless you have an NVD API key. Then, with the project virtual environment active, create/update the database schema:

```text
alembic upgrade head
```

The app also creates missing tables when it starts. Alembic is included so later schema changes can be applied in order.

## Run the CLI

Start the interactive menu:

```text
python -m app.main
```

Commands can also be run directly:

```text
python -m app.main --help
python -m app.main discover-devices
python -m app.main discover-devices --cidr 192.168.1.0/24 --services
python -m app.main inventory
python -m app.main show 1
python -m app.main vulnerabilities 1 --keyword "Manufacturer Product 1.2"
python -m app.main lifecycle 1 --manufacturer "Maker" --product "Model" --support-end 2027-12-31 --evidence "Vendor support page" --source-url https://example.org
python -m app.main assess 1
python -m app.main recommendations 1
python -m app.main history
python -m app.main demo
```

Replace example IDs, product details, date, URL, and CIDR with values from your own inventory and network.

## Network scan authorization

Only scan a private network you own or have explicit permission to assess. Discovery shows detected local IPv4 networks and asks for confirmation. You can provide a private IPv4 CIDR with `--cidr`. The app rejects public ranges and networks larger than `/16`.

The normal discovery pass checks for live hosts using Nmap. Add `--services` to run the separate, limited top-100 TCP service and version pass. The app does not run a full port sweep, exploit, credential attack, or automatic OS fingerprint. Run the app as your normal user, not as Administrator or root. Some Windows network setups, VPNs, firewalls, or Wi-Fi client isolation can limit what Nmap can see.

Discovery only sees IP-connected Wi-Fi/Ethernet devices. Bluetooth-only devices do not appear in a LAN scan. When Nmap reports an error, check `nmap --version`, try the correct private CIDR, and review the firewall/router's client isolation setting.

## How findings are handled

- MAC vendor, hostname, and service information are observations or clues. A MAC vendor alone does not identify a device model.
- NVD keyword results are stored as potential findings. They affect risk only after someone verifies the device's product and version and confirms the CVE.
- KEV means CISA lists a CVE as known exploited. It does not show that a particular device was compromised.
- Lifecycle data is entered by a teammate with the source and evidence. Missing or unverified information stays `Unknown`.
- Risk is an IoT Sentinel rule score. It is not an official CVSS score. The explanation lists which rules contributed.
- Records created by `demo` are synthetic and are labeled as such. They are not real products, vulnerabilities, or lifecycle claims.

The current score adds rounded CVSS multiplied by four for a confirmed finding. A confirmed finding also in KEV adds 50 plus that CVSS contribution. Confirmed end of support adds 25. Observed open services add 5 plus 2 per service, capped at 15. The total is capped at 100. Risk bands are Critical at 80 or more, High at 55–79, Medium at 30–54, Low above 0, and Unknown at 0.

## Project map

- `app/main.py`: Typer commands and interactive menu
- `app/services/`: discovery, inventory, NVD/KEV, lifecycle, risk, and identification logic
- `app/parsers/`: Nmap XML parser
- `app/models/`: SQLAlchemy tables
- `app/demo/`: synthetic demo records
- `migrations/`: Alembic schema migration
- `tests/`: unit and persistence tests
- `frontend/`: React starter, not yet connected to the CLI services

The business services live outside the CLI command handlers so a future API or interface can reuse them.

## Optional frontend starter

The frontend is a Vite/React starter. It does not call the Python CLI or its database yet. To work on the starter, install Node.js 20.19 or newer in the 20.x line, or 22.12 or newer in the 22.x line, from the [official Node.js downloads page](https://nodejs.org/en/download). Vite 8 requires one of those versions.

From the project root, install the locked JavaScript dependencies and start the development server:

```text
cd frontend
npm ci
npm run dev
```

Use `npm run build` to create a production build or `npm test -- --passWithNoTests` to run the current frontend test script. The frontend currently has no test files.

## Run checks

With the virtual environment active:

```text
python -m pytest
```

The tests do not perform real network scans. Ask for permission before scanning any network.

## Working with Git as a team

After cloning, create a branch for each task and open a pull request for review:

```text
git switch -c codex/short-task-name
git add <files-you-changed>
git commit -m "Describe the change"
git push -u origin codex/short-task-name
```

Do not commit `.env`, local database files, `.venv`, or `node_modules`. The repository's `.gitignore` excludes these local files.
