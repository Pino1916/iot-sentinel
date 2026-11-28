from datetime import datetime, timezone
from typing import Optional
import typer
from rich import print
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table
from sqlalchemy import desc
from app.core.database import SessionLocal, init_db
from app.models import Assessment, Device, Finding, LifecycleRecord, Recommendation, Scan
from app.services.discovery import discover
from app.services.inventory import latest_ports, save_observations
from app.services.kev import get_catalogue, match_kev
from app.services.lifecycle import classify_lifecycle
from app.services.nvd import search_cves
from app.services.risk_engine import assess
from app.utils.network import detect_networks, validate_private_cidr
from app.demo.sample_data import seed_demo

app = typer.Typer(help="IoT Sentinel local network security inventory")
console = Console()

def startup() -> None:
    try:
        init_db()
    except Exception as exc:
        raise typer.BadParameter(f"Database unavailable. Configure DATABASE_URL in .env. Details: {exc}") from exc

def device_table(rows: list[Device]) -> Table:
    table = Table("ID", "Device", "IP", "MAC", "Vendor", "Category", "Confidence", "Risk", "CVEs", "Lifecycle", "Last seen")
    for d in rows:
        table.add_row(str(d.id), d.name, d.ip or "—", d.mac or "unknown", d.vendor or "—", d.category,
                      d.confidence, d.risk, str(len(d.findings)), d.lifecycle_status, d.last_seen.strftime("%Y-%m-%d %H:%M") if d.last_seen else "—")
    return table

@app.command()
def discover_devices(cidr: Optional[str] = typer.Option(None, "--cidr", help="Private IPv4 CIDR to scan"),
                     services: bool = typer.Option(False, "--services/--no-services", help="Run conservative top-100 TCP service detection")):
    """Discover hosts on a private LAN and save the observations."""
    startup()
    candidates = detect_networks()
    if candidates:
        console.print(Panel("Detected networks:\n" + "\n".join(f"{n.address} → {n.cidr}" for n in candidates), title="Local network"))
    else:
        console.print("[yellow]Could not read an active private IPv4 interface. Enter the Wi-Fi subnet shown in your computer's network details or TP-Link router client page.[/yellow]")
    target = cidr or (candidates[0].cidr if candidates else typer.prompt("Private IPv4 CIDR (example 192.168.1.0/24)"))
    try:
        target = str(validate_private_cidr(target))
    except ValueError as exc:
        raise typer.BadParameter(str(exc)) from exc
    console.print(f"Scan target: [bold]{target}[/bold]")
    if not typer.confirm("I am authorized to scan this private network. Continue?", default=False):
        raise typer.Exit()
    session = SessionLocal()
    try:
        scan = Scan(cidr=target)
        session.add(scan); session.commit()
        try:
            with Progress(SpinnerColumn(), TextColumn("Discovering LAN hosts…"), console=console) as progress:
                progress.add_task("scan", total=None)
                observations = discover(target, service_detection=services)
        except Exception as exc:
            scan.status, scan.details = "failed", str(exc)
            scan.completed_at = datetime.now(timezone.utc); session.commit()
            raise typer.BadParameter(str(exc)) from exc
        devices = save_observations(session, scan, observations)
        scan.status, scan.host_count = "complete", len(devices)
        scan.completed_at = datetime.now(timezone.utc)
        session.commit()
        if devices:
            console.print(f"[green]Saved {len(devices)} observed host(s). Scan #{scan.id}.[/green]")
            console.print(device_table(devices))
        else:
            console.print(f"[yellow]Nmap completed but reported no live hosts in {target}.[/yellow]")
            console.print("Check that this is the computer's current Wi-Fi subnet, the devices are powered on, and TP-Link client/AP isolation is disabled. Some devices ignore discovery probes; Bluetooth-only devices do not have a LAN address.")
    finally:
        session.close()

@app.command("inventory")
def inventory():
    """Show the saved device inventory."""
    startup()
    with SessionLocal() as session:
        rows = session.query(Device).order_by(Device.id).all()
        console.print(device_table(rows) if rows else "Inventory is empty. Use `discover-devices` or `demo`.")

@app.command("show")
def show_device(device_id: int = typer.Argument(..., help="Device ID")):
    """Show evidence, ports, findings, and recommendations for one device."""
    startup()
    with SessionLocal() as session:
        d = session.get(Device, device_id)
        if not d:
            raise typer.BadParameter(f"No device with ID {device_id}.")
        console.print(Panel(f"{d.name}\n{d.ip or '—'} · {d.mac or 'MAC unavailable'}\nVendor: {d.vendor or 'unknown'} | Category: {d.category} | Confidence: {d.confidence}\nRisk: {d.risk} | Lifecycle: {d.lifecycle_status}\nIdentification evidence: {d.identification_evidence}", title=f"Device {d.id}"))
        ports = latest_ports(session, d.id)
        console.print("Open ports:", ports or "none observed")
        findings = session.query(Finding).filter_by(device_id=d.id).all()
        if findings:
            t = Table("CVE", "Severity", "CVSS", "Applicability", "KEV")
            for f in findings: t.add_row(f.cve_id, f.severity, str(f.cvss or "—"), f.applicability, "Yes" if f.kev else "No")
            console.print(t)
        for rec in session.query(Recommendation).filter_by(device_id=d.id, resolved=False):
            console.print(f"• {rec.text}")

@app.command("correct-device")
def correct_device(device_id: int, name: str = typer.Option(...), category: str = typer.Option(...)):
    """Apply operator-provided identification and retain its provenance."""
    startup()
    with SessionLocal() as session:
        d = session.get(Device, device_id)
        if not d: raise typer.BadParameter(f"No device with ID {device_id}.")
        d.name, d.category, d.confidence = name, category, "HIGH"
        d.identification_evidence = (d.identification_evidence or []) + [{"kind": "user-entered", "value": {"name": name, "category": category}}]
        session.commit()
        console.print("User-entered identification saved with provenance.")

@app.command("assess")
def assess_device(device_id: int = typer.Argument(...)):
    """Calculate an explainable rule-based risk assessment."""
    startup()
    with SessionLocal() as session:
        d = session.get(Device, device_id)
        if not d: raise typer.BadParameter(f"No device with ID {device_id}.")
        findings = session.query(Finding).filter_by(device_id=d.id).all()
        result = assess({"ports": latest_ports(session, d.id)}, [f.__dict__ for f in findings], d.lifecycle_status)
        d.risk = result["risk"]
        session.add(Assessment(device_id=d.id, risk=result["risk"], score=result["score"], explanation=result["explanation"]))
        session.commit()
        console.print(Panel(f"Risk: [bold]{result['risk']}[/bold] · custom score {result['score']}/100 · evidence confidence {result['confidence']}\n" + "\n".join("• " + x for x in result["explanation"]), title="Explainable assessment"))

@app.command("assess-all")
def assess_all():
    """Assess all saved devices."""
    startup()
    with SessionLocal() as session:
        ids = [d.id for d in session.query(Device).all()]
    for did in ids: assess_device(did)

@app.command("vulnerabilities")
def vulnerabilities(device_id: int = typer.Argument(...), keyword: Optional[str] = typer.Option(None, "--keyword", help="Exact product/version search hint")):
    """Search NVD and record candidates; candidates remain unverified by default."""
    startup()
    with SessionLocal() as session:
        d = session.get(Device, device_id)
        if not d: raise typer.BadParameter(f"No device with ID {device_id}.")
        query = keyword or typer.prompt("Product/version keyword (vendor or port alone is insufficient)")
        results = search_cves(query)
        catalogue = get_catalogue()
        table = Table("CVE", "Severity", "CVSS", "KEV", "Applicability", "Description")
        for item in results:
            kev = match_kev(item["cve_id"], catalogue)
            item["kev"] = bool(kev)
            item["applicability"] = "potential"
            session.add(Finding(device_id=d.id, cve_id=item["cve_id"], description=item["description"], cvss=item["cvss"], severity=item["severity"], applicability="potential", kev=bool(kev), details={"products": item["products"], "references": item["references"], "kev_record": kev}))
            table.add_row(item["cve_id"], item["severity"], str(item["cvss"] or "—"), "Yes" if kev else "No", "Potential", item["description"][:100])
        session.commit()
        console.print(table if results else "No CVEs returned for that search.")
        console.print("NVD keyword matches are candidates only. Review affected CPE/version evidence before confirming applicability.")

@app.command("confirm-cve")
def confirm_cve(device_id: int, cve_id: str):
    """Manually mark a candidate CVE as confirmed after reviewing product/version evidence."""
    startup()
    with SessionLocal() as session:
        row = session.query(Finding).filter_by(device_id=device_id, cve_id=cve_id).first()
        if not row: raise typer.BadParameter("Finding not found; run vulnerabilities first.")
        if not typer.confirm("Have you verified the exact affected product and version against device evidence and the advisory?", default=False): raise typer.Exit()
        row.applicability = "confirmed"; session.commit()
        console.print("Finding marked confirmed based on operator verification.")

@app.command("lifecycle")
def lifecycle(device_id: int = typer.Argument(...), manufacturer: str = typer.Option(...), product: str = typer.Option(...),
              support_end: Optional[str] = typer.Option(None, help="Verified YYYY-MM-DD support end date"),
              evidence: str = typer.Option(...), source_url: Optional[str] = typer.Option(None)):
    """Record manufacturer lifecycle evidence entered by the operator."""
    startup()
    with SessionLocal() as session:
        d = session.get(Device, device_id)
        if not d: raise typer.BadParameter(f"No device with ID {device_id}.")
        status = classify_lifecycle(support_end)
        d.lifecycle_status = status
        session.add(LifecycleRecord(device_id=device_id, manufacturer=manufacturer, product=product,
                                    support_end_date=support_end, status=status, evidence=evidence, source_url=source_url))
        session.commit()
        console.print(f"Lifecycle recorded: {status}. Verify source evidence before relying on it.")

@app.command("history")
def history():
    """List previous scan records."""
    startup()
    with SessionLocal() as session:
        table = Table("ID", "CIDR", "Started", "Status", "Hosts", "Details")
        for s in session.query(Scan).order_by(desc(Scan.started_at)).limit(50):
            table.add_row(str(s.id), s.cidr, s.started_at.strftime("%Y-%m-%d %H:%M"), s.status, str(s.host_count), s.details or "—")
        console.print(table)

@app.command()
def demo():
    """Load the clearly labelled synthetic demonstration dataset."""
    startup()
    with SessionLocal() as session:
        count = seed_demo(session); session.commit()
        rows = session.query(Device).filter_by(source_kind="synthetic").order_by(Device.id).all()
        console.print(Panel(
            f"{count} SYNTHETIC devices are available. Every record is illustrative and does not describe a real product or advisory.",
            title="Demonstration data", border_style="yellow"))
        console.print(device_table(rows) if rows else "No synthetic records are available.")

@app.command("recommendations")
def recommendations(device_id: int = typer.Argument(...)):
    """Generate actionable recommendations based on stored observations."""
    startup()
    with SessionLocal() as session:
        d = session.get(Device, device_id)
        if not d: raise typer.BadParameter(f"No device with ID {device_id}.")
        suggestions = []
        if latest_ports(session, d.id): suggestions.append("Review and restrict the observed open services to required LAN peers.")
        for f in session.query(Finding).filter_by(device_id=d.id):
            if f.applicability == "confirmed": suggestions.append(f"Review vendor remediation for {f.cve_id}; KEV listed: {f.kev}.")
        if d.lifecycle_status == "End of Support Confirmed": suggestions.append("Plan replacement or isolate this unsupported device.")
        if d.confidence in ("LOW", "UNKNOWN"): suggestions.append("Identify the device using its management interface or physical label; recorded identity is uncertain.")
        if not suggestions: suggestions.append("No finding-linked action is available yet; collect service and product/version evidence.")
        for s in suggestions:
            session.add(Recommendation(device_id=d.id, text=s)); console.print("• " + s)
        session.commit()

def menu():
    """Interactive menu wrapper around the same CLI services."""
    startup()
    console.print(Panel("[bold]IoT SENTINEL[/bold]\nIoT Security Assessment Platform", border_style="blue"))
    labels = {"1": "Discover Devices", "2": "View Device Inventory", "3": "Examine Device Details",
              "4": "Vulnerability Assessment", "5": "Security Lifecycle Monitoring", "6": "Risk Assessment",
              "7": "Security Recommendations", "8": "Scan History", "9": "Demonstration Mode"}
    while True:
        for key, label in labels.items(): console.print(f"[{key}] {label}")
        console.print("[0] Exit")
        choice = typer.prompt("Select")
        if choice == "0": return
        if choice not in labels: console.print("Choose 0–9."); continue
        try:
            if choice == "1": discover_devices(cidr=None, services=False)
            elif choice == "2": inventory()
            elif choice == "3": show_device(typer.prompt("Device ID", type=int))
            elif choice == "4": vulnerabilities(typer.prompt("Device ID", type=int), keyword=None)
            elif choice == "5":
                device_id = typer.prompt("Device ID", type=int)
                manufacturer = typer.prompt("Manufacturer")
                product = typer.prompt("Product")
                support_end = typer.prompt("Support end date (YYYY-MM-DD; blank if unknown)", default="") or None
                evidence = typer.prompt("Evidence description")
                source_url = typer.prompt("Source URL (optional)", default="") or None
                lifecycle(device_id, manufacturer, product, support_end, evidence, source_url)
            elif choice == "6": assess_device(typer.prompt("Device ID", type=int))
            elif choice == "7": recommendations(typer.prompt("Device ID", type=int))
            elif choice == "8": history()
            elif choice == "9": demo()
        except typer.Exit:
            pass
        typer.prompt("Press Enter to continue", default="", show_default=False)

@app.callback(invoke_without_command=True)
def entry(ctx: typer.Context):
    if ctx.invoked_subcommand is None:
        menu()

if __name__ == "__main__":
    app()
