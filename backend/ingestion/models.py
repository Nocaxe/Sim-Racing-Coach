from dataclasses import dataclass
from datetime import datetime
from typing import Optional

@dataclass
class TelemetryFrame:
    # Core identification fields
    time: datetime
    session_id: str                 # UUID for F1; stage ID for DR2
    game: str                       # 'f1_26', or 'dr2'

    # Universal driving inputs and states
    lap: Optional[int] = None           # lap number (F1) or stage number (DR2)
    speed_kmh: Optional[float] = None
    throttle: Optional[float] = None    # 0.0 to 1.0
    brake: Optional[float] = None       # 0.0 to 1.0
    steering: Optional[float] = None    # -1.0 to 1.0
    gear: Optional[int] = None
    rpm: Optional[float] = None

    # Position and orientation
    world_pos_x: Optional[float] = None
    world_pos_y: Optional[float] = None     # altitude (important for DR2 jumps)
    world_pos_z: Optional[float] = None
    heading_rad: Optional[float] = None     # yaw in radians
    lap_distance: Optional[float] = None    # metres along current lap or stage

    # G-forces
    g_force_lat: Optional[float] = None
    g_force_lon: Optional[float] = None

    # Per-wheel thermals (wheel order: RL, RR, FL, FR throughout)
    tyre_temp_rl: Optional[float] = None
    tyre_temp_rr: Optional[float] = None
    tyre_temp_fl: Optional[float] = None
    tyre_temp_fr: Optional[float] = None
    brake_temp_rl: Optional[float] = None
    brake_temp_rr: Optional[float] = None
    brake_temp_fl: Optional[float] = None
    brake_temp_fr: Optional[float] = None

    # Suspension travel
    susp_travel_rl: Optional[float] = None
    susp_travel_rr: Optional[float] = None
    susp_travel_fl: Optional[float] = None
    susp_travel_fr: Optional[float] = None

    # F1-specific
    drs_active: Optional[bool] = None
    ers_store_joules: Optional[float] = None
    ers_deploy_mode: Optional[int] = None           # 0=none,1=medium,2=hotlap,3=overtake
    fuel_remaining_laps: Optional[float] = None
    tyre_compound: Optional[int] = None             # 0=S1, 1=S2, 2=S3
    tyre_age_laps: Optional[int] = None
    sector: Optional[int] = None
    lap_valid: Optional[bool] = None
    pit_status: Optional[int] = None
    active_aero_mode: Optional[int] = None          # 0=corner, 1=straight
    overtake_active: Optional[bool] = None