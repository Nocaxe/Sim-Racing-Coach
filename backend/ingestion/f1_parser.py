import struct
from datetime import datetime, timezone
from dataclasses import dataclass
from typing import Optional, Dict
from .models import TelemetryFrame

# Packet IDs
PACKET_MOTION         = 0
PACKET_LAP_DATA       = 2
PACKET_CAR_TELEMETRY  = 6
PACKET_CAR_STATUS     = 7
PACKET_CAR_TELEMETRY2 = 16

# Header
HEADER_FORMAT = '<HBBBBBQfIIBB'
HEADER_SIZE   = 29

# F1 26 per-car struct sizes

MOTION_CAR_SIZE     = 54
LAP_CAR_SIZE        = 57
TELEMETRY_CAR_SIZE  = 59
STATUS_CAR_SIZE     = 59
TELEMETRY2_CAR_SIZE = 10

# Partial format strings for unpacking only the fields we need from each packet type.

# CarMotionData (F1 26) (54 bytes)
MOTION_FORMAT = '<ffffffhhhhhhhhhfff'

# LapData (57 bytes) unpack the partial format up through m_currentLapInvalid.
LAP_FORMAT = '<IIHBHBHBHBfffBBBBBB'

# CarTelemetryData (59 bytes):
TELEMETRY_FORMAT = '<HfffBbHBBHHHHHBBBBBBBBBffffBBBB'

# CarStatusData (59 bytes):
STATUS_FORMAT = '<BBBBBfffHHBBHBBBbfffBffffB'

# CarTelemetry2Data (10 bytes):
TELEMETRY2_FORMAT = '<BBHBBHBB'


# Internal session state

@dataclass
class _SessionState:
    """Accumulates fields from multiple packet types before emitting a frame."""
    session_id:          str      = ''

    # From PACKET_MOTION (packet 0)
    world_pos_x:         float    = 0.0
    world_pos_y:         float    = 0.0
    world_pos_z:         float    = 0.0
    heading_rad:         float    = 0.0
    g_force_lat:         float    = 0.0
    g_force_lon:         float    = 0.0

    # From PACKET_LAP_DATA (packet 2)
    lap:                 int      = 0
    lap_distance:        float    = 0.0
    sector:              int      = 0
    lap_valid:           bool     = True
    pit_status:          int      = 0

    # From PACKET_CAR_STATUS (packet 7)
    fuel_remaining_laps: float    = 0.0
    tyre_compound:       int      = 0
    tyre_age_laps:       int      = 0
    ers_store_joules:    float    = 0.0
    ers_deploy_mode:     int      = 0

    # From PACKET_CAR_TELEMETRY2 (packet 16)
    active_aero_mode:    int      = 0   # 0=corner, 1=straight
    active_aero_avail:   bool     = False
    overtake_active:     bool     = False
    overtake_avail:      bool     = False

class F1Parser:
    """
    Parser for F1 26 UDP telemetry.

    Call update(data) for every UDP datagram received.  A TelemetryFrame is
    returned each time a CarTelemetry packet (packet 6) arrives, incorporating
    the most recent values from all other packet types.  Returns None for every
    other packet type.
    """

    def __init__(self) -> None:
        self._states: Dict[int, _SessionState] = {}   # keyed by sessionUID

    def update(self, data: bytes) -> Optional[TelemetryFrame]:
        """
        Parse one UDP datagram.  Returns a TelemetryFrame when a
        CarTelemetry packet is processed, otherwise returns None.
        """
        if len(data) < HEADER_SIZE:
            return None

        try:
            hdr = struct.unpack_from(HEADER_FORMAT, data)
        except struct.error:
            return None

        packet_format = hdr[0]
        packet_id     = hdr[5]
        session_uid   = hdr[6]
        player_idx    = hdr[10]

        # Only process F1 26 packets (packetFormat == 2026)
        if packet_format != 2026:
            return None

        state = self._get_or_create_state(session_uid)

        if packet_id == PACKET_MOTION:
            self._update_motion(data, state, player_idx)
        elif packet_id == PACKET_LAP_DATA:
            self._update_lap(data, state, player_idx)
        elif packet_id == PACKET_CAR_STATUS:
            self._update_status(data, state, player_idx)
        elif packet_id == PACKET_CAR_TELEMETRY2:
            self._update_telemetry2(data, state, player_idx)
        elif packet_id == PACKET_CAR_TELEMETRY:
            return self._build_frame(data, state, player_idx)

        return None

    # Private helpers

    def _get_or_create_state(self, uid: int) -> _SessionState:
        if uid not in self._states:
            # Clean up stale sessions (keep only the 2 most recent)
            if len(self._states) >= 2:
                oldest = min(self._states.keys())
                del self._states[oldest]
            self._states[uid] = _SessionState(session_id=str(uid))
        return self._states[uid]

    def _update_motion(self, data: bytes, state: _SessionState, player_idx: int) -> None:
        """
        CarMotionData (F1 26) (54 bytes)
        """
        offset = HEADER_SIZE + player_idx * MOTION_CAR_SIZE
        if offset + MOTION_CAR_SIZE > len(data):
            return

        try:
            c = struct.unpack_from(MOTION_FORMAT, data, offset)
        except struct.error:
            return

        # [0-2] = worldPositionX/Y/Z
        state.world_pos_x = c[0]
        state.world_pos_y = c[1]
        state.world_pos_z = c[2]
        # [15] = yaw
        state.heading_rad = c[15]
        # [12][13] = gForceLateral / gForceLongitudinal
        state.g_force_lat = c[12] / 1000.0
        state.g_force_lon = c[13] / 1000.0

    def _update_lap(self, data: bytes, state: _SessionState, player_idx: int) -> None:
        """
        LapData (57 bytes)
        We unpack the partial format up through m_currentLapInvalid.
        """
        offset = HEADER_SIZE + player_idx * LAP_CAR_SIZE
        if offset + struct.calcsize(LAP_FORMAT) > len(data):
            return

        try:
            lap = struct.unpack_from(LAP_FORMAT, data, offset)
        except struct.error:
            return

        # [10]=lapDistance [11]=totalDistance [13]=carPosition [14]=currentLapNum
        # [15]=pitStatus [16]=numPitStops [17]=sector [18]=currentLapInvalid
        state.lap_distance = lap[10]
        state.lap          = lap[14]
        state.pit_status   = lap[15]
        state.sector       = lap[17]
        state.lap_valid    = (lap[18] == 0)   # 0 = valid, 1 = invalid

    def _update_status(self, data: bytes, state: _SessionState, player_idx: int) -> None:
        """
        CarStatusData (F1 26) (59 bytes)
        """
        offset = HEADER_SIZE + player_idx * STATUS_CAR_SIZE
        if offset + struct.calcsize(STATUS_FORMAT) > len(data):
            return

        try:
            s = struct.unpack_from(STATUS_FORMAT, data, offset)
        except struct.error:
            return

        # [7]=fuelRemainingLaps [13]=actualTyreCompound [15]=tyresAgeLaps
        # [19]=ersStoreEnergy [20]=ersDeployMode
        state.fuel_remaining_laps = s[7]
        state.tyre_compound       = s[13]
        state.tyre_age_laps       = s[15]
        state.ers_store_joules    = s[19]
        state.ers_deploy_mode     = s[20]

    def _update_telemetry2(self, data: bytes, state: _SessionState, player_idx: int) -> None:
        """
        CarTelemetry2Data (F1 26 only) (10 bytes)
        Contains Active Aero and Overtake Mode status.
        """
        offset = HEADER_SIZE + player_idx * TELEMETRY2_CAR_SIZE
        if offset + struct.calcsize(TELEMETRY2_FORMAT) > len(data):
            return

        try:
            t2 = struct.unpack_from(TELEMETRY2_FORMAT, data, offset)
        except struct.error:
            return

        # [0]=activeAeroMode [1]=activeAeroAvailable [3]=overtakeAvailable
        # [4]=overtakeActive
        state.active_aero_mode  = t2[0]
        state.active_aero_avail = bool(t2[1])
        state.overtake_avail    = bool(t2[3])
        state.overtake_active   = bool(t2[4])

    def _build_frame(self, data: bytes, state: _SessionState, player_idx: int) -> Optional[TelemetryFrame]:
        """
        CarTelemetryData (F1 26) (59 bytes)
        Called on every PACKET_CAR_TELEMETRY packet; returns a TelemetryFrame.
        """
        offset = HEADER_SIZE + player_idx * TELEMETRY_CAR_SIZE
        if offset + struct.calcsize(TELEMETRY_FORMAT) > len(data):
            return None

        try:
            t = struct.unpack_from(TELEMETRY_FORMAT, data, offset)
        except struct.error:
            return None

        # [0]=speed [1]=throttle [2]=steer [3]=brake [4]=clutch [5]=gear
        # [6]=engineRPM [7]=drs [8]=revLightsPercent [9]=revLightsBitValue
        # [10-13]=brakesTemperature (RL,RR,FL,FR)
        # [14-17]=tyresSurfaceTemperature (RL,RR,FL,FR)
        # [18-21]=tyresInnerTemperature (RL,RR,FL,FR)
        # [22]=engineTemperature (uint8 in F1 26)
        # [23-26]=tyresPressure [27-30]=surfaceType

        return TelemetryFrame(
            time=datetime.now(timezone.utc),
            session_id=state.session_id,
            game='f1_26',

            # Motion state (from most recent PACKET_MOTION)
            world_pos_x=state.world_pos_x,
            world_pos_z=state.world_pos_z,
            heading_rad=state.heading_rad,
            g_force_lat=state.g_force_lat,
            g_force_lon=state.g_force_lon,

            # Lap state (from most recent PACKET_LAP_DATA)
            lap=state.lap,
            lap_distance=state.lap_distance,
            sector=state.sector,
            lap_valid=state.lap_valid,
            pit_status=state.pit_status,

            # Live telemetry (from this PACKET_CAR_TELEMETRY)
            speed_kmh=float(t[0]),
            throttle=t[1],
            steering=t[2],
            brake=t[3],
            gear=int(t[5]),
            rpm=float(t[6]),
            drs_active=bool(t[7]),
            brake_temp_rl=float(t[10]),
            brake_temp_rr=float(t[11]),
            brake_temp_fl=float(t[12]),
            brake_temp_fr=float(t[13]),
            tyre_temp_rl=float(t[18]),
            tyre_temp_rr=float(t[19]),
            tyre_temp_fl=float(t[20]),
            tyre_temp_fr=float(t[21]),

            # Car status from most recent PACKET_CAR_STATUS
            fuel_remaining_laps=state.fuel_remaining_laps,
            tyre_compound=state.tyre_compound,
            tyre_age_laps=state.tyre_age_laps,
            ers_store_joules=state.ers_store_joules,
            ers_deploy_mode=state.ers_deploy_mode,

            # F1 26-only from most recent PACKET_CAR_TELEMETRY2
            active_aero_mode=state.active_aero_mode,
            overtake_active=state.overtake_active,
        )