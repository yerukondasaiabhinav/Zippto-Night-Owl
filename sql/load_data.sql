-- Zippto Night Owl | MySQL 8.0 data import
-- Run from project root in a new/empty zippto_night_owl database
-- AFTER schema.sql has created the tables.
-- mysql client must be started with --local-infile=1 and server local_infile enabled.
-- Do NOT source schema.sql into an existing database with data: it drops tables.
-- CSV paths are relative to the mysql CLIENT working directory.
-- Run the cleaning pipeline first if cleaned CSVs are not already provided.

USE zippto_night_owl;

LOAD DATA LOCAL INFILE 'data/cleaned/delivered_orders.csv'
INTO TABLE delivered_orders
CHARACTER SET utf8mb4
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS
(order_id, customer_id, store_id, rider_id, city, created_at,
 source_system, status, gmv, discount, delivery_fee, @promo_code,
 promised_minutes, @delivered_minutes, @is_test, @created_at_ist)
SET promo_code = NULLIF(@promo_code, ''),
    delivered_minutes = NULLIF(@delivered_minutes, ''),
    is_test = CASE LOWER(TRIM(@is_test))
        WHEN 'true' THEN 1 WHEN '1' THEN 1
        WHEN 'false' THEN 0 WHEN '0' THEN 0 ELSE NULL END,
    created_at_ist = TRIM(TRAILING '\r' FROM @created_at_ist);
SHOW WARNINGS LIMIT 10;

LOAD DATA LOCAL INFILE 'data/cleaned/refunds.csv'
INTO TABLE refunds
CHARACTER SET utf8mb4
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS
(order_id, customer_id, store_id, rider_id, city, created_at,
 source_system, status, gmv, discount, delivery_fee, @promo_code,
 promised_minutes, @delivered_minutes, @is_test, @created_at_ist)
SET promo_code = NULLIF(@promo_code, ''),
    delivered_minutes = CASE WHEN status = 'REFUNDED' THEN NULL
                             ELSE NULLIF(@delivered_minutes, '') END,
    is_test = CASE LOWER(TRIM(@is_test))
        WHEN 'true' THEN 1 WHEN '1' THEN 1
        WHEN 'false' THEN 0 WHEN '0' THEN 0 ELSE NULL END,
    created_at_ist = TRIM(TRAILING '\r' FROM @created_at_ist);
SHOW WARNINGS LIMIT 10;

LOAD DATA LOCAL INFILE 'data/raw/customers.csv'
INTO TABLE customers
CHARACTER SET utf8mb4
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS
(customer_id, city, @signup_date)
SET signup_date = NULLIF(TRIM(TRAILING '\r' FROM @signup_date), '');
SHOW WARNINGS LIMIT 10;

LOAD DATA LOCAL INFILE 'data/raw/experiment_assignment.csv'
INTO TABLE experiment_assignment
CHARACTER SET utf8mb4
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS
(customer_id, experiment_group, @assigned_at)
SET assigned_at = TRIM(TRAILING '\r' FROM @assigned_at);
SHOW WARNINGS LIMIT 10;

LOAD DATA LOCAL INFILE 'data/raw/stores.csv'
INTO TABLE stores
CHARACTER SET utf8mb4
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS
(store_id, city, @night_enabled)
SET night_enabled = CASE LOWER(TRIM(TRAILING '\r' FROM @night_enabled))
    WHEN 'true' THEN 1 WHEN '1' THEN 1
    WHEN 'false' THEN 0 WHEN '0' THEN 0 ELSE NULL END;
SHOW WARNINGS LIMIT 10;

LOAD DATA LOCAL INFILE 'data/raw/cost_rider_by_hour.csv'
INTO TABLE rider_hour_cost
CHARACTER SET utf8mb4
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS
(hour, @rider_cost)
SET rider_cost_per_order = TRIM(TRAILING '\r' FROM @rider_cost);
SHOW WARNINGS LIMIT 10;

LOAD DATA LOCAL INFILE 'data/raw/riders.csv'
INTO TABLE riders
CHARACTER SET utf8mb4
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS
(rider_id, @city)
SET city = TRIM(TRAILING '\r' FROM @city);
SHOW WARNINGS LIMIT 10;

-- Confirm counts against the verified analysis.
SELECT 'delivered_orders' AS table_name, COUNT(*) AS row_count FROM delivered_orders
UNION ALL SELECT 'refunds', COUNT(*) FROM refunds
UNION ALL SELECT 'customers', COUNT(*) FROM customers
UNION ALL SELECT 'experiment_assignment', COUNT(*) FROM experiment_assignment
UNION ALL SELECT 'stores', COUNT(*) FROM stores
UNION ALL SELECT 'rider_hour_cost', COUNT(*) FROM rider_hour_cost
UNION ALL SELECT 'riders', COUNT(*) FROM riders;
-- Expected: 316981, 10005, 42000, 42000, 28, 24, 240.
SELECT night_enabled, COUNT(*) AS stores FROM stores GROUP BY night_enabled;
-- Expected: 0 -> 12; 1 -> 16.
SELECT is_test, COUNT(*) AS orders FROM delivered_orders GROUP BY is_test;
-- Expected: 0 -> 316981.
SELECT COUNT(*) AS refunds_with_null_duration FROM refunds WHERE delivered_minutes IS NULL;
-- Expected: 10005.

-- Q10 and Q11: raw-data audit, separate from cleaned tables.
-- No primary key: duplicate raw order IDs must remain present.
CREATE TEMPORARY TABLE raw_orders (
    order_id VARCHAR(30),
    created_at VARCHAR(50)
);
LOAD DATA LOCAL INFILE 'data/raw/orders.csv'
INTO TABLE raw_orders
CHARACTER SET utf8mb4
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS
(order_id, @customer_id, @store_id, @rider_id, @city, created_at,
 @source_system, @status, @gmv, @discount, @delivery_fee,
 @promo_code, @promised_minutes, @delivered_minutes, @is_test);
SHOW WARNINGS LIMIT 10;

SELECT COUNT(*) - COUNT(DISTINCT order_id) AS duplicate_rows FROM raw_orders;
-- Expected: 3702.
SELECT COUNT(*) AS utc_rows FROM raw_orders WHERE created_at LIKE '%Z';
-- Expected: 102224.
DROP TEMPORARY TABLE raw_orders;

-- After verifying results, run: SOURCE sql/business_analysis.sql;
