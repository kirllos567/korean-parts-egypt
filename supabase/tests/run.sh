#!/bin/sh
# Usage: tests/run.sh   (needs a local Postgres; creates and drops database kp_supa_test)
set -e
cd "$(dirname "$0")"
PSQL="psql -q -v ON_ERROR_STOP=1 -h 127.0.0.1 -p ${PGPORT:-5432} -U kp"
export PGPASSWORD=${PGPASSWORD:-kp_local_pw}
$PSQL -d postgres -c "drop database if exists kp_supa_test" -c "create database kp_supa_test"
$PSQL -d kp_supa_test -f stub_supabase.sql -f ../01_schema.sql -f ../02_seed.sql -f ../04_business_system.sql -f ../05_edit_order.sql -f ../06_manual_availability.sql -f ../07_availability_manual_only.sql -f ../08_customer_account.sql -f ../09_stock_drives_availability.sql -f ../12_site_b_order_flow.sql -f security_test.sql -f business_test.sql -f edit_order_test.sql -f manual_availability_test.sql -f customer_account_test.sql -f stock_drives_availability_test.sql -f ../09_stock_drives_availability.sql -f ../12_site_b_order_flow.sql -f order_flow_test.sql
echo "ALL SECURITY TESTS PASSED"
