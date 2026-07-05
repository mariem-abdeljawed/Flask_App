from typing import Any

from app.db import fetch_all

MODEL_FIELD_MAP = {
    "rf": "rf_forecast",
    "prophet": "prophet_forecast",
    "prophet_events": "prophet_events_forecast",
}

FORECAST_COMPARISON_QUERY = """
WITH real_monthly AS (
    SELECT
        produit_key,
        YEAR(date_time) AS [year],
        MONTH(date_time) AS [month],
        SUM(quantity) AS real_quantity
    FROM dbo.FactSales2
    WHERE (? IS NULL OR produit_key = ?)
      AND (? IS NULL OR YEAR(date_time) = ?)
    GROUP BY produit_key, YEAR(date_time), MONTH(date_time)
),
rf AS (
    SELECT produit_key, [year], [month], forecast_quantity AS rf_forecast
    FROM dbo.Forecast_RF_Monthly
    WHERE (? IS NULL OR produit_key = ?)
      AND (? IS NULL OR [year] = ?)
),
prophet AS (
    SELECT produit_key, [year], [month], forecast_quantity AS prophet_forecast
    FROM dbo.Forecast_Prophet_Monthly
    WHERE (? IS NULL OR produit_key = ?)
      AND (? IS NULL OR [year] = ?)
),
prophet_events AS (
    SELECT
        produit_key,
        YEAR(ds) AS [year],
        MONTH(ds) AS [month],
        yhat AS prophet_events_forecast
    FROM dbo.Forecast_Prophet_Events
    WHERE (? IS NULL OR produit_key = ?)
      AND (? IS NULL OR YEAR(ds) = ?)
),
all_keys AS (
    SELECT produit_key, [year], [month] FROM real_monthly
    UNION
    SELECT produit_key, [year], [month] FROM rf
    UNION
    SELECT produit_key, [year], [month] FROM prophet
    UNION
    SELECT produit_key, [year], [month] FROM prophet_events
)
SELECT
    k.produit_key,
    d.[Copy of name] AS nom_produit,
    k.[year],
    k.[month],
    r.real_quantity,
    f.rf_forecast,
    p.prophet_forecast,
    pe.prophet_events_forecast
FROM all_keys k
LEFT JOIN dbo.dimproduit d ON d.produit_key = k.produit_key
LEFT JOIN real_monthly r
    ON r.produit_key = k.produit_key AND r.[year] = k.[year] AND r.[month] = k.[month]
LEFT JOIN rf f
    ON f.produit_key = k.produit_key AND f.[year] = k.[year] AND f.[month] = k.[month]
LEFT JOIN prophet p
    ON p.produit_key = k.produit_key AND p.[year] = k.[year] AND p.[month] = k.[month]
LEFT JOIN prophet_events pe
    ON pe.produit_key = k.produit_key AND pe.[year] = k.[year] AND pe.[month] = k.[month]
ORDER BY k.produit_key, k.[year], k.[month];
"""

PRODUCTS_QUERY = """
SELECT DISTINCT p.produit_key, d.[Copy of name] AS nom_produit
FROM (
    SELECT produit_key FROM dbo.FactSales2
    UNION
    SELECT produit_key FROM dbo.Forecast_RF_Monthly
    UNION
    SELECT produit_key FROM dbo.Forecast_Prophet_Monthly
    UNION
    SELECT produit_key FROM dbo.Forecast_Prophet_Events
) AS p
INNER JOIN dbo.dimproduit d ON d.produit_key = p.produit_key
ORDER BY d.[Copy of name];
"""

ALERT_COVERAGE_QUERY = """
WITH sold AS (
    SELECT produit_key, SUM(quantity) AS sold_qty
    FROM dbo.FactSales2
    WHERE (? IS NULL OR YEAR(date_time) = ?)
    GROUP BY produit_key
),
forecast_union AS (
    SELECT produit_key FROM dbo.Forecast_RF_Monthly WHERE (? IS NULL OR [year] = ?)
    UNION ALL
    SELECT produit_key FROM dbo.Forecast_Prophet_Monthly WHERE (? IS NULL OR [year] = ?)
    UNION ALL
    SELECT produit_key FROM dbo.Forecast_Prophet_Events WHERE (? IS NULL OR YEAR(ds) = ?)
),
forecast AS (
    SELECT produit_key, COUNT(*) AS forecast_rows
    FROM forecast_union
    GROUP BY produit_key
),
sold_not_forecast AS (
    SELECT TOP (?) s.produit_key, s.sold_qty
    FROM sold s
    LEFT JOIN forecast f ON f.produit_key = s.produit_key
    WHERE f.produit_key IS NULL
    ORDER BY s.sold_qty DESC
),
forecast_not_sold AS (
    SELECT TOP (?) f.produit_key, f.forecast_rows
    FROM forecast f
    LEFT JOIN sold s ON s.produit_key = f.produit_key
    WHERE s.produit_key IS NULL
    ORDER BY f.forecast_rows DESC
)
SELECT
    (SELECT COUNT(*) FROM sold_not_forecast) AS sold_not_forecast_count,
    (SELECT COUNT(*) FROM forecast_not_sold) AS forecast_not_sold_count;
"""

ALERT_SOLD_NOT_FORECAST_QUERY = """
WITH sold AS (
    SELECT produit_key, SUM(quantity) AS sold_qty
    FROM dbo.FactSales2
    WHERE (? IS NULL OR YEAR(date_time) = ?)
    GROUP BY produit_key
),
forecast_union AS (
    SELECT produit_key FROM dbo.Forecast_RF_Monthly WHERE (? IS NULL OR [year] = ?)
    UNION
    SELECT produit_key FROM dbo.Forecast_Prophet_Monthly WHERE (? IS NULL OR [year] = ?)
    UNION
    SELECT produit_key FROM dbo.Forecast_Prophet_Events WHERE (? IS NULL OR YEAR(ds) = ?)
)
SELECT TOP (?) s.produit_key, d.[Copy of name] AS nom_produit, s.sold_qty
FROM sold s
LEFT JOIN forecast_union f ON f.produit_key = s.produit_key
LEFT JOIN dbo.dimproduit d ON d.produit_key = s.produit_key
WHERE f.produit_key IS NULL
ORDER BY s.sold_qty DESC;
"""

ALERT_FORECAST_NOT_SOLD_QUERY = """
WITH sold AS (
    SELECT DISTINCT produit_key
    FROM dbo.FactSales2
    WHERE (? IS NULL OR YEAR(date_time) = ?)
),
forecast_union AS (
    SELECT produit_key FROM dbo.Forecast_RF_Monthly WHERE (? IS NULL OR [year] = ?)
    UNION ALL
    SELECT produit_key FROM dbo.Forecast_Prophet_Monthly WHERE (? IS NULL OR [year] = ?)
    UNION ALL
    SELECT produit_key FROM dbo.Forecast_Prophet_Events WHERE (? IS NULL OR YEAR(ds) = ?)
),
forecast AS (
    SELECT produit_key, COUNT(*) AS forecast_rows
    FROM forecast_union
    GROUP BY produit_key
)
SELECT TOP (?) f.produit_key, d.[Copy of name] AS nom_produit, f.forecast_rows
FROM forecast f
LEFT JOIN sold s ON s.produit_key = f.produit_key
LEFT JOIN dbo.dimproduit d ON d.produit_key = f.produit_key
WHERE s.produit_key IS NULL
ORDER BY f.forecast_rows DESC;
"""


def get_products() -> list[dict[str, Any]]:
    rows = fetch_all(PRODUCTS_QUERY)
    return [
        {
            "produit_key": int(row["produit_key"]),
            "nom_produit": row["nom_produit"],
        }
        for row in rows
    ]


def get_forecast_comparison(
    produit_key: int | None = None,
    year: int | None = None,
    model: str | None = None,
) -> list[dict[str, Any]]:
    params = (
        produit_key, produit_key, year, year,
        produit_key, produit_key, year, year,
        produit_key, produit_key, year, year,
        produit_key, produit_key, year, year,
    )
    rows = fetch_all(FORECAST_COMPARISON_QUERY, params)

    normalized: list[dict[str, Any]] = []
    selected_field = MODEL_FIELD_MAP.get((model or "").lower())

    for row in rows:
        item = {
            "produit_key": row["produit_key"],
            "nom_produit": row.get("nom_produit"),
            "year": row["year"],
            "month": row["month"],
            "real_quantity": _to_float(row.get("real_quantity")),
            "rf_forecast": _to_float(row.get("rf_forecast")),
            "prophet_forecast": _to_float(row.get("prophet_forecast")),
            "prophet_events_forecast": _to_float(row.get("prophet_events_forecast")),
        }
        if selected_field:
            item["selected_model"] = model
            item["selected_forecast"] = item.get(selected_field)

        normalized.append(item)
    return normalized


def _to_float(value: Any) -> float | None:
    if value is None:
        return None
    return float(value)


def get_coverage_alerts(year: int | None = None, limit: int = 10) -> dict[str, Any]:
    summary_rows = fetch_all(
        ALERT_COVERAGE_QUERY,
        (year, year, year, year, year, year, year, year, limit, limit),
    )
    summary = summary_rows[0] if summary_rows else {}

    sold_not_forecast_rows = fetch_all(
        ALERT_SOLD_NOT_FORECAST_QUERY,
        (year, year, year, year, year, year, year, year, limit),
    )
    forecast_not_sold_rows = fetch_all(
        ALERT_FORECAST_NOT_SOLD_QUERY,
        (year, year, year, year, year, year, year, year, limit),
    )

    return {
        "year": year,
        "sold_not_forecast_count": int(summary.get("sold_not_forecast_count", 0) or 0),
        "forecast_not_sold_count": int(summary.get("forecast_not_sold_count", 0) or 0),
        "sold_not_forecast_items": [
            {
                "produit_key": int(row["produit_key"]),
                "nom_produit": row.get("nom_produit"),
                "sold_qty": float(row["sold_qty"]),
            }
            for row in sold_not_forecast_rows
        ],
        "forecast_not_sold_items": [
            {
                "produit_key": int(row["produit_key"]),
                "nom_produit": row.get("nom_produit"),
                "forecast_rows": int(row["forecast_rows"]),
            }
            for row in forecast_not_sold_rows
        ],
    }