import os
from typing import Any, Dict, List, Tuple

import numpy as np
import pandas as pd

REQUIRED_COLUMNS = [
    "Department",
    "Received",
    "Completed",
    "Pending",
    "Processing_Days",
]

COLUMN_ALIASES = {
    "department": "Department",
    "dept": "Department",
    "department_name": "Department",
    "received": "Received",
    "total_received": "Received",
    "applications_received": "Received",
    "completed": "Completed",
    "total_completed": "Completed",
    "applications_completed": "Completed",
    "pending": "Pending",
    "total_pending": "Pending",
    "applications_pending": "Pending",
    "processing_days": "Processing_Days",
    "avg_processing_days": "Processing_Days",
    "processing_time": "Processing_Days",
}


def allowed_file(filename: str, allowed_extensions: set) -> bool:
    """Check whether the uploaded file has an allowed CSV or Excel extension."""
    return "." in filename and filename.rsplit(".", 1)[1].lower() in allowed_extensions


def _normalize_column_name(col: Any) -> str:
    cleaned = str(col).strip().lower().replace(" ", "_").replace("-", "_")
    return COLUMN_ALIASES.get(cleaned, str(col).strip())


def load_and_validate_dataframe(
    file_path: str, filename: str
) -> Tuple[pd.DataFrame, List[str]]:
    """
    Read a CSV or Excel dataset using Pandas and validate schema, types,
    non-negativity, uniqueness, and application count consistency.
    """
    errors: List[str] = []
    ext = os.path.splitext(filename)[1].lower()

    try:
        if ext == ".csv":
            df = pd.read_csv(file_path)
        elif ext in {".xlsx", ".xls"}:
            df = pd.read_excel(file_path)
        else:
            return pd.DataFrame(), [
                f"Unsupported file format '{ext}'. Please upload a .csv, .xlsx, or .xls file."
            ]
    except Exception as exc:
        return pd.DataFrame(), [f"Could not read file '{filename}': {exc}"]

    if df.empty or len(df.columns) == 0:
        return pd.DataFrame(), ["The uploaded file is empty or contains no data rows."]

    # Drop completely empty trailing rows often left by Excel/CSV exports
    df = df.dropna(how="all").reset_index(drop=True)
    if df.empty:
        return pd.DataFrame(), ["The uploaded file contains only blank rows."]

    # Normalize column headers
    df.columns = [_normalize_column_name(c) for c in df.columns]

    missing_cols = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing_cols:
        return pd.DataFrame(), [
            f"Missing required column(s): {', '.join(missing_cols)}. "
            f"Expected columns: {', '.join(REQUIRED_COLUMNS)}."
        ]

    # Keep only canonical columns in canonical order
    df = df[REQUIRED_COLUMNS].copy()

    # Validate Department names
    df["Department"] = df["Department"].astype(str).str.strip()
    invalid_dept_mask = df["Department"].isin(["", "nan", "None", "null"])
    if invalid_dept_mask.any():
        bad_rows = [str(idx + 2) for idx in df.index[invalid_dept_mask]]
        errors.append(
            f"Missing or blank Department name at spreadsheet row(s): {', '.join(bad_rows)}."
        )

    # Check duplicate department names (case-insensitive)
    dept_lower = df["Department"].str.lower()
    if dept_lower.duplicated().any():
        dups = df.loc[dept_lower.duplicated(keep=False), "Department"].unique().tolist()
        errors.append(
            f"Duplicate department entries found ({', '.join(dups)}). "
            "Each department should appear only once."
        )

    # Validate numeric fields
    numeric_cols = ["Received", "Completed", "Pending", "Processing_Days"]
    for col in numeric_cols:
        raw_series = df[col]
        converted = pd.to_numeric(raw_series, errors="coerce")
        nan_mask = converted.isna()
        if nan_mask.any():
            bad_rows = [str(idx + 2) for idx in df.index[nan_mask]]
            errors.append(
                f"Column '{col}' contains non-numeric or missing values at row(s): {', '.join(bad_rows)}."
            )
            continue

        if (converted < 0).any():
            bad_rows = [str(idx + 2) for idx in df.index[converted < 0]]
            errors.append(
                f"Column '{col}' cannot contain negative numbers (row(s): {', '.join(bad_rows)})."
            )

        if col in {"Received", "Completed", "Pending"}:
            non_int_mask = (converted % 1) != 0
            if non_int_mask.any():
                bad_rows = [str(idx + 2) for idx in df.index[non_int_mask]]
                errors.append(
                    f"Column '{col}' must contain whole integers (row(s): {', '.join(bad_rows)})."
                )
            else:
                df[col] = converted.astype(int)
        else:
            df[col] = converted.astype(float).round(2)

    if errors:
        return pd.DataFrame(), errors

    # Logical consistency checks
    mismatch_mask = (df["Completed"] + df["Pending"]) != df["Received"]
    if mismatch_mask.any():
        mismatch_details = []
        for idx, row in df[mismatch_mask].iterrows():
            mismatch_details.append(
                f"Row {idx + 2} ({row['Department']}): "
                f"Completed ({row['Completed']}) + Pending ({row['Pending']}) "
                f"does not equal Received ({row['Received']})"
            )
        errors.extend(mismatch_details)

    if (df["Received"] == 0).all():
        errors.append("Dataset must have at least one department with Received > 0.")

    if errors:
        return pd.DataFrame(), errors

    return df.reset_index(drop=True), []


def analyze_workload(records: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Calculate verified public service workload metrics using Pandas and NumPy.
    Returns summary KPIs, department-level metrics, overload classification, and chart series.
    """
    if not records:
        return {
            "has_data": False,
            "summary": {},
            "departments": [],
            "insights": {},
            "charts": {},
        }

    df = pd.DataFrame(records).copy()
    df["Received"] = df["Received"].astype(int)
    df["Completed"] = df["Completed"].astype(int)
    df["Pending"] = df["Pending"].astype(int)
    df["Processing_Days"] = df["Processing_Days"].astype(float)

    total_received = int(df["Received"].sum())
    total_completed = int(df["Completed"].sum())
    total_pending = int(df["Pending"].sum())

    overall_completion_rate = (
        round((total_completed / total_received) * 100, 2) if total_received > 0 else 0.0
    )
    overall_pending_rate = (
        round((total_pending / total_received) * 100, 2) if total_received > 0 else 0.0
    )
    avg_processing_days = round(float(df["Processing_Days"].mean()), 2)
    weighted_processing_days = (
        round(
            float(np.average(df["Processing_Days"], weights=df["Received"])),
            2,
        )
        if total_received > 0
        else avg_processing_days
    )

    # Department rates via NumPy safe division
    df["completion_rate"] = np.where(
        df["Received"] > 0, (df["Completed"] / df["Received"]) * 100, 0.0
    ).round(2)
    df["pending_rate"] = np.where(
        df["Received"] > 0, (df["Pending"] / df["Received"]) * 100, 0.0
    ).round(2)
    df["pending_share"] = (
        np.where(total_pending > 0, (df["Pending"] / total_pending) * 100, 0.0)
    ).round(2)
    df["workload_share"] = (
        np.where(total_received > 0, (df["Received"] / total_received) * 100, 0.0)
    ).round(2)

    max_pending = float(df["Pending"].max()) if df["Pending"].max() > 0 else 1.0
    max_days = float(df["Processing_Days"].max()) if df["Processing_Days"].max() > 0 else 1.0

    # Composite Workload Pressure Score (0-100):
    # 40% relative pending volume + 35% relative processing time + 25% pending rate
    df["pressure_score"] = (
        0.40 * (df["Pending"] / max_pending) * 100
        + 0.35 * (df["Processing_Days"] / max_days) * 100
        + 0.25 * df["pending_rate"]
    ).round(2)

    df["efficiency_score"] = (100 - (df["pressure_score"] * 0.65)).clip(0, 100).round(2)

    mean_pending = float(df["Pending"].mean())
    mean_days = float(df["Processing_Days"].mean())

    def classify_status(row: pd.Series) -> Tuple[str, str]:
        if row["Pending"] == 0 and row["completion_rate"] == 100.0:
            return "Optimal", "Zero pending backlog with 100% completion."
        if row["pressure_score"] >= 70 or (
            row["pending_rate"] >= 30 and row["Pending"] >= mean_pending
        ):
            return (
                "Overloaded",
                "High pending backlog, slower processing cycle, and elevated workload pressure.",
            )
        if row["pressure_score"] >= 45 or row["Processing_Days"] > mean_days:
            return (
                "Moderate",
                "Manageable workload, though processing speed or pending share warrants monitoring.",
            )
        return (
            "Optimal",
            "Healthy completion rate and faster-than-average application turnaround.",
        )

    statuses = df.apply(classify_status, axis=1)
    df["status"] = [s[0] for s in statuses]
    df["status_reason"] = [s[1] for s in statuses]

    # Sort copy for ranking insights
    pending_sorted = df.sort_values(
        by=["Pending", "Processing_Days", "Received"], ascending=[False, False, False]
    )
    highest_pending_row = pending_sorted.iloc[0]

    highest_received_row = df.sort_values(
        by=["Received", "Pending"], ascending=[False, False]
    ).iloc[0]

    lowest_completion_row = df.sort_values(
        by=["completion_rate", "Pending"], ascending=[True, False]
    ).iloc[0]

    highest_completion_row = df.sort_values(
        by=["completion_rate", "Processing_Days"], ascending=[False, True]
    ).iloc[0]

    slowest_row = df.sort_values(
        by=["Processing_Days", "Pending"], ascending=[False, False]
    ).iloc[0]

    fastest_row = df.sort_values(
        by=["Processing_Days", "completion_rate"], ascending=[True, False]
    ).iloc[0]

    overloaded_list = df[df["status"] == "Overloaded"]["Department"].tolist()
    moderate_list = df[df["status"] == "Moderate"]["Department"].tolist()
    optimal_list = df[df["status"] == "Optimal"]["Department"].tolist()

    departments_output: List[Dict[str, Any]] = []
    for _, row in df.iterrows():
        departments_output.append(
            {
                "department": row["Department"],
                "received": int(row["Received"]),
                "completed": int(row["Completed"]),
                "pending": int(row["Pending"]),
                "processing_days": round(float(row["Processing_Days"]), 2),
                "completion_rate": float(row["completion_rate"]),
                "pending_rate": float(row["pending_rate"]),
                "pending_share": float(row["pending_share"]),
                "workload_share": float(row["workload_share"]),
                "pressure_score": float(row["pressure_score"]),
                "efficiency_score": float(row["efficiency_score"]),
                "status": row["status"],
                "status_reason": row["status_reason"],
            }
        )

    summary = {
        "total_received": total_received,
        "total_completed": total_completed,
        "total_pending": total_pending,
        "completion_rate": overall_completion_rate,
        "pending_rate": overall_pending_rate,
        "avg_processing_days": avg_processing_days,
        "weighted_processing_days": weighted_processing_days,
        "mean_pending_per_dept": round(mean_pending, 2),
        "department_count": int(len(df)),
        "overloaded_count": len(overloaded_list),
        "moderate_count": len(moderate_list),
        "optimal_count": len(optimal_list),
    }

    insights = {
        "highest_pending_dept": highest_pending_row["Department"],
        "highest_pending_count": int(highest_pending_row["Pending"]),
        "highest_pending_share": float(highest_pending_row["pending_share"]),
        "highest_received_dept": highest_received_row["Department"],
        "highest_received_count": int(highest_received_row["Received"]),
        "lowest_completion_dept": lowest_completion_row["Department"],
        "lowest_completion_rate": float(lowest_completion_row["completion_rate"]),
        "highest_completion_dept": highest_completion_row["Department"],
        "highest_completion_rate": float(highest_completion_row["completion_rate"]),
        "slowest_dept": slowest_row["Department"],
        "slowest_days": round(float(slowest_row["Processing_Days"]), 2),
        "fastest_dept": fastest_row["Department"],
        "fastest_days": round(float(fastest_row["Processing_Days"]), 2),
        "overloaded_departments": overloaded_list,
        "moderate_departments": moderate_list,
        "optimal_departments": optimal_list,
    }

    charts = {
        "labels": df["Department"].tolist(),
        "received": [int(x) for x in df["Received"].tolist()],
        "completed": [int(x) for x in df["Completed"].tolist()],
        "pending": [int(x) for x in df["Pending"].tolist()],
        "processing_days": [round(float(x), 2) for x in df["Processing_Days"].tolist()],
        "completion_rates": [float(x) for x in df["completion_rate"].tolist()],
        "pressure_scores": [float(x) for x in df["pressure_score"].tolist()],
    }

    return {
        "has_data": True,
        "summary": summary,
        "departments": departments_output,
        "insights": insights,
        "charts": charts,
    }
