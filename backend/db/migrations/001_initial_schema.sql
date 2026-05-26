-- 001_initial_schema.sql
CREATE TABLE telemetry_frames (
    -- Core identification fields
    time                TIMESTAMPTZ     NOT NULL,
    session_id          TEXT            NOT NULL,   -- UUID for F1; stage ID for DR2
    game                TEXT            NOT NULL,   -- 'f1_26', or 'dr2'

    -- Universal driving inputs and states
    lap                 SMALLINT,                   -- lap number (F1) or stage number (DR2)
    speed_kmh           FLOAT,
    throttle            FLOAT,                      -- 0.0 to 1.0
    brake               FLOAT,                      -- 0.0 to 1.0
    steering            FLOAT,                      -- -1.0 to 1.0
    gear                SMALLINT,
    rpm                 FLOAT,

    -- Position and orientation
    world_pos_x         FLOAT,
    world_pos_y         FLOAT,                      -- altitude (important for DR2 jumps)
    world_pos_z         FLOAT,
    heading_rad         FLOAT,                      -- yaw in radians
    lap_distance        FLOAT,                      -- metres along current lap/stage

    -- G-forces
    g_force_lat         FLOAT,
    g_force_lon         FLOAT,

    -- Per-wheel thermals (wheel order: RL, RR, FL, FR throughout)
    tyre_temp_rl        FLOAT,
    tyre_temp_rr        FLOAT,
    tyre_temp_fl        FLOAT,
    tyre_temp_fr        FLOAT,
    brake_temp_rl       FLOAT,
    brake_temp_rr       FLOAT,
    brake_temp_fl       FLOAT,
    brake_temp_fr       FLOAT,

    -- Suspension travel
    susp_travel_rl      FLOAT,
    susp_travel_rr      FLOAT,
    susp_travel_fl      FLOAT,
    susp_travel_fr      FLOAT,

    -- F1-specific
    drs_active          BOOLEAN,
    ers_store_joules    FLOAT,
    ers_deploy_mode     SMALLINT,                   -- 0=none,1=medium,2=hotlap,3=overtake
    fuel_remaining_laps FLOAT,
    tyre_compound       SMALLINT,
    tyre_age_laps       SMALLINT,
    sector              SMALLINT,                   -- 0=S1, 1=S2, 2=S3
    lap_valid           BOOLEAN,
    pit_status          SMALLINT,
    active_aero_mode    SMALLINT,                   -- 0=corner, 1=straight
    overtake_active     BOOLEAN
);

SELECT create_hypertable('telemetry_frames', 'time');
CREATE INDEX ON telemetry_frames (session_id, time DESC);
CREATE INDEX ON telemetry_frames (game, session_id, lap, lap_distance);