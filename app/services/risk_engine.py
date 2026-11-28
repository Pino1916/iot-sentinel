def assess(device: dict, findings: list[dict], lifecycle_status: str = "Unknown") -> dict:
    score, reasons = 0, []
    for finding in findings:
        # A catalogue or keyword match is a lead; only reviewed applicability enters the score.
        if finding.get("applicability") != "confirmed":
            continue
        cvss = finding.get("cvss") or 0
        # These are project-specific weights, kept separate from the CVSS base score.
        points = min(100, 50 + round(cvss * 4)) if finding.get("kev") else round(cvss * 4)
        score += points
        reasons.append(f"{finding.get('cve_id')}: confirmed applicability; CVSS {cvss:g}; KEV={bool(finding.get('kev'))} (+{points}).")
    if lifecycle_status == "End of Support Confirmed":
        score += 25
        reasons.append("Confirmed end of support (+25).")
    ports = device.get("ports", [])
    if ports:
        score += min(15, 5 + len(ports) * 2)
        reasons.append(f"{len(ports)} open service(s) observed (+{min(15, 5 + len(ports) * 2)}); exposure requires review.")
    score = min(score, 100)
    level = "CRITICAL" if score >= 80 else "HIGH" if score >= 55 else "MEDIUM" if score >= 30 else "LOW" if score else "UNKNOWN"
    if not reasons:
        reasons.append("No confirmed risk indicators; assessment remains UNKNOWN because absence of evidence is not proof of safety.")
    confidence = "HIGH" if any(f.get("applicability") == "confirmed" for f in findings) or lifecycle_status != "Unknown" else "LOW"
    return {"risk": level, "score": score, "confidence": confidence, "explanation": reasons}
