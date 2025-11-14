-- CredentialMate Database Initialization Script
--
-- This script runs when PostgreSQL container first starts.
-- Creates extensions and initial setup.
--
-- Author: Claude Code
-- Last Updated: 2025-11-04

-- Create UUID extension for generating UUIDs
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Create pgcrypto extension for encryption functions
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- Set timezone to UTC (HIPAA best practice)
SET timezone = 'UTC';

-- Log successful initialization
DO $$
BEGIN
    RAISE NOTICE 'CredentialMate database initialized successfully';
END $$;
