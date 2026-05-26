import asyncpg
from ingestion.models import TelemetryFrame

async def create_pool(db_url: str | None) -> asyncpg.Pool:
    return await asyncpg.create_pool(dsn=db_url)

async def insert_frame(pool: asyncpg.Pool, frame: TelemetryFrame) -> None:
    await pool.execute("""
        INSERT INTO telemetry_frames (
            time, session_id, game, lap, speed_kmh, throttle, brake, steering,
            gear, rpm, world_pos_x, world_pos_y, world_pos_z, heading_rad,
            lap_distance, g_force_lat, g_force_lon,
            tyre_temp_rl, tyre_temp_rr, tyre_temp_fl, tyre_temp_fr,
            brake_temp_rl, brake_temp_rr, brake_temp_fl, brake_temp_fr,
            susp_travel_rl, susp_travel_rr, susp_travel_fl, susp_travel_fr,
            drs_active, ers_store_joules, ers_deploy_mode, fuel_remaining_laps,
            tyre_compound, tyre_age_laps, sector, lap_valid, pit_status,
            active_aero_mode, overtake_active
        ) VALUES (
            $1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13,$14,$15,$16,$17,$18,
            $19,$20,$21,$22,$23,$24,$25,$26,$27,$28,$29,$30,$31,$32,$33,$34,
            $35,$36,$37,$38,$39,$40
        )
    """,
        frame.time, frame.session_id, frame.game, frame.lap,
        frame.speed_kmh, frame.throttle, frame.brake, frame.steering,
        frame.gear, frame.rpm,
        frame.world_pos_x, frame.world_pos_y, frame.world_pos_z, frame.heading_rad,
        frame.lap_distance, frame.g_force_lat, frame.g_force_lon,
        frame.tyre_temp_rl, frame.tyre_temp_rr, frame.tyre_temp_fl, frame.tyre_temp_fr,
        frame.brake_temp_rl, frame.brake_temp_rr, frame.brake_temp_fl, frame.brake_temp_fr,
        frame.susp_travel_rl, frame.susp_travel_rr, frame.susp_travel_fl, frame.susp_travel_fr,
        frame.drs_active, frame.ers_store_joules, frame.ers_deploy_mode,
        frame.fuel_remaining_laps, frame.tyre_compound, frame.tyre_age_laps,
        frame.sector, frame.lap_valid, frame.pit_status,
        frame.active_aero_mode, frame.overtake_active
    )