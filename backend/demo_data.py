"""
Demo data generator — Seeds the database with realistic synthetic incidents
and can simulate real-time detection events for testing the dashboard,
alerts, charts, and reports without needing an actual video file.

Usage:
    python demo_data.py seed       # Seed database with sample incidents
    python demo_data.py simulate   # Simulate live detection events
    python demo_data.py both       # Seed + simulate
"""

import sys
import uuid
import random
import asyncio
import logging
from datetime import datetime, timedelta

logging.basicConfig(level=logging.INFO, format="%(asctime)s │ %(message)s", datefmt="%H:%M:%S")
logger = logging.getLogger(__name__)

# ─── Realistic Sample Data ────────────────────────────────────────────────────

INCIDENT_TEMPLATES = [
    {
        "incident_type": "accident",
        "descriptions": [
            "Rear-end collision between sedan and SUV on main highway",
            "Side-impact collision at intersection — traffic signal failure",
            "Multi-vehicle pileup during heavy rain, 3 cars involved",
            "Head-on collision on two-lane road, both vehicles damaged",
            "Minor fender-bender in parking lot exit lane",
            "Motorcycle rear-ended by delivery truck at red light",
            "T-bone collision at uncontrolled intersection",
            "Chain reaction collision — 4 vehicles on highway ramp",
        ],
        "severity_weights": {"low": 0.1, "medium": 0.3, "high": 0.4, "critical": 0.2},
        "vehicle_range": (2, 5),
        "confidence_range": (0.55, 0.95),
    },
    {
        "incident_type": "collision",
        "descriptions": [
            "Vehicle scraped guardrail while changing lanes",
            "Truck clipped sedan in adjacent lane during merge",
            "Bus sideswiped parked vehicle on narrow street",
            "Two motorcycles collided during lane splitting",
        ],
        "severity_weights": {"low": 0.3, "medium": 0.4, "high": 0.2, "critical": 0.1},
        "vehicle_range": (2, 3),
        "confidence_range": (0.45, 0.85),
    },
    {
        "incident_type": "vehicle_breakdown",
        "descriptions": [
            "Stalled vehicle blocking right lane — engine failure",
            "Flat tire on highway shoulder, partially blocking lane",
            "Overheated truck stopped in middle lane",
            "Electric vehicle ran out of charge in intersection",
            "Delivery van with mechanical failure, hazard lights on",
        ],
        "severity_weights": {"low": 0.5, "medium": 0.35, "high": 0.1, "critical": 0.05},
        "vehicle_range": (1, 1),
        "confidence_range": (0.5, 0.8),
    },
    {
        "incident_type": "congestion",
        "descriptions": [
            "Heavy traffic congestion — average speed below 5 mph",
            "Rush hour gridlock on downtown corridor",
            "Construction zone causing severe backup, 2-mile queue",
            "Event traffic causing congestion on all approach roads",
            "Accident-related congestion spreading to arterial roads",
        ],
        "severity_weights": {"low": 0.2, "medium": 0.4, "high": 0.3, "critical": 0.1},
        "vehicle_range": (5, 20),
        "confidence_range": (0.6, 0.9),
    },
    {
        "incident_type": "pedestrian_incident",
        "descriptions": [
            "Pedestrian struck at crosswalk — driver ran red light",
            "Jaywalking pedestrian nearly hit by turning vehicle",
            "Cyclist struck by car door opening into bike lane",
        ],
        "severity_weights": {"low": 0.05, "medium": 0.2, "high": 0.45, "critical": 0.3},
        "vehicle_range": (1, 2),
        "confidence_range": (0.5, 0.88),
    },
    {
        "incident_type": "wrong_way",
        "descriptions": [
            "Wrong-way driver on highway off-ramp",
            "Vehicle driving against traffic on one-way street",
        ],
        "severity_weights": {"low": 0.05, "medium": 0.15, "high": 0.4, "critical": 0.4},
        "vehicle_range": (1, 2),
        "confidence_range": (0.55, 0.9),
    },
    {
        "incident_type": "fire",
        "descriptions": [
            "Vehicle engine fire on highway, smoke visible",
            "Truck cargo fire — hazardous materials warning",
        ],
        "severity_weights": {"low": 0.0, "medium": 0.1, "high": 0.3, "critical": 0.6},
        "vehicle_range": (1, 2),
        "confidence_range": (0.65, 0.95),
    },
]

LOCATIONS = [
    "Highway 101 — Mile 42 NB",
    "Main St & 5th Ave Intersection",
    "I-95 Exit 23 Ramp",
    "Downtown Tunnel Approach",
    "Route 66 — KM 128",
    "Airport Connector Road",
    "Industrial Blvd near Warehouse District",
    "Riverside Drive — Bridge Section",
    "School Zone — Oak Elementary",
    "Shopping Mall Parking Exit",
    "Highway 280 — Merge Point",
    "Central Ave & Park Blvd",
    "Freeway On-Ramp #7",
    "Hospital Access Road",
    "Railway Crossing — 4th St",
]


def _weighted_choice(weights: dict) -> str:
    """Pick a key from a dict of {value: probability}."""
    items = list(weights.keys())
    probs = list(weights.values())
    return random.choices(items, weights=probs, k=1)[0]


def _random_bbox() -> list[float]:
    """Generate a random bounding box within a 640x480 frame."""
    x1 = random.uniform(50, 500)
    y1 = random.uniform(50, 350)
    w = random.uniform(40, 120)
    h = random.uniform(30, 90)
    return [round(x1, 1), round(y1, 1), round(x1 + w, 1), round(y1 + h, 1)]


def generate_incident(time_offset_hours: float = 0) -> dict:
    """Generate a single realistic incident record."""
    template = random.choice(INCIDENT_TEMPLATES)
    severity = _weighted_choice(template["severity_weights"])
    vehicle_count = random.randint(*template["vehicle_range"])
    confidence = round(random.uniform(*template["confidence_range"]), 4)

    timestamp = datetime.utcnow() - timedelta(
        hours=time_offset_hours,
        minutes=random.randint(0, 59),
        seconds=random.randint(0, 59),
    )

    bboxes = [_random_bbox() for _ in range(min(vehicle_count, 4))]
    track_ids = [random.randint(1, 200) for _ in range(vehicle_count)]

    statuses = ["active"] * 6 + ["resolved"] * 3 + ["false_positive"] * 1
    status = random.choice(statuses)

    resolved_at = None
    if status == "resolved":
        resolved_at = timestamp + timedelta(minutes=random.randint(5, 120))

    return {
        "id": str(uuid.uuid4()),
        "incident_type": template["incident_type"],
        "severity": severity,
        "confidence": confidence,
        "timestamp": timestamp,
        "frame_number": random.randint(100, 50000),
        "bounding_boxes": {"boxes": bboxes, "tracks": track_ids},
        "vehicle_count": vehicle_count,
        "status": status,
        "description": random.choice(template["descriptions"]),
        "location": random.choice(LOCATIONS),
        "resolved_at": resolved_at,
        "created_at": timestamp,
    }


# ─── Database Seeder ──────────────────────────────────────────────────────────

async def seed_database(count: int = 50):
    """Seed the database with sample incidents and alerts."""
    from models.database import init_db, SessionLocal
    from models.orm import Incident, Alert

    await init_db()
    logger.info(f"Seeding {count} sample incidents...")

    session = SessionLocal()
    try:
        for i in range(count):
            data = generate_incident(time_offset_hours=random.uniform(0, 72))

            incident = Incident(
                id=data["id"],
                incident_type=data["incident_type"],
                severity=data["severity"],
                confidence=data["confidence"],
                timestamp=data["timestamp"],
                frame_number=data["frame_number"],
                bounding_boxes=data["bounding_boxes"],
                vehicle_count=data["vehicle_count"],
                status=data["status"],
                description=data["description"],
                location=data["location"],
                resolved_at=data["resolved_at"],
                created_at=data["created_at"],
            )
            session.add(incident)

            # Create an alert for ~60% of incidents
            if random.random() < 0.6:
                severity_emoji = {"low": "ℹ️", "medium": "⚠️", "high": "🔴", "critical": "🚨"}
                alert = Alert(
                    id=str(uuid.uuid4()),
                    incident_id=data["id"],
                    alert_type=random.choice(["dashboard", "webhook"]),
                    message=(
                        f"{severity_emoji.get(data['severity'], '⚠️')} {data['severity'].upper()} — "
                        f"{data['incident_type'].replace('_', ' ').title()}\n"
                        f"{data['description']}\n"
                        f"Confidence: {data['confidence']:.0%}"
                    ),
                    dispatched_at=data["timestamp"] + timedelta(seconds=random.randint(1, 10)),
                    acknowledged=random.random() < 0.4,
                )
                session.add(alert)

            if (i + 1) % 10 == 0:
                logger.info(f"  Created {i + 1}/{count} incidents")

        session.commit()
    finally:
        session.close()

    logger.info(f"✅ Database seeded with {count} incidents")


# ─── Live Event Simulator ─────────────────────────────────────────────────────

async def simulate_live_events(duration_seconds: int = 120, interval: float = 3.0):
    """
    Simulate live detection events through the multi-agent pipeline.
    This triggers the full agent chain: Detection → Classification → Severity → Alert → Rerouting.
    """
    from agents.event_bus import EventBus, Event, EventType
    from agents.detection_agent import DetectionAgent
    from agents.classification_agent import ClassificationAgent
    from agents.severity_agent import SeverityAgent
    from agents.alert_agent import AlertAgent
    from agents.rerouting_agent import ReroutingAgent
    from models.database import init_db, SessionLocal
    from services.incident_service import IncidentService

    await init_db()

    # Start event bus
    event_bus = EventBus.get_instance()
    event_bus.start()

    # Register agents (skip DetectionAgent since we're simulating)
    classification_agent = ClassificationAgent()
    severity_agent = SeverityAgent()
    alert_agent = AlertAgent()
    rerouting_agent = ReroutingAgent()

    classification_agent.register()
    severity_agent.register()
    alert_agent.register()
    rerouting_agent.register()

    # Start incident persistence service
    incident_service = IncidentService(SessionLocal)

    logger.info(f"🎬 Starting live simulation for {duration_seconds}s (event every {interval}s)...")
    logger.info("   Events will flow: INCIDENT_DETECTED → Classification → Severity → Alert → DB")

    elapsed = 0
    event_count = 0

    while elapsed < duration_seconds:
        # Generate a random incident event
        data = generate_incident(time_offset_hours=0)
        template = random.choice(INCIDENT_TEMPLATES)

        # Simulate what the DetectionAgent would emit
        await event_bus.publish(Event(
            type=EventType.INCIDENT_DETECTED,
            data={
                "frame_number": random.randint(1, 99999),
                "source_id": f"sim-{random.randint(1, 4)}",
                "incident_type": data["incident_type"],
                "confidence": data["confidence"],
                "involved_tracks": data["bounding_boxes"]["tracks"],
                "bounding_boxes": data["bounding_boxes"]["boxes"],
                "vehicle_count": data["vehicle_count"],
                "description": data["description"],
                "speed_at_incident": round(random.uniform(2, 25), 1),
                "severity_hint": data["severity"],
                "timestamp": datetime.utcnow().timestamp(),
            },
            source="simulator",
        ))

        event_count += 1
        logger.info(
            f"  [{event_count}] Simulated: {data['incident_type']} | "
            f"{data['severity']} | {data['confidence']:.0%} | "
            f"{data['description'][:60]}..."
        )

        await asyncio.sleep(interval)
        elapsed += interval

    # Give agents time to process remaining events
    await asyncio.sleep(2)

    logger.info(f"✅ Simulation complete: {event_count} events generated in {duration_seconds}s")

    # Cleanup
    event_bus.stop()
    classification_agent.unregister()
    severity_agent.unregister()
    alert_agent.unregister()
    rerouting_agent.unregister()


# ─── CLI Entry Point ──────────────────────────────────────────────────────────

async def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "both"
    count = int(sys.argv[2]) if len(sys.argv) > 2 else 50

    if mode in ("seed", "both"):
        await seed_database(count=count)

    if mode in ("simulate", "both"):
        duration = int(sys.argv[3]) if len(sys.argv) > 3 else 60
        await simulate_live_events(duration_seconds=duration, interval=2.5)

    if mode not in ("seed", "simulate", "both"):
        print("Usage: python demo_data.py [seed|simulate|both] [count] [duration_secs]")
        print()
        print("  seed      — Insert sample incidents into the database")
        print("  simulate  — Generate live events through the agent pipeline")
        print("  both      — Seed the DB first, then run live simulation")
        print()
        print("Examples:")
        print("  python demo_data.py seed 100       # Seed 100 incidents")
        print("  python demo_data.py simulate 50 90 # Simulate 90 seconds")
        print("  python demo_data.py both            # Seed 50 + simulate 60s")


if __name__ == "__main__":
    asyncio.run(main())
