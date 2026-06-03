"""Seed script — creates a test athlete with realistic training history."""

import asyncio
import os
from datetime import date, timedelta
from uuid import uuid4

import asyncpg

DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql://trainer:trainer@localhost:5433/trainer")


async def seed():
    pool = await asyncpg.create_pool(DATABASE_URL)

    # Create athlete
    athlete_id = uuid4()
    await pool.execute("INSERT INTO athletes (id) VALUES ($1)", athlete_id)

    # Seed 30 days of activities (simulating a building phase)
    today = date.today()
    ctl, atl = 35.0, 40.0

    for day_offset in range(30, 0, -1):
        d = today - timedelta(days=day_offset)
        # Simulate training: ride 5 days/week, rest 2
        if d.weekday() in (0, 3):  # rest Mon/Thu
            tss = 0
        elif d.weekday() == 5:  # long Saturday
            tss = 120
        else:
            tss = 60 + (30 - day_offset)  # gradually increasing

        # Insert activity
        if tss > 0:
            await pool.execute(
                "INSERT INTO activities (athlete_id, date, tss, name, activity_type, duration_seconds) "
                "VALUES ($1, $2, $3, $4, $5, $6)",
                athlete_id, d, tss, f"Ride day {30 - day_offset}", "Ride", int(tss * 36),
            )

        # Calculate state (simplified decay)
        import math
        ctl = ctl * math.exp(-1/42) + tss * (1 - math.exp(-1/42))
        atl = atl * math.exp(-1/7) + tss * (1 - math.exp(-1/7))
        tsb = ctl - atl
        readiness = max(0, min(100, 50 + tsb * 0.5))

        await pool.execute(
            "INSERT INTO athlete_states (athlete_id, date, ctl, atl, tsb, readiness_score) "
            "VALUES ($1, $2, $3, $4, $5, $6) "
            "ON CONFLICT (athlete_id, date) DO UPDATE SET ctl=EXCLUDED.ctl, atl=EXCLUDED.atl, "
            "tsb=EXCLUDED.tsb, readiness_score=EXCLUDED.readiness_score",
            athlete_id, d, round(ctl, 2), round(atl, 2), round(tsb, 2), round(readiness, 2),
        )

    # Seed athlete inputs (last 3 days)
    for i in range(3):
        d = today - timedelta(days=i + 1)
        await pool.execute(
            "INSERT INTO athlete_inputs (athlete_id, date, ftp, sleep_score, hrv, weight) "
            "VALUES ($1, $2, $3, $4, $5, $6) ON CONFLICT (athlete_id, date) DO NOTHING",
            athlete_id, d, 250, 72, 55, 73,
        )

    await pool.close()

    print(f"\n✅ Athlete seeded successfully!")
    print(f"\n   Athlete ID: {athlete_id}")
    print(f"   CTL: {ctl:.1f} | ATL: {atl:.1f} | TSB: {tsb:.1f}")
    print(f"\n   Open http://localhost:8000")
    print(f"   Paste the athlete ID above to start chatting.\n")


if __name__ == "__main__":
    asyncio.run(seed())
