-- PostGIS initialization
CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS postgis_topology;
CREATE EXTENSION IF NOT EXISTS pg_trgm;
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Create custom types
CREATE TYPE risk_level AS ENUM ('safe', 'low', 'moderate', 'high', 'extreme');
CREATE TYPE trip_status AS ENUM ('planned', 'active', 'completed', 'cancelled');
CREATE TYPE incident_type AS ENUM (
    'violent_crime', 'theft', 'scam', 'health_hazard', 
    'natural_disaster', 'civil_unrest', 'terrorism', 
    'traffic_accident', 'infrastructure_failure', 'other'
);
CREATE TYPE verification_status AS ENUM ('unverified', 'verified', 'disputed');
CREATE TYPE alert_type AS ENUM ('incident', 'advisory', 'health', 'weather', 'civil_unrest', 'other');
CREATE TYPE delivery_channel AS ENUM ('push', 'email', 'sms', 'in_app');
CREATE TYPE checkin_status AS ENUM ('pending', 'completed', 'missed', 'escalated');

-- Grant privileges
GRANT ALL PRIVILEGES ON DATABASE travelsafe TO travelsafe;
