from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.core.database import Base
from app.models import Device, Finding, Observation, Scan
from app.services.inventory import save_observations

def test_scan_inventory_persists_and_does_not_merge_macless_ips():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine, expire_on_commit=False)
    with Session() as session:
        scan = Scan(cidr="192.168.1.0/24", status="complete")
        session.add(scan); session.flush()
        devices = save_observations(session, scan, [
            {"ip": "192.168.1.2", "mac": "AA:BB:CC:DD:EE:FF", "vendor": "Maker", "ports": []},
            {"ip": "192.168.1.3", "mac": None, "ports": []},
            {"ip": "192.168.1.4", "mac": None, "ports": []},
        ])
        session.commit()
        assert len(devices) == 3
        assert session.query(Device).count() == 3
        assert session.query(Observation).count() == 3
        again = save_observations(session, scan, [{"ip": "192.168.1.20", "mac": "aa:bb:cc:dd:ee:ff", "ports": []}])
        session.commit()
        assert again[0].id == devices[0].id
        assert session.query(Device).count() == 3
    Base.metadata.drop_all(engine)
