-- Runs once, the first time the PostgreSQL container starts.
-- Creates the separate database used by the automated tests.
CREATE DATABASE advisor_tracker_test OWNER advisor;
