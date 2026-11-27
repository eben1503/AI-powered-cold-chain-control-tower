-- DIMENSIONS (descriptions)
CREATE TABLE dim_product (
    product_id INTEGER PRIMARY KEY,
    product_name TEXT,
    temp_category TEXT,          -- 2-8C, 15-25C, -70C
    min_temp_c REAL,
    max_temp_c REAL,
    max_excursion_minutes INTEGER,
    unit_value_usd REAL
);
CREATE TABLE dim_carrier (
    carrier_id INTEGER PRIMARY KEY,
    carrier_name TEXT,
    mode TEXT                    -- air, ocean, road
);
CREATE TABLE dim_location (
    location_id INTEGER PRIMARY KEY,
    city TEXT,
    country TEXT,
    region TEXT,
    location_type TEXT           -- hub, airport, port, depot
);
CREATE TABLE dim_lane (
    lane_id INTEGER PRIMARY KEY,
    origin_location_id INTEGER REFERENCES dim_location(location_id),
    destination_location_id INTEGER REFERENCES dim_location(location_id),
    mode TEXT
);
CREATE TABLE dim_date (
    date_id INTEGER PRIMARY KEY, -- e.g. 20261127
    full_date TEXT,
    year INTEGER,
    month INTEGER,
    week INTEGER,
    day_of_week TEXT
);

-- FACTS (events)
CREATE TABLE fact_shipment (
    shipment_id INTEGER PRIMARY KEY,
    product_id INTEGER REFERENCES dim_product(product_id),
    carrier_id INTEGER REFERENCES dim_carrier(carrier_id),
    lane_id INTEGER REFERENCES dim_lane(lane_id),
    pallets INTEGER,
    quantity INTEGER,
    shipment_value_usd REAL,
    ship_date TEXT,
    planned_delivery TEXT,
    actual_delivery TEXT,
    status TEXT,                 -- in_transit, delivered, on_hold
    hold_reason TEXT
);
CREATE TABLE fact_temp_reading (
    reading_id INTEGER PRIMARY KEY,
    shipment_id INTEGER REFERENCES fact_shipment(shipment_id),
    reading_time TEXT,
    temp_c REAL,
    humidity_pct REAL,
    location_id INTEGER REFERENCES dim_location(location_id)
);
CREATE TABLE fact_milestone (
    milestone_id INTEGER PRIMARY KEY,
    shipment_id INTEGER REFERENCES fact_shipment(shipment_id),
    milestone_type TEXT,         -- pickup, departed, customs, arrived, delivered
    planned_time TEXT,
    actual_time TEXT,
    location_id INTEGER REFERENCES dim_location(location_id)
);
CREATE TABLE fact_excursion (
    excursion_id INTEGER PRIMARY KEY,
    shipment_id INTEGER REFERENCES fact_shipment(shipment_id),
    start_time TEXT,
    end_time TEXT,
    duration_minutes INTEGER,
    min_temp_c REAL,
    max_temp_c REAL,
    severity TEXT,               -- minor, major, critical
    capa_status TEXT             -- open, in_progress, closed
);
CREATE TABLE fact_claim (
    claim_id INTEGER PRIMARY KEY,
    shipment_id INTEGER REFERENCES fact_shipment(shipment_id),
    claimed_usd REAL,
    recovered_usd REAL,
    status TEXT,                 -- filed, negotiating, settled, rejected
    filed_date TEXT,
    closed_date TEXT
);
CREATE TABLE fact_risk_event (
    risk_id INTEGER PRIMARY KEY,
    event_type TEXT,             -- geopolitical, weather, strike, customs
    region TEXT,
    severity TEXT,
    start_date TEXT,
    end_date TEXT
);