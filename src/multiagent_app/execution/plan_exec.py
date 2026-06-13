from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

import pandas as pd
import uuid
import matplotlib.pyplot as plt

ALLOWED_BASE_FIELDS = {
    "date","product","price","sales","positive_rate","salesperson","city","avg_rating","stock"
}
ALLOWED_DERIVED_FIELDS = {"revenue","year","month","year_month"}
ALLOWED_ALL_FIELDS = ALLOWED_BASE_FIELDS | ALLOWED_DERIVED_FIELDS

ALLOWED_OPS = {"==","!=","<","<=",">",">=","in","contains"}
ALLOWED_AGGS = {"sum","mean","max","min","count","weighted_mean"}


def _ensure_datetime(df: pd.DataFrame) -> pd.DataFrame:
    if "date" not in df.columns:
        raise ValueError("Missing required column: date")
    d = df.copy()
    d["date"] = pd.to_datetime(d["date"], errors="coerce")
    d = d.dropna(subset=["date"])
    return d


def _apply_derive(df: pd.DataFrame, derive: List[str]) -> pd.DataFrame:
    d = df.copy()
    for item in derive:
        if item == "revenue":
            d["price"] = pd.to_numeric(d["price"], errors="coerce")
            d["sales"] = pd.to_numeric(d["sales"], errors="coerce")
            d["revenue"] = d["price"] * d["sales"]
        elif item == "year":
            d["year"] = d["date"].dt.year
        elif item == "month":
            d["month"] = d["date"].dt.month
        elif item == "year_month":
            d["year_month"] = d["date"].dt.to_period("M").astype(str)
        else:
            raise ValueError(f"Unsupported derive field: {item}")
    return d


def _apply_date_scope(df: pd.DataFrame, date_scope: Dict[str, Any]) -> pd.DataFrame:
    d = df.copy()
    year = date_scope.get("year", None)
    month = date_scope.get("month", None)
    day = date_scope.get("day", None)

    if year is not None:
        d = d[d["date"].dt.year == int(year)]
    if month is not None:
        d = d[d["date"].dt.month == int(month)]
    if day is not None:
        d = d[d["date"].dt.day == int(day)]
    return d


def _apply_filters(df: pd.DataFrame, filters: List[Dict[str, Any]]) -> pd.DataFrame:
    d = df.copy()
    for f in filters:
        field = f.get("field")
        op = f.get("op")
        value = f.get("value")

        if field not in d.columns:
            raise ValueError(f"Filter field not in dataframe: {field}")
        if op not in ALLOWED_OPS:
            raise ValueError(f"Unsupported filter op: {op}")

        series = d[field]

        if op in {">",">=","<","<="}:
            series_num = pd.to_numeric(series, errors="coerce")
            val_num = float(value)
            if op == ">":
                d = d[series_num > val_num]
            elif op == ">=":
                d = d[series_num >= val_num]
            elif op == "<":
                d = d[series_num < val_num]
            else:
                d = d[series_num <= val_num]
        elif op == "==":
            d = d[series == value]
        elif op == "!=":
            d = d[series != value]
        elif op == "in":
            if not isinstance(value, list):
                raise ValueError("Filter op 'in' requires list value")
            d = d[series.isin(value)]
        elif op == "contains":
            d = d[series.astype(str).str.contains(str(value), na=False)]
    return d


def _agg_weighted_mean(group: pd.DataFrame, field: str, weight: str) -> float:
    x = pd.to_numeric(group[field], errors="coerce")
    w = pd.to_numeric(group[weight], errors="coerce")
    mask = x.notna() & w.notna() & (w != 0)
    if mask.sum() == 0:
        return float("nan")
    return float((x[mask] * w[mask]).sum() / w[mask].sum())


def _run_query(df: pd.DataFrame, query: Dict[str, Any]) -> pd.DataFrame:
    group_by = query.get("group_by", []) or []
    metrics = query.get("metrics", []) or []
    order_by = query.get("order_by", []) or []
    top_k = query.get("top_k", None)

    d = df.copy()
    dummy_key = None
    if not group_by:
        dummy_key = "__all__"
        d[dummy_key] = "ALL"
        group_by = [dummy_key]

    for g in group_by:
        if g not in d.columns:
            raise ValueError(f"group_by field not found: {g}")

    gb = d.groupby(group_by, dropna=False)

    out = gb.size().reset_index().drop(columns=[0])
    for m in metrics:
        field = m.get("field")
        agg = m.get("agg")
        alias = m.get("as") or f"{agg}_{field}"
        weight = m.get("weight")

        if agg not in ALLOWED_AGGS:
            raise ValueError(f"Unsupported agg: {agg}")
        if field not in d.columns:
            raise ValueError(f"Metric field not found: {field}")

        if agg == "weighted_mean":
            if not weight:
                raise ValueError("weighted_mean requires 'weight'")
            if weight not in d.columns:
                raise ValueError(f"Weight field not found: {weight}")
            tmp = gb.apply(lambda g: _agg_weighted_mean(g, field, weight)).reset_index(name=alias)
        else:
            if agg == "count":
                tmp = gb[field].count().reset_index(name=alias)
            else:
                tmp = gb[field].agg(agg).reset_index(name=alias)

        out = out.merge(tmp, on=group_by, how="left")

    for ob in order_by:
        f = ob.get("field")
        desc = bool(ob.get("desc", True))
        if f not in out.columns:
            raise ValueError(f"order_by field not found in result: {f}")
        out = out.sort_values(by=f, ascending=not desc)

    if top_k is not None:
        out = out.head(int(top_k))

    if dummy_key and dummy_key in out.columns:
        out = out.drop(columns=[dummy_key])

    return out.reset_index(drop=True)


def execute_plan_no_chart(df: pd.DataFrame, plan: Dict[str, Any]) -> Dict[str, Any]:
    d = _ensure_datetime(df)

    data_scope = plan.get("data_scope", {}) or {}
    date_scope = data_scope.get("date", {}) or {}
    filters = data_scope.get("filters", []) or []

    derive = plan.get("derive", []) or []
    query = plan.get("query", {}) or {}
    output = plan.get("output", {}) or {}

    needed_derived = set()
    def _collect_field(x):
        if isinstance(x, str) and x in ALLOWED_DERIVED_FIELDS:
            needed_derived.add(x)

    for f in filters:
        _collect_field(f.get("field"))
    for g in (query.get("group_by", []) or []):
        _collect_field(g)
    for m in (query.get("metrics", []) or []):
        _collect_field(m.get("field"))
        _collect_field(m.get("weight"))

    derive = list(set(derive) | needed_derived)
    for item in derive:
        if item not in ALLOWED_DERIVED_FIELDS:
            raise ValueError(f"derive contains unsupported field: {item}")

    d = _apply_derive(d, derive)
    d = _apply_date_scope(d, date_scope)
    d = _apply_filters(d, filters)

    df_out = _run_query(d, query)

    out_type = output.get("type", "table")
    result: Dict[str, Any] = {
        "table": [],
        "value": None,
        "chart_table": df_out.to_dict(orient="records"),
        "debug": {"rows_after_filter": int(len(d)), "derive_used": derive},
    }

    if out_type == "table":
        fields = output.get("fields")
        view = df_out[fields] if fields else df_out
        result["table"] = view.to_dict(orient="records")
    elif out_type == "value":
        value_field = output.get("value_field")
        if not value_field or value_field not in df_out.columns:
            raise ValueError("output.value requires valid value_field in result")
        result["value"] = None if df_out.empty else df_out.iloc[0][value_field]
        result["table"] = df_out.to_dict(orient="records")
    else:
        raise ValueError(f"Unsupported output.type: {out_type}")

    return result


def render_chart_from_table(chart_table: List[Dict[str, Any]], chart: Dict[str, Any] | None, out_dir: str = "outputs/charts") -> str:
    if not chart or not chart_table:
        return ""

    df_out = pd.DataFrame(chart_table)
    ctype = chart.get("type")
    x = chart.get("x")
    y = chart.get("y")
    title = chart.get("title", "")

    if ctype not in {"line","bar"}:
        raise ValueError(f"Unsupported chart type: {ctype}")
    if x not in df_out.columns or y not in df_out.columns:
        raise ValueError("Chart x/y not in chart_table")

    out_path_dir = Path(out_dir)
    out_path_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    suffix = uuid.uuid4().hex[:8]
    fig_path = out_path_dir / f"chart_{ctype}_{ts}_{suffix}.png"

    plt.figure()
    if ctype == "line":
        plt.plot(df_out[x], df_out[y])
        plt.xticks(rotation=45)
    else:
        plt.bar(df_out[x].astype(str), df_out[y])
        plt.xticks(rotation=45)

    if title:
        plt.title(title)
    plt.tight_layout()
    plt.savefig(fig_path, dpi=200)
    plt.close()
    return str(fig_path)
