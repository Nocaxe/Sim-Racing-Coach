import struct
import math
from datetime import datetime, timezone
from typing import Optional
from .models import TelemetryFrame

DR2_FORMAT = '<66f'
DR2_PACKET_SIZE = 264

IDX_LAP_DISTANCE        = 2
IDX_POS_X               = 4
IDX_POS_Y               = 5
IDX_POS_Z               = 6
IDX_SPEED               = 7
IDX_FORWARD_DIR_X       = 14
IDX_FORWARD_DIR_Y       = 15
IDX_FORWARD_DIR_Z       = 16
IDX_SUSP_POS_BL         = 17
IDX_SUSP_POS_BR         = 18
IDX_SUSP_POS_FL         = 19
IDX_SUSP_POS_FR         = 20
IDX_THROTTLE            = 29
IDX_STEERING            = 30
IDX_BRAKE               = 31
IDX_GEAR                = 33
IDX_GFORCE_LAT          = 34
IDX_GFORCE_LON          = 35
IDX_LAP                 = 36
IDX_ENGINE_RATE         = 37  # RPM
IDX_BRAKE_TEMP_BL       = 51
IDX_BRAKE_TEMP_BR       = 52
IDX_BRAKE_TEMP_FL       = 53
IDX_BRAKE_TEMP_FR       = 54


def parse_dr2_packet(data: bytes, session_id: str) -> Optional[TelemetryFrame]:
    if len(data) != DR2_PACKET_SIZE:
        return None

    f = struct.unpack(DR2_FORMAT, data)

    # Heading derived from forward direction vector
    heading_rad = math.atan2(f[IDX_FORWARD_DIR_X], f[IDX_FORWARD_DIR_Z])

    # Suspension: divide by 1000 to convert from millimetres to metres
    susp_rl = f[IDX_SUSP_POS_BL] / 1000.0
    susp_rr = f[IDX_SUSP_POS_BR] / 1000.0
    susp_fl = f[IDX_SUSP_POS_FL] / 1000.0
    susp_fr = f[IDX_SUSP_POS_FR] / 1000.0

    return TelemetryFrame(
        time=datetime.now(timezone.utc),
        session_id=session_id,
        game='dr2',

        lap=int(f[IDX_LAP]),
        speed_kmh=f[IDX_SPEED] * 3.6,      # convert m/s → km/h
        throttle=f[IDX_THROTTLE],
        brake=f[IDX_BRAKE],
        steering=f[IDX_STEERING],
        gear=int(f[IDX_GEAR]),
        rpm=f[IDX_ENGINE_RATE],

        world_pos_x=f[IDX_POS_X],
        world_pos_y=f[IDX_POS_Y],
        world_pos_z=f[IDX_POS_Z],
        heading_rad=heading_rad,
        lap_distance=f[IDX_LAP_DISTANCE],

        g_force_lat=f[IDX_GFORCE_LAT],
        g_force_lon=f[IDX_GFORCE_LON],

        brake_temp_rl=f[IDX_BRAKE_TEMP_BL],
        brake_temp_rr=f[IDX_BRAKE_TEMP_BR],
        brake_temp_fl=f[IDX_BRAKE_TEMP_FL],
        brake_temp_fr=f[IDX_BRAKE_TEMP_FR],

        susp_travel_rl=susp_rl,
        susp_travel_rr=susp_rr,
        susp_travel_fl=susp_fl,
        susp_travel_fr=susp_fr,

        # All F1-specific fields left as None implicitly
    )