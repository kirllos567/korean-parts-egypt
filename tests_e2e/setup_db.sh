#!/bin/sh
set -e
export PGPASSWORD=kp_local_pw
P="psql -q -v ON_ERROR_STOP=1 -h 127.0.0.1 -U kp"
$P -d postgres -c "drop database if exists kp_e2e" -c "create database kp_e2e"
$P -d kp_e2e -f ../supabase/tests/stub_supabase.sql -f ../supabase/01_schema.sql -f ../supabase/02_seed.sql -f ../supabase/04_business_system.sql -f seed_e2e.sql
