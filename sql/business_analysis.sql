SELECT COUNT(*) AS total_delivered_orders
FROM delivered_orders;



SELECT
    d.city,
    ROUND(SUM(d.gmv) + COALESCE(SUM(r.refund_gmv), 0), 2) AS net_gmv
FROM delivered_orders d
LEFT JOIN (
    SELECT
        REPLACE(order_id, '-R', '') AS parent_order_id,
        SUM(gmv) AS refund_gmv
    FROM refunds
    GROUP BY REPLACE(order_id, '-R', '')
) r
    ON d.order_id = r.parent_order_id
WHERE LEFT(d.created_at_ist, 19) >= '2026-09-28 00:00:00'
GROUP BY d.city
ORDER BY net_gmv DESC;



SELECT
    COUNT(*) AS total_orders,
    SUM(HOUR(STR_TO_DATE(
        LEFT(created_at_ist, 19),
        '%Y-%m-%d %H:%i:%s'
    )) BETWEEN 0 AND 3) AS night_orders,
    ROUND(
        100.0 * SUM(HOUR(STR_TO_DATE(
            LEFT(created_at_ist, 19),
            '%Y-%m-%d %H:%i:%s'
        )) BETWEEN 0 AND 3) / COUNT(*),
        2
    ) AS night_order_percentage
FROM delivered_orders
WHERE LEFT(created_at_ist, 19) >= '2026-09-28 00:00:00';



SELECT
    CASE
        WHEN HOUR(STR_TO_DATE(LEFT(created_at_ist, 19),
             '%Y-%m-%d %H:%i:%s')) BETWEEN 0 AND 3
        THEN 'Night'
        ELSE 'Day'
    END AS time_period,
    COUNT(*) AS total_orders,
    ROUND(AVG(gmv), 2) AS average_order_value
FROM delivered_orders
WHERE LEFT(created_at_ist, 19) >= '2026-09-28 00:00:00'
GROUP BY time_period;



SELECT
    CASE
        WHEN HOUR(STR_TO_DATE(LEFT(created_at_ist, 19),
             '%Y-%m-%d %H:%i:%s')) BETWEEN 0 AND 3
        THEN 'Night'
        ELSE 'Day'
    END AS time_period,
    COUNT(*) AS total_orders,
    SUM(delivered_minutes <= promised_minutes) AS on_time_orders,
    ROUND(
        100.0 * SUM(delivered_minutes <= promised_minutes) / COUNT(*),
        2
    ) AS on_time_percentage
FROM delivered_orders
WHERE LEFT(created_at_ist, 19) >= '2026-09-28 00:00:00'
GROUP BY time_period;




USE zippto_night_owl;

WITH refund_totals AS (
    SELECT
        REPLACE(order_id, '-R', '') AS parent_order_id,
        SUM(gmv) AS refund_gmv
    FROM refunds
    GROUP BY REPLACE(order_id, '-R', '')
),

order_economics AS (
    SELECT
        CASE
            WHEN HOUR(STR_TO_DATE(LEFT(d.created_at_ist, 19),
                 '%Y-%m-%d %H:%i:%s')) BETWEEN 0 AND 3
            THEN 'Night'
            ELSE 'Day'
        END AS time_period,

        0.22 * (d.gmv - d.discount) + d.delivery_fee AS net_revenue,

        rh.rider_cost_per_order AS rider_cost,

        COALESCE(r.refund_gmv, 0) AS refund_gmv

    FROM delivered_orders d

    JOIN rider_hour_cost rh
        ON rh.hour = HOUR(STR_TO_DATE(
            LEFT(d.created_at_ist, 19),
            '%Y-%m-%d %H:%i:%s'
        ))

    LEFT JOIN refund_totals r
        ON d.order_id = r.parent_order_id

    WHERE LEFT(d.created_at_ist, 19) >= '2026-09-28 00:00:00'
),

fixed_cost AS (
    SELECT
        COUNT(*) *
        (
            DATEDIFF(
                (SELECT MAX(DATE(STR_TO_DATE(
                    LEFT(created_at_ist, 19),
                    '%Y-%m-%d %H:%i:%s'
                )))
                 FROM delivered_orders
                 WHERE LEFT(created_at_ist, 19) >= '2026-09-28 00:00:00'),
                '2026-09-28'
            ) + 1
        ) * 2300 AS total_night_store_cost
    FROM stores
    WHERE night_enabled = 1
),

summary AS (
    SELECT
        time_period,
        COUNT(*) AS total_orders,

        SUM(
            net_revenue
            - rider_cost
            - 7
            + (0.22 * refund_gmv)
        ) AS variable_contribution

    FROM order_economics
    GROUP BY time_period
)

SELECT
    s.time_period,
    s.total_orders,
    ROUND(s.variable_contribution, 2) AS contribution_before_fixed_cost,

    CASE
        WHEN s.time_period = 'Night'
        THEN ROUND(f.total_night_store_cost, 2)
        ELSE 0
    END AS fixed_store_cost,

    ROUND(
        s.variable_contribution
        - CASE
            WHEN s.time_period = 'Night'
            THEN f.total_night_store_cost
            ELSE 0
          END,
        2
    ) AS total_contribution_margin,

    ROUND(
        (
            s.variable_contribution
            - CASE
                WHEN s.time_period = 'Night'
                THEN f.total_night_store_cost
                ELSE 0
              END
        ) / s.total_orders,
        2
    ) AS contribution_margin_per_order

FROM summary s
CROSS JOIN fixed_cost f
ORDER BY s.time_period;

WITH refund_totals AS (
    SELECT
        REPLACE(order_id, '-R', '') AS parent_order_id,
        SUM(gmv) AS refund_gmv
    FROM refunds
    GROUP BY REPLACE(order_id, '-R', '')
),
night_orders AS (
    SELECT
        d.city,
        d.store_id,
        DATE(STR_TO_DATE(LEFT(d.created_at_ist, 19),
             '%Y-%m-%d %H:%i:%s')) AS order_date,
        0.22 * (d.gmv - d.discount) + d.delivery_fee
        - rh.rider_cost_per_order
        - 7
        + 0.22 * COALESCE(r.refund_gmv, 0) AS variable_cm
    FROM delivered_orders d
    JOIN rider_hour_cost rh
        ON rh.hour = HOUR(STR_TO_DATE(
            LEFT(d.created_at_ist, 19),
            '%Y-%m-%d %H:%i:%s'
        ))
    LEFT JOIN refund_totals r
        ON d.order_id = r.parent_order_id
    WHERE LEFT(d.created_at_ist, 19) >= '2026-09-28 00:00:00'
      AND HOUR(STR_TO_DATE(LEFT(d.created_at_ist, 19),
          '%Y-%m-%d %H:%i:%s')) BETWEEN 0 AND 3
),
city_costs AS (
    SELECT
        city,
        COUNT(*) AS night_orders,
        SUM(variable_cm) AS variable_cm
    FROM night_orders
    GROUP BY city
),
city_fixed_cost AS (
    SELECT
        s.city,
        COUNT(*) * 56 * 2300 AS fixed_cost
    FROM stores s
    WHERE s.night_enabled = 1
    GROUP BY s.city
)
SELECT
    c.city,
    c.night_orders,
    ROUND(c.variable_cm, 2) AS variable_cm,
    f.fixed_cost,
    ROUND(c.variable_cm - f.fixed_cost, 2) AS total_cm,
    ROUND((c.variable_cm - f.fixed_cost) / c.night_orders, 2)
        AS cm_per_night_order
FROM city_costs c
JOIN city_fixed_cost f ON c.city = f.city
ORDER BY cm_per_night_order ASC;

WITH customer_night_orders AS (
    SELECT
        customer_id,
        COUNT(*) AS night_order_count
    FROM delivered_orders
    WHERE LEFT(created_at_ist, 19) >= '2026-09-28 00:00:00'
      AND HOUR(STR_TO_DATE(LEFT(created_at_ist, 19),
          '%Y-%m-%d %H:%i:%s')) BETWEEN 0 AND 3
    GROUP BY customer_id
)
SELECT
    COUNT(*) AS customers_with_night_orders,
    SUM(night_order_count >= 2) AS repeat_night_customers,
    ROUND(
        100.0 * SUM(night_order_count >= 2) / COUNT(*),
        2
    ) AS night_repeat_rate_percentage
FROM customer_night_orders;

WITH refund_totals AS (
    SELECT
        REPLACE(order_id, '-R', '') AS parent_order_id,
        SUM(gmv) AS refund_gmv
    FROM refunds
    GROUP BY REPLACE(order_id, '-R', '')
),
order_refunds AS (
    SELECT
        CASE
            WHEN HOUR(STR_TO_DATE(LEFT(d.created_at_ist, 19),
                 '%Y-%m-%d %H:%i:%s')) BETWEEN 0 AND 3
            THEN 'Night'
            ELSE 'Day'
        END AS time_period,
        d.gmv,
        COALESCE(r.refund_gmv, 0) AS refund_gmv
    FROM delivered_orders d
    LEFT JOIN refund_totals r
        ON d.order_id = r.parent_order_id
    WHERE LEFT(d.created_at_ist, 19) >= '2026-09-28 00:00:00'
)
SELECT
    time_period,
    ROUND(SUM(gmv), 2) AS original_gmv,
    ROUND(ABS(SUM(refund_gmv)), 2) AS refunded_gmv,
    ROUND(100.0 * ABS(SUM(refund_gmv)) / SUM(gmv), 2)
        AS refund_rate_percentage
FROM order_refunds
GROUP BY time_period;

-- Q12: Free delivery experiment analysis

WITH customer_night_orders AS (
    SELECT
        a.customer_id,
        a.experiment_group,
        COUNT(d.order_id) AS night_orders,
        COALESCE(SUM(d.gmv), 0) AS night_gmv
    FROM experiment_assignment a
    LEFT JOIN delivered_orders d
        ON a.customer_id = d.customer_id
        AND LEFT(d.created_at_ist, 19) >= '2026-09-28 00:00:00'
        AND HOUR(STR_TO_DATE(
            LEFT(d.created_at_ist, 19),
            '%Y-%m-%d %H:%i:%s'
        )) BETWEEN 0 AND 3
    GROUP BY a.customer_id, a.experiment_group
),

group_results AS (
    SELECT
        experiment_group,
        COUNT(*) AS assigned_users,
        SUM(night_orders) AS total_night_orders,
        SUM(night_orders > 0) AS night_customers,
        ROUND(AVG(night_orders), 4) AS orders_per_assigned_user,
        ROUND(
            100.0 * SUM(night_orders > 0) / COUNT(*), 2
        ) AS night_conversion_percentage,
        ROUND(
            SUM(night_gmv) / NULLIF(SUM(night_orders), 0), 2
        ) AS night_aov
    FROM customer_night_orders
    GROUP BY experiment_group
)

SELECT
    experiment_group,
    assigned_users,
    total_night_orders,
    night_customers,
    orders_per_assigned_user,
    night_conversion_percentage,
    night_aov
FROM group_results
ORDER BY experiment_group;

USE zippto_night_owl;

WITH refund_totals AS (
    SELECT
        REPLACE(order_id, '-R', '') AS parent_order_id,
        SUM(gmv) AS refund_gmv
    FROM refunds
    GROUP BY REPLACE(order_id, '-R', '')
),

customer_economics AS (
    SELECT
        a.customer_id,
        a.experiment_group,

        COUNT(d.order_id) AS night_orders,

        SUM(COALESCE(d.gmv, 0)) AS night_gmv,

        SUM(COALESCE(d.delivery_fee, 0)) AS delivery_fees_collected,

        SUM(
            CASE
                WHEN d.order_id IS NULL THEN 0
                ELSE
                    0.22 * (d.gmv - d.discount)
                    + d.delivery_fee
                    - rh.rider_cost_per_order
                    - 7
                    + 0.22 * COALESCE(r.refund_gmv, 0)
            END
        ) AS variable_contribution

    FROM experiment_assignment a

    LEFT JOIN delivered_orders d
        ON a.customer_id = d.customer_id
        AND LEFT(d.created_at_ist, 19) >= '2026-09-28 00:00:00'
        AND HOUR(STR_TO_DATE(
            LEFT(d.created_at_ist, 19),
            '%Y-%m-%d %H:%i:%s'
        )) BETWEEN 0 AND 3

    LEFT JOIN rider_hour_cost rh
        ON rh.hour = HOUR(STR_TO_DATE(
            LEFT(d.created_at_ist, 19),
            '%Y-%m-%d %H:%i:%s'
        ))

    LEFT JOIN refund_totals r
        ON d.order_id = r.parent_order_id

    GROUP BY a.customer_id, a.experiment_group
),

group_economics AS (
    SELECT
        experiment_group,
        COUNT(*) AS assigned_users,
        SUM(night_orders) AS total_night_orders,
        SUM(night_orders > 0) AS night_customers,
        SUM(night_gmv) AS total_gmv,
        SUM(delivery_fees_collected) AS delivery_fees_collected,
        SUM(variable_contribution) AS total_variable_contribution
    FROM customer_economics
    GROUP BY experiment_group
)

SELECT
    experiment_group,
    assigned_users,
    total_night_orders,
    night_customers,

    ROUND(
        total_night_orders / assigned_users, 4
    ) AS orders_per_assigned_user,

    ROUND(total_gmv, 2) AS total_gmv,

    ROUND(delivery_fees_collected, 2) AS delivery_fees_collected,

    ROUND(total_variable_contribution, 2)
        AS total_variable_contribution,

    ROUND(
        total_variable_contribution / assigned_users, 2
    ) AS contribution_per_assigned_user,

    ROUND(
        total_variable_contribution / NULLIF(total_night_orders, 0), 2
    ) AS contribution_per_night_order

FROM group_economics
ORDER BY experiment_group;

