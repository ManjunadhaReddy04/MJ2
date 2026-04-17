"""Quick database seeder - run this to populate the dashboard with test data."""
import sys
import uuid
import random
import asyncio
from datetime import datetime, timedelta

sys.path.insert(0, ".")

from models.database import init_db, SessionLocal
from models.orm import Incident, Alert

TYPES = ["accident", "collision", "vehicle_breakdown", "congestion", "pedestrian_incident", "wrong_way", "fire"]
SEVERITIES = ["low", "medium", "high", "critical"]
DESCRIPTIONS = [
    "Rear-end collision between sedan and SUV on main highway",
    "Side-impact collision at intersection",
    "Multi-vehicle pileup during heavy rain",
    "Stalled vehicle blocking right lane",
    "Heavy traffic congestion, speed below 5 mph",
    "Pedestrian struck at crosswalk",
    "Wrong-way driver on highway off-ramp",
    "Vehicle engine fire on highway",
    "Truck clipped sedan during merge",
    "Minor fender-bender in parking lot",
    "Chain reaction collision on highway ramp",
    "Cyclist struck by car door",
    "Construction zone causing backup",
    "Motorcycle rear-ended at red light",
    "T-bone collision at intersection",
]
LOCATIONS = [
    "Highway 101 - Mile 42 NB",
    "Main St & 5th Ave Intersection",
    "I-95 Exit 23 Ramp",
    "Downtown Tunnel Approach",
    "Airport Connector Road",
    "Riverside Drive - Bridge Section",
    "Highway 280 - Merge Point",
    "Central Ave & Park Blvd",
    "Hospital Access Road",
    "Railway Crossing - 4th St",
]

async def seed(count=50):
    await init_db()
    session = SessionLocal()
    try:
        for i in range(count):
            ts = datetime.utcnow() - timedelta(hours=random.uniform(0, 72), minutes=random.randint(0, 59))
            sev = random.choices(SEVERITIES, weights=[20, 35, 30, 15], k=1)[0]
            status = random.choice(["active"] * 6 + ["resolved"] * 3 + ["false_positive"])
            conf = round(random.uniform(0.45, 0.95), 4)
            vc = random.randint(1, 5)
            inc_id = str(uuid.uuid4())

            incident = Incident(
                id=inc_id,
                incident_type=random.choice(TYPES),
                severity=sev,
                confidence=conf,
                timestamp=ts,
                frame_number=random.randint(100, 50000),
                bounding_boxes={"boxes": [[100, 200, 250, 320]], "tracks": [random.randint(1, 100)]},
                vehicle_count=vc,
                status=status,
                description=random.choice(DESCRIPTIONS),
                location=random.choice(LOCATIONS),
                resolved_at=ts + timedelta(minutes=random.randint(5, 120)) if status == "resolved" else None,
                created_at=ts,
            )
            session.add(incident)

            if random.random() < 0.6:
                alert = Alert(
                    id=str(uuid.uuid4()),
                    incident_id=inc_id,
                    alert_type=random.choice(["dashboard", "webhook"]),
                    message=f"{sev.upper()} - {incident.incident_type} - {incident.description}",
                    dispatched_at=ts + timedelta(seconds=random.randint(1, 10)),
                    acknowledged=random.random() < 0.4,
                )
                session.add(alert)

            if (i + 1) % 10 == 0:
                print(f"  Created {i + 1}/{count} incidents")

        session.commit()
        print(f"Done! Seeded {count} incidents into the database.")
    finally:
        session.close()

if __name__ == "__main__":
    count = int(sys.argv[1]) if len(sys.argv) > 1 else 50
    asyncio.run(seed(count))
