
import pandas as pd
import numpy as np
from scipy import stats
from statsmodels.stats.proportion import proportions_ztest
import os

BASE = r"D:\Zippto_Night_Owl"
RAW = os.path.join(BASE, "data", "raw")
CLEAN = os.path.join(BASE, "data", "cleaned")

# ==========================================
# 1. LOAD DATA
# ==========================================

assignment = pd.read_csv(
    os.path.join(RAW, "experiment_assignment.csv")
)

orders = pd.read_csv(
    os.path.join(CLEAN, "delivered_orders.csv")
)

refunds = pd.read_csv(
    os.path.join(CLEAN, "refunds.csv")
)

rider_costs = pd.read_csv(
    os.path.join(RAW, "cost_rider_by_hour.csv")
)

# ==========================================
# 2. FILTER LAUNCH-PERIOD NIGHT ORDERS
# ==========================================

orders["created_at_ist"] = pd.to_datetime(
    orders["created_at_ist"],
    errors="coerce",
    utc=True
).dt.tz_convert("Asia/Kolkata")

launch_date = pd.Timestamp(
    "2026-09-28 00:00:00",
    tz="Asia/Kolkata"
)

orders = orders[
    orders["created_at_ist"] >= launch_date
].copy()

orders["hour"] = orders["created_at_ist"].dt.hour

night_orders = orders[
    orders["hour"].between(0, 3)
].copy()

# Attach experiment groups
night_orders = night_orders.merge(
    assignment[["customer_id", "experiment_group"]],
    on="customer_id",
    how="left",
    validate="many_to_one"
)

# ==========================================
# 3. CUSTOMER-LEVEL ORDER FREQUENCY
# ==========================================

customer_orders = (
    night_orders.groupby("customer_id")
    .size()
    .rename("night_orders")
)

customer_data = assignment[
    ["customer_id", "experiment_group"]
].copy()

customer_data = customer_data.merge(
    customer_orders,
    on="customer_id",
    how="left"
)

customer_data["night_orders"] = (
    customer_data["night_orders"].fillna(0)
)

control = customer_data[
    customer_data["experiment_group"] == "control"
]["night_orders"].to_numpy()

free = customer_data[
    customer_data["experiment_group"] == "free_delivery"
]["night_orders"].to_numpy()

print("\n========== EXPERIMENT SIGNIFICANCE ==========")

# ==========================================
# 4. ORDER FREQUENCY SIGNIFICANCE
# ==========================================

control_mean = control.mean()
free_mean = free.mean()

difference = free_mean - control_mean
lift = difference / control_mean * 100

print("\n1. Night orders per assigned user")
print(f"Control: {control_mean:.4f}")
print(f"Free delivery: {free_mean:.4f}")
print(f"Difference: {difference:.4f}")
print(f"Relative lift: {lift:.2f}%")

t_stat, p_value = stats.ttest_ind(
    free, control, equal_var=False
)

n1, n2 = len(free), len(control)
v1, v2 = free.var(ddof=1), control.var(ddof=1)

se = np.sqrt(v1 / n1 + v2 / n2)

df = (v1 / n1 + v2 / n2) ** 2 / (
    (v1 / n1) ** 2 / (n1 - 1)
    + (v2 / n2) ** 2 / (n2 - 1)
)

critical = stats.t.ppf(0.975, df)

ci_low = difference - critical * se
ci_high = difference + critical * se

print("\n2. Welch test - Order frequency")
print(f"T-statistic: {t_stat:.4f}")
print(f"P-value: {p_value:.8g}")
print(f"95% CI: ({ci_low:.4f}, {ci_high:.4f})")

# ==========================================
# 5. NIGHT CONVERSION SIGNIFICANCE
# ==========================================

control_converted = (control > 0).sum()
free_converted = (free > 0).sum()

successes = np.array([free_converted, control_converted])
samples = np.array([n1, n2])

z_stat, conversion_p = proportions_ztest(
    successes, samples
)

control_conversion = control_converted / n2
free_conversion = free_converted / n1

conversion_diff = free_conversion - control_conversion

pooled = (
    control_converted + free_converted
) / (n1 + n2)

conversion_se = np.sqrt(
    pooled * (1 - pooled) * (1 / n1 + 1 / n2)
)

print("\n3. Night conversion")
print(f"Control: {control_conversion * 100:.2f}%")
print(f"Free delivery: {free_conversion * 100:.2f}%")
print(f"Difference: {conversion_diff * 100:.2f} percentage points")
print(f"Z-statistic: {z_stat:.4f}")
print(f"P-value: {conversion_p:.8f}")
print(
    f"95% CI: "
    f"({(conversion_diff - 1.96 * conversion_se) * 100:.2f}, "
    f"{(conversion_diff + 1.96 * conversion_se) * 100:.2f}) pp"
)

# ==========================================
# 6. VARIABLE CONTRIBUTION PER ORDER
# ==========================================

night_orders = night_orders.merge(
    rider_costs,
    on="hour",
    how="left",
    validate="many_to_one"
)

night_orders["variable_contribution"] = (
    0.22 * (night_orders["gmv"] - night_orders["discount"])
    + night_orders["delivery_fee"]
    - night_orders["rider_cost_per_order"]
    - 7
)

# Refund impact: 22% of negative refunded GMV
refunds["parent_order_id"] = (
    refunds["order_id"].str.replace("-R", "", regex=False)
)

refund_totals = (
    refunds.groupby("parent_order_id")["gmv"].sum()
)

night_orders["refund_gmv"] = (
    night_orders["order_id"]
    .map(refund_totals)
    .fillna(0)
)

night_orders["variable_contribution"] += (
    0.22 * night_orders["refund_gmv"]
)

# ==========================================
# 7. CONTRIBUTION PER ASSIGNED USER
# ==========================================

customer_contribution = (
    night_orders.groupby("customer_id")["variable_contribution"]
    .sum()
    .rename("variable_contribution")
)

customer_data = customer_data.merge(
    customer_contribution,
    on="customer_id",
    how="left"
)

customer_data["variable_contribution"] = (
    customer_data["variable_contribution"].fillna(0)
)

control_cm = customer_data[
    customer_data["experiment_group"] == "control"
]["variable_contribution"].to_numpy()

free_cm = customer_data[
    customer_data["experiment_group"] == "free_delivery"
]["variable_contribution"].to_numpy()

print("\n========== CONTRIBUTION SIGNIFICANCE ==========")

control_avg = control_cm.mean()
free_avg = free_cm.mean()
cm_difference = free_avg - control_avg

cm_t, cm_p = stats.ttest_ind(
    free_cm, control_cm, equal_var=False
)

v_free = free_cm.var(ddof=1)
v_control = control_cm.var(ddof=1)

se_cm = np.sqrt(
    v_free / len(free_cm)
    + v_control / len(control_cm)
)

df_cm = (
    v_free / len(free_cm)
    + v_control / len(control_cm)
) ** 2 / (
    (v_free / len(free_cm)) ** 2 / (len(free_cm) - 1)
    + (v_control / len(control_cm)) ** 2 / (len(control_cm) - 1)
)

critical_cm = stats.t.ppf(0.975, df_cm)

print(f"\nControl contribution/user: Rs. {control_avg:.2f}")
print(f"Free delivery contribution/user: Rs. {free_avg:.2f}")
print(f"Difference: Rs. {cm_difference:.2f}")
print(f"T-statistic: {cm_t:.4f}")
print(f"P-value: {cm_p:.8g}")
print(
    f"95% CI: "
    f"(Rs. {cm_difference - critical_cm * se_cm:.2f}, "
    f"Rs. {cm_difference + critical_cm * se_cm:.2f})"
)

# ==========================================
# 8. WEEKLY EXPERIMENT TREND
# ==========================================

print("\n========== WEEKLY EXPERIMENT TREND ==========")

night_orders["week_start"] = (
    night_orders["created_at_ist"]
    .dt.tz_localize(None)
    .dt.to_period("W-SUN")
    .dt.start_time
)

weekly_results = (
    night_orders.groupby(["week_start", "experiment_group"])
    .agg(
        night_orders=("order_id", "count"),
        night_customers=("customer_id", "nunique")
    )
    .reset_index()
)

group_sizes = (
    assignment.groupby("experiment_group")["customer_id"]
    .nunique()
    .rename("assigned_users")
    .reset_index()
)

weekly_results = weekly_results.merge(
    group_sizes,
    on="experiment_group",
    how="left"
)

weekly_results["orders_per_assigned_user"] = (
    weekly_results["night_orders"]
    / weekly_results["assigned_users"]
)

weekly_results["weekly_conversion_percentage"] = (
    weekly_results["night_customers"]
    / weekly_results["assigned_users"] * 100
)

# Include weeks where a group had zero orders
all_weeks = pd.date_range(
    weekly_results["week_start"].min(),
    weekly_results["week_start"].max(),
    freq="7D"
)

full_index = pd.MultiIndex.from_product(
    [
        all_weeks,
        ["control", "free_delivery"]
    ],
    names=["week_start", "experiment_group"]
)

weekly_results = (
    weekly_results
    .set_index(["week_start", "experiment_group"])
    .reindex(full_index, fill_value=0)
    .reset_index()
)

weekly_results["assigned_users"] = (
    weekly_results["experiment_group"]
    .map(
        group_sizes.set_index("experiment_group")["assigned_users"]
    )
)

weekly_results["orders_per_assigned_user"] = (
    weekly_results["night_orders"]
    / weekly_results["assigned_users"]
)

weekly_results["weekly_conversion_percentage"] = (
    weekly_results["night_customers"]
    / weekly_results["assigned_users"] * 100
)

print("\nWeekly performance:")

print(
    weekly_results[
        [
            "week_start",
            "experiment_group",
            "night_orders",
            "orders_per_assigned_user",
            "weekly_conversion_percentage"
        ]
    ].to_string(
        index=False,
        formatters={
            "orders_per_assigned_user": "{:.4f}".format,
            "weekly_conversion_percentage": "{:.2f}%".format
        }
    )
)

weekly_pivot = weekly_results.pivot(
    index="week_start",
    columns="experiment_group",
    values="orders_per_assigned_user"
)

weekly_pivot["absolute_difference"] = (
    weekly_pivot["free_delivery"]
    - weekly_pivot["control"]
)

weekly_pivot["relative_lift_percentage"] = (
    weekly_pivot["absolute_difference"]
    / weekly_pivot["control"] * 100
)

print("\nWeekly free-delivery effect:")

print(
    weekly_pivot.to_string(
        formatters={
            "control": "{:.4f}".format,
            "free_delivery": "{:.4f}".format,
            "absolute_difference": "{:.4f}".format,
            "relative_lift_percentage": "{:.2f}%".format
        }
    )
)

print("\n========== ALL ANALYSIS COMPLETE ==========")
