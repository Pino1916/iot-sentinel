from datetime import datetime, timezone
from sqlalchemy import DateTime, Float, ForeignKey, Integer, JSON, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base

def now_utc() -> datetime:
    return datetime.now(timezone.utc)

class Device(Base):
    __tablename__ = "devices"
    id: Mapped[int] = mapped_column(primary_key=True)
    mac: Mapped[str | None] = mapped_column(String(32), unique=True, nullable=True, index=True)
    name: Mapped[str] = mapped_column(String(160), default="Unknown device")
    ip: Mapped[str | None] = mapped_column(String(45), index=True)
    vendor: Mapped[str | None] = mapped_column(String(160))
    category: Mapped[str] = mapped_column(String(80), default="Unknown")
    confidence: Mapped[str] = mapped_column(String(16), default="UNKNOWN")
    identification_evidence: Mapped[list] = mapped_column(JSON, default=list)
    source_kind: Mapped[str] = mapped_column(String(16), default="observed")
    risk: Mapped[str] = mapped_column(String(16), default="UNKNOWN")
    lifecycle_status: Mapped[str] = mapped_column(String(40), default="Unknown")
    last_seen: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)
    observations: Mapped[list["Observation"]] = relationship(back_populates="device", cascade="all, delete-orphan")
    findings: Mapped[list["Finding"]] = relationship(back_populates="device", cascade="all, delete-orphan")
    __table_args__ = (UniqueConstraint("mac", name="uq_device_mac"),)

class Scan(Base):
    __tablename__ = "scans"
    id: Mapped[int] = mapped_column(primary_key=True)
    cidr: Mapped[str] = mapped_column(String(64))
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(24), default="running")
    host_count: Mapped[int] = mapped_column(Integer, default=0)
    details: Mapped[str | None] = mapped_column(Text)

class Observation(Base):
    __tablename__ = "observations"
    id: Mapped[int] = mapped_column(primary_key=True)
    device_id: Mapped[int] = mapped_column(ForeignKey("devices.id"))
    scan_id: Mapped[int | None] = mapped_column(ForeignKey("scans.id"), nullable=True)
    observed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)
    ip: Mapped[str | None] = mapped_column(String(45))
    hostname: Mapped[str | None] = mapped_column(String(255))
    ports: Mapped[list] = mapped_column(JSON, default=list)
    device: Mapped[Device] = relationship(back_populates="observations")

class Finding(Base):
    __tablename__ = "findings"
    id: Mapped[int] = mapped_column(primary_key=True)
    device_id: Mapped[int] = mapped_column(ForeignKey("devices.id"), index=True)
    cve_id: Mapped[str] = mapped_column(String(24), index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    cvss: Mapped[float | None] = mapped_column(Float)
    severity: Mapped[str] = mapped_column(String(16), default="UNKNOWN")
    applicability: Mapped[str] = mapped_column(String(20), default="potential")
    kev: Mapped[bool] = mapped_column(default=False)
    details: Mapped[dict] = mapped_column(JSON, default=dict)
    device: Mapped[Device] = relationship(back_populates="findings")

class LifecycleRecord(Base):
    __tablename__ = "lifecycle_records"
    id: Mapped[int] = mapped_column(primary_key=True)
    device_id: Mapped[int] = mapped_column(ForeignKey("devices.id"), index=True)
    manufacturer: Mapped[str] = mapped_column(String(160))
    product: Mapped[str] = mapped_column(String(160))
    support_end_date: Mapped[str | None] = mapped_column(String(10))
    status: Mapped[str] = mapped_column(String(40), default="Unknown")
    evidence: Mapped[str] = mapped_column(Text, default="")
    source_url: Mapped[str | None] = mapped_column(Text)
    verified_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)

class Assessment(Base):
    __tablename__ = "assessments"
    id: Mapped[int] = mapped_column(primary_key=True)
    device_id: Mapped[int] = mapped_column(ForeignKey("devices.id"), index=True)
    assessed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)
    risk: Mapped[str] = mapped_column(String(16))
    score: Mapped[int] = mapped_column(Integer)
    explanation: Mapped[list] = mapped_column(JSON, default=list)

class Recommendation(Base):
    __tablename__ = "recommendations"
    id: Mapped[int] = mapped_column(primary_key=True)
    device_id: Mapped[int] = mapped_column(ForeignKey("devices.id"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)
    text: Mapped[str] = mapped_column(Text)
    source: Mapped[str] = mapped_column(String(180), default="assessment")
    resolved: Mapped[bool] = mapped_column(default=False)
