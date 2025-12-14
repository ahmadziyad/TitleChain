-- Initialize Title Chain Database
-- This script runs automatically when PostgreSQL container starts

-- Create extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";

-- Create schemas
CREATE SCHEMA IF NOT EXISTS title_chain;

-- Set search path
SET search_path TO title_chain, public;

-- Grant permissions
GRANT ALL PRIVILEGES ON SCHEMA title_chain TO postgres;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA title_chain TO postgres;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA title_chain TO postgres;

-- Log initialization
DO $$
BEGIN
    RAISE NOTICE 'Title Chain database initialized successfully';
END $$;
