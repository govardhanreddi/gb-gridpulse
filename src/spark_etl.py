"""PySpark ETL for sample or official NESO demand/frequency CSV files."""
from __future__ import annotations

import argparse
import re

from pyspark.sql import DataFrame, SparkSession, Window, functions as F

DEMAND_ALIASES = {
    "settlement_date": ["settlement_date", "settlementdate"],
    "settlement_period": ["settlement_period", "settlementperiod"],
    "national_demand_mw": ["national_demand_mw", "nd"],
    "transmission_demand_mw": ["transmission_demand_mw", "tsd"],
    "wind_mw": ["wind_mw", "embedded_wind_generation"],
    "solar_mw": ["solar_mw", "embedded_solar_generation"],
    "pumped_storage_mw": ["pumped_storage_mw", "pump_storage_pumping", "pumped_storage_pumping"],
    "interconnector_flow_mw": ["interconnector_flow_mw"],
}
FREQUENCY_ALIASES = {
    "timestamp_gmt": ["timestamp_gmt", "dtm", "timestamp", "datetime"],
    "frequency_hz": ["frequency_hz", "f", "frequency"],
}


def canonical(name: str) -> str:
    return re.sub(r"[^a-zA-Z0-9]+", "_", name.strip()).strip("_").lower()


def canonicalise_columns(df: DataFrame) -> DataFrame:
    result = df
    for name in df.columns:
        clean = canonical(name)
        if clean != name:
            result = result.withColumnRenamed(name, clean)
    return result


def rename_aliases(df: DataFrame, aliases: dict[str, list[str]]) -> DataFrame:
    result = canonicalise_columns(df)
    available = set(result.columns)
    for target, candidates in aliases.items():
        if target in available:
            continue
        source = next((c for c in candidates if c in available), None)
        if source:
            result = result.withColumnRenamed(source, target)
            available.remove(source)
            available.add(target)
    return result


def parse_date(column: str):
    return F.coalesce(
        F.to_date(F.col(column)),
        F.to_date(F.col(column), "dd/MM/yyyy"),
        F.to_date(F.col(column), "dd-MMM-yyyy"),
    )


def parse_timestamp(column: str):
    return F.coalesce(
        F.to_timestamp(F.col(column)),
        F.to_timestamp(F.col(column), "yyyy-MM-dd HH:mm:ss"),
        F.to_timestamp(F.col(column), "dd/MM/yyyy HH:mm:ss"),
    )


def transform_demand(df: DataFrame) -> DataFrame:
    result = rename_aliases(df, DEMAND_ALIASES)
    required = {"settlement_date", "settlement_period", "national_demand_mw", "wind_mw", "solar_mw"}
    missing = required - set(result.columns)
    if missing:
        raise ValueError(f"Missing demand columns after normalisation: {sorted(missing)}")

    flow_columns = [c for c in result.columns if c.endswith("_flow")]
    if "interconnector_flow_mw" not in result.columns:
        if flow_columns:
            total = F.lit(0.0)
            for column in flow_columns:
                total = total + F.coalesce(F.col(column).cast("double"), F.lit(0.0))
            result = result.withColumn("interconnector_flow_mw", total)
        else:
            result = result.withColumn("interconnector_flow_mw", F.lit(0.0))

    if "transmission_demand_mw" not in result.columns:
        result = result.withColumn("transmission_demand_mw", F.col("national_demand_mw"))
    if "pumped_storage_mw" not in result.columns:
        result = result.withColumn("pumped_storage_mw", F.lit(0.0))

    numeric = [
        "settlement_period", "national_demand_mw", "transmission_demand_mw",
        "wind_mw", "solar_mw", "pumped_storage_mw", "interconnector_flow_mw",
    ]
    for column in numeric:
        result = result.withColumn(column, F.col(column).cast("double"))

    return (
        result
        .withColumn("settlement_date", parse_date("settlement_date"))
        .withColumn("renewable_mw", F.coalesce(F.col("wind_mw"), F.lit(0.0)) + F.coalesce(F.col("solar_mw"), F.lit(0.0)))
        .withColumn(
            "renewable_share_proxy",
            F.when(F.col("national_demand_mw") > 0, F.round(F.col("renewable_mw") / F.col("national_demand_mw"), 6)),
        )
        .withColumn("net_demand_proxy_mw", F.col("national_demand_mw") - F.col("renewable_mw"))
        .withColumn("year", F.year("settlement_date"))
        .withColumn("month", F.month("settlement_date"))
    )


def transform_frequency(df: DataFrame) -> DataFrame:
    result = rename_aliases(df, FREQUENCY_ALIASES)
    required = {"timestamp_gmt", "frequency_hz"}
    missing = required - set(result.columns)
    if missing:
        raise ValueError(f"Missing frequency columns after normalisation: {sorted(missing)}")

    result = (
        result
        .withColumn("timestamp_gmt", parse_timestamp("timestamp_gmt"))
        .withColumn("frequency_hz", F.col("frequency_hz").cast("double"))
        .withColumn("frequency_deviation_hz", F.abs(F.col("frequency_hz") - F.lit(50.0)))
        .withColumn("outside_statutory_band", (F.col("frequency_hz") < 49.5) | (F.col("frequency_hz") > 50.5))
        .withColumn(
            "event_direction",
            F.when(F.col("frequency_hz") < 49.5, "low")
             .when(F.col("frequency_hz") > 50.5, "high")
             .otherwise("within_band"),
        )
        .withColumn("event_date", F.to_date("timestamp_gmt"))
    )

    order = Window.orderBy("timestamp_gmt")
    previous_state = F.lag("outside_statutory_band", 1, False).over(order)
    event_start = F.when(F.col("outside_statutory_band") & ~previous_state, 1).otherwise(0)
    result = result.withColumn(
        "event_sequence",
        F.sum(event_start).over(order.rowsBetween(Window.unboundedPreceding, 0)),
    )
    return result.withColumn(
        "event_id",
        F.when(
            F.col("outside_statutory_band"),
            F.concat(F.lit("EVT-"), F.lpad(F.col("event_sequence").cast("string"), 6, "0")),
        ),
    ).drop("event_sequence")


def main() -> None:
    parser = argparse.ArgumentParser(description="Build GB GridPulse curated marts")
    parser.add_argument("--demand-input", default="data/sample/demand_sample.csv")
    parser.add_argument("--frequency-input", default="data/sample/frequency_sample.csv")
    parser.add_argument("--output-root", default="data/processed")
    parser.add_argument("--summary-output", default="outputs/spark_daily_energy_summary")
    args = parser.parse_args()

    spark = SparkSession.builder.appName("GBGridPulseETL").getOrCreate()
    spark.conf.set("spark.sql.session.timeZone", "GMT")

    demand_raw = spark.read.option("header", True).option("inferSchema", True).csv(args.demand_input)
    frequency_raw = spark.read.option("header", True).option("inferSchema", True).csv(args.frequency_input)

    demand_gold = transform_demand(demand_raw)
    frequency_gold = transform_frequency(frequency_raw)

    demand_path = f"{args.output_root.rstrip('/')}/fact_demand"
    frequency_path = f"{args.output_root.rstrip('/')}/fact_frequency_event"
    daily_path = f"{args.output_root.rstrip('/')}/mart_daily_energy"

    demand_gold.write.mode("overwrite").partitionBy("year", "month").parquet(demand_path)
    frequency_gold.write.mode("overwrite").partitionBy("event_date").parquet(frequency_path)

    daily = (
        demand_gold.groupBy("settlement_date")
        .agg(
            F.max("national_demand_mw").alias("peak_demand_mw"),
            F.avg("national_demand_mw").alias("avg_demand_mw"),
            F.avg("renewable_share_proxy").alias("avg_renewable_share"),
            F.max("net_demand_proxy_mw").alias("peak_net_demand_mw"),
        )
        .withColumn("year", F.year("settlement_date"))
        .withColumn("month", F.month("settlement_date"))
    )
    daily.write.mode("overwrite").partitionBy("year", "month").parquet(daily_path)
    daily.orderBy("settlement_date").coalesce(1).write.mode("overwrite").option("header", True).csv(args.summary_output)

    print(f"Demand gold: {demand_path}")
    print(f"Frequency gold: {frequency_path}")
    print(f"Daily mart: {daily_path}")
    spark.stop()


if __name__ == "__main__":
    main()
