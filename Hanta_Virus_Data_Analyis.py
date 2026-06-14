"""
Hantavirus global registry analysis.

Run:
    py Hanta_Virus_Data_Analyis.py

Outputs:
    outputs/Hantavirus_Global_Registry_Report.pdf
    outputs/charts/*.png
    outputs/tables/*.csv
"""

from __future__ import annotations

import html
import csv
import re
import textwrap
import time
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import FuncFormatter
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Image,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

plt.switch_backend("Agg")
try:
    plt.style.use("seaborn-v0_8-whitegrid")
except OSError:
    plt.style.use("ggplot")


ROOT = Path(__file__).resolve().parent
DATA_FILE = ROOT / "Hantavirus_Andes_Global_Registry.csv"
OUTPUT_DIR = ROOT / "outputs"
CHART_DIR = OUTPUT_DIR / "charts"
TABLE_DIR = OUTPUT_DIR / "tables"
REPORT_PATH = OUTPUT_DIR / "Hantavirus_Global_Registry_Report.pdf"

for folder in (OUTPUT_DIR, CHART_DIR, TABLE_DIR):
    folder.mkdir(parents=True, exist_ok=True)


COLORS = {
    "ink": "#172033",
    "muted": "#64748B",
    "grid": "#D7DEE8",
    "blue": "#2563EB",
    "teal": "#0F766E",
    "gold": "#D97706",
    "orange": "#EA580C",
    "rose": "#E11D48",
    "violet": "#7C3AED",
    "slate": "#334155",
    "pale": "#F8FAFC",
}


def clean_name(value: object) -> str:
    value = re.sub(r"[^0-9a-zA-Z]+", "_", str(value).strip().lower())
    return re.sub(r"_+", "_", value).strip("_")


def fix_mojibake(value: object) -> object:
    if not isinstance(value, str):
        return value
    if "Ã" not in value and "Â" not in value:
        return value
    try:
        return value.encode("latin1").decode("utf-8")
    except UnicodeError:
        return value


def esc(value: object) -> str:
    if pd.isna(value):
        return "N/A"
    return html.escape(str(value))


def fmt_int(value: object) -> str:
    try:
        return f"{int(round(float(value))):,}"
    except (TypeError, ValueError):
        return "N/A"


def fmt_num(value: object, digits: int = 1) -> str:
    try:
        return f"{float(value):,.{digits}f}"
    except (TypeError, ValueError):
        return "N/A"


def fmt_pct(value: object) -> str:
    try:
        value = float(value)
        if abs(value) <= 1:
            value *= 100
        return f"{value:.1f}%"
    except (TypeError, ValueError):
        return "N/A"


def safe_rate(numerator: pd.Series, denominator: pd.Series) -> pd.Series:
    numerator = pd.to_numeric(numerator, errors="coerce")
    denominator = pd.to_numeric(denominator, errors="coerce")
    return pd.Series(np.where(denominator > 0, numerator / denominator, np.nan), index=numerator.index)


def wrap_label(value: object, width: int = 22) -> str:
    return "\n".join(textwrap.wrap(str(value), width=width, break_long_words=False))


def style_axis(ax, title: str, subtitle: str | None = None) -> None:
    ax.set_title(title, loc="left", fontsize=15, fontweight="bold", color=COLORS["ink"], pad=14)
    if subtitle:
        ax.text(
            0,
            1.02,
            subtitle,
            transform=ax.transAxes,
            ha="left",
            va="bottom",
            fontsize=9,
            color=COLORS["muted"],
        )
    ax.grid(axis="y", color=COLORS["grid"], linewidth=0.8, alpha=0.7)
    ax.grid(axis="x", color=COLORS["grid"], linewidth=0.6, alpha=0.4)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    ax.spines["left"].set_color(COLORS["grid"])
    ax.spines["bottom"].set_color(COLORS["grid"])
    ax.tick_params(colors=COLORS["slate"], labelsize=9)


def save_chart(fig, name: str) -> Path:
    path = CHART_DIR / f"{clean_name(name)}.png"
    fig.savefig(path, dpi=220, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return path


def load_registry(path: Path = DATA_FILE) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(f"Expected data file not found: {path}")

    df = read_csv_flexible(path)
    df.columns = [clean_name(col) for col in df.columns]

    text_cols = [col for col in df.columns if pd.api.types.is_object_dtype(df[col]) or pd.api.types.is_string_dtype(df[col])]
    for col in text_cols:
        df[col] = df[col].map(fix_mojibake).astype(str).str.strip()

    for col in ["year", "month", "cases", "deaths", "cfr_percent", "latitude", "longitude"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    df["event_date"] = pd.to_datetime(
        {
            "year": df["year"].fillna(1).astype(int),
            "month": df["month"].fillna(1).astype(int),
            "day": 1,
        },
        errors="coerce",
    )
    df["calculated_cfr_percent"] = safe_rate(df["deaths"], df["cases"]) * 100
    df["cfr_percent"] = df["cfr_percent"].fillna(df["calculated_cfr_percent"])
    df["survivors"] = df["cases"] - df["deaths"]
    df["case_fatality_band"] = pd.cut(
        df["cfr_percent"],
        bins=[-0.1, 5, 20, 40, 100],
        labels=["Low", "Moderate", "High", "Very high"],
    )
    return df


def read_csv_flexible(path: Path) -> pd.DataFrame:
    try:
        return pd.read_csv(path, encoding="utf-8-sig")
    except pd.errors.ParserError:
        with path.open("r", encoding="utf-8-sig", errors="replace", newline="") as handle:
            rows = list(csv.reader(handle))
        if not rows:
            return pd.DataFrame()

        header = rows[0]
        width = len(header)
        fixed_rows = []
        for row in rows[1:]:
            if len(row) < width:
                row = row + [""] * (width - len(row))
            elif len(row) > width:
                row = row[: width - 1] + [", ".join(row[width - 1 :])]
            fixed_rows.append(row)
        return pd.DataFrame(fixed_rows, columns=header)


def summarize_data(df: pd.DataFrame) -> dict[str, object]:
    top_country = df.groupby("country")["cases"].sum().sort_values(ascending=False)
    deadliest = df.sort_values("deaths", ascending=False).iloc[0]
    highest_cfr = df[df["cases"] >= 5].sort_values("cfr_percent", ascending=False).iloc[0]
    return {
        "records": len(df),
        "countries": df["country"].nunique(),
        "species": df["hantavirus_species"].nunique(),
        "cases": df["cases"].sum(),
        "deaths": df["deaths"].sum(),
        "overall_cfr": df["deaths"].sum() / df["cases"].sum(),
        "year_min": int(df["year"].min()),
        "year_max": int(df["year"].max()),
        "top_country": top_country.index[0],
        "top_country_cases": top_country.iloc[0],
        "deadliest_event": deadliest["event_name"],
        "deadliest_deaths": deadliest["deaths"],
        "highest_cfr_event": highest_cfr["event_name"],
        "highest_cfr": highest_cfr["cfr_percent"],
    }


def barh_chart(data, label_col, value_col, title, subtitle, xlabel, color=COLORS["blue"]):
    data = data.sort_values(value_col)
    fig, ax = plt.subplots(figsize=(9.5, 5.2))
    labels = data[label_col].map(lambda x: wrap_label(x, 26))
    ax.barh(labels, data[value_col], color=color, edgecolor="white", linewidth=1)
    ax.set_xlabel(xlabel, color=COLORS["slate"])
    style_axis(ax, title, subtitle)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{x:,.0f}"))
    for i, value in enumerate(data[value_col]):
        ax.text(value, i, f" {value:,.0f}", va="center", fontsize=8.5, color=COLORS["ink"])
    return fig


def make_charts(df: pd.DataFrame) -> list[dict[str, str]]:
    charts: list[dict[str, str]] = []

    country = df.groupby("country", as_index=False).agg(cases=("cases", "sum"), deaths=("deaths", "sum"))
    country["cfr_percent"] = safe_rate(country["deaths"], country["cases"]) * 100
    path = save_chart(
        barh_chart(
            country,
            "country",
            "cases",
            "Case burden by country",
            "Total cases across registry events",
            "Cases",
            COLORS["blue"],
        ),
        "country_case_burden",
    )
    charts.append({"title": "Case burden by country", "path": str(path), "insight": f"{country.sort_values('cases').iloc[-1]['country']} carries the largest event burden in this registry."})

    path = save_chart(
        barh_chart(
            country[country["cases"] > 0],
            "country",
            "cfr_percent",
            "Case fatality rate by country",
            "Country-level deaths divided by cases",
            "CFR (%)",
            COLORS["rose"],
        ),
        "country_cfr",
    )
    charts.append({"title": "Case fatality rate by country", "path": str(path), "insight": "CFR highlights severity, while the prior chart highlights absolute burden."})

    species = df.groupby("hantavirus_species", as_index=False).agg(cases=("cases", "sum"), deaths=("deaths", "sum"))
    species["cfr_percent"] = safe_rate(species["deaths"], species["cases"]) * 100
    fig, ax = plt.subplots(figsize=(9.8, 5.4))
    x = np.arange(len(species))
    width = 0.38
    ax.bar(x - width / 2, species["cases"], width, label="Cases", color=COLORS["blue"])
    ax.bar(x + width / 2, species["deaths"], width, label="Deaths", color=COLORS["rose"])
    ax.set_xticks(x)
    ax.set_xticklabels([wrap_label(v, 16) for v in species["hantavirus_species"]], rotation=0, ha="center")
    ax.set_ylabel("Records")
    ax.legend(frameon=False, ncol=2, loc="upper left")
    style_axis(ax, "Cases and deaths by virus species", "Species-level burden and mortality in the registry")
    path = save_chart(fig, "species_cases_deaths")
    charts.append({"title": "Cases and deaths by virus species", "path": str(path), "insight": f"{species.sort_values('cases').iloc[-1]['hantavirus_species']} contributes the most cases."})

    fig, ax = plt.subplots(figsize=(9.3, 5))
    ax.scatter(
        df["cases"],
        df["cfr_percent"],
        s=np.sqrt(df["cases"].clip(lower=1)) * 38,
        c=df["deaths"],
        cmap="magma",
        alpha=0.78,
        edgecolor="white",
        linewidth=1,
    )
    for _, row in df.iterrows():
        if row["cases"] >= df["cases"].quantile(0.75) or row["cfr_percent"] >= df["cfr_percent"].quantile(0.85):
            ax.annotate(row["country"], (row["cases"], row["cfr_percent"]), fontsize=7.8, xytext=(4, 4), textcoords="offset points")
    ax.set_xlabel("Cases")
    ax.set_ylabel("CFR (%)")
    style_axis(ax, "Event severity positioning", "Bubble size follows cases; color follows deaths")
    cbar = fig.colorbar(ax.collections[0], ax=ax)
    cbar.set_label("Deaths")
    path = save_chart(fig, "event_severity_positioning")
    charts.append({"title": "Event severity positioning", "path": str(path), "insight": "The scatter separates high-volume events from smaller but high-fatality events."})

    timeline = df.sort_values("event_date").copy()
    fig, ax = plt.subplots(figsize=(10, 4.9))
    ax.vlines(timeline["event_date"], 0, timeline["cases"], color=COLORS["teal"], alpha=0.62, linewidth=2)
    ax.scatter(timeline["event_date"], timeline["cases"], s=np.sqrt(timeline["cases"]) * 34, color=COLORS["orange"], edgecolor="white", zorder=3)
    ax.set_ylabel("Cases")
    style_axis(ax, "Registry event timeline", "Vertical stems show event case counts over time")
    path = save_chart(fig, "event_timeline")
    charts.append({"title": "Registry event timeline", "path": str(path), "insight": f"The registry spans {int(df['year'].min())}-{int(df['year'].max())}, mixing historic outbreaks with recent surveillance events."})

    monthly = df.groupby("month", as_index=False).agg(cases=("cases", "sum"), deaths=("deaths", "sum"))
    month_labels = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    fig, ax = plt.subplots(figsize=(9.4, 4.8))
    ax.bar(monthly["month"], monthly["cases"], color=COLORS["gold"], edgecolor="white")
    ax.plot(monthly["month"], monthly["deaths"], color=COLORS["rose"], marker="o", linewidth=2.2, label="Deaths")
    ax.set_xticks(range(1, 13))
    ax.set_xticklabels(month_labels)
    ax.set_ylabel("Records")
    ax.legend(frameon=False)
    style_axis(ax, "Seasonality signal", "Cases by event month with deaths overlaid")
    path = save_chart(fig, "seasonality_signal")
    charts.append({"title": "Seasonality signal", "path": str(path), "insight": "The month view is useful for spotting event timing concentration in this small registry."})

    transmission = df.groupby("transmission", as_index=False).agg(cases=("cases", "sum"), deaths=("deaths", "sum"))
    transmission["cfr_percent"] = safe_rate(transmission["deaths"], transmission["cases"]) * 100
    path = save_chart(
        barh_chart(
            transmission,
            "transmission",
            "cfr_percent",
            "CFR by transmission route",
            "Deaths divided by cases for each route",
            "CFR (%)",
            COLORS["violet"],
        ),
        "transmission_cfr",
    )
    charts.append({"title": "CFR by transmission route", "path": str(path), "insight": "Transmission-route CFR makes the severity comparison more interpretable than case counts alone."})

    host = df.groupby("host_reservoir", as_index=False).agg(cases=("cases", "sum"), deaths=("deaths", "sum"))
    path = save_chart(
        barh_chart(
            host,
            "host_reservoir",
            "cases",
            "Reservoir host case burden",
            "Events grouped by recorded reservoir host",
            "Cases",
            COLORS["teal"],
        ),
        "host_reservoir_case_burden",
    )
    charts.append({"title": "Reservoir host case burden", "path": str(path), "insight": "Reservoir grouping connects human surveillance records back to ecological context."})

    fig, ax = plt.subplots(figsize=(9.4, 5.1))
    sc = ax.scatter(
        df["longitude"],
        df["latitude"],
        s=np.sqrt(df["cases"].clip(lower=1)) * 26,
        c=df["cfr_percent"],
        cmap="inferno",
        alpha=0.78,
        edgecolor="white",
        linewidth=1,
    )
    for _, row in df.iterrows():
        if row["cases"] >= df["cases"].quantile(0.75):
            ax.annotate(row["country"], (row["longitude"], row["latitude"]), fontsize=7.5, xytext=(4, 4), textcoords="offset points")
    ax.set_xlabel("Longitude")
    ax.set_ylabel("Latitude")
    style_axis(ax, "Geographic registry footprint", "Bubble size follows cases; color follows CFR")
    cbar = fig.colorbar(sc, ax=ax)
    cbar.set_label("CFR (%)")
    path = save_chart(fig, "geographic_registry_footprint")
    charts.append({"title": "Geographic registry footprint", "path": str(path), "insight": "The map-like view shows the registry's Americas-heavy Andes context plus global comparator events."})

    composition = df.groupby("outbreak_type")["cases"].sum().sort_values(ascending=False)
    fig, ax = plt.subplots(figsize=(8.8, 4.8))
    ax.bar(composition.index.map(lambda x: wrap_label(x, 16)), composition.values, color=[COLORS["blue"], COLORS["teal"], COLORS["gold"]][: len(composition)])
    ax.set_ylabel("Cases")
    style_axis(ax, "Case mix by event type", "Outbreak, cluster, and surveillance records")
    path = save_chart(fig, "event_type_case_mix")
    charts.append({"title": "Case mix by event type", "path": str(path), "insight": "Event type mix explains whether the registry is dominated by acute outbreaks or surveillance signals."})

    top_events = df.sort_values("cases", ascending=False).head(10).sort_values("cases")
    fig, ax = plt.subplots(figsize=(9.8, 5.2))
    ax.hlines(top_events["event_name"].map(lambda x: wrap_label(x, 28)), 0, top_events["cases"], color=COLORS["grid"], linewidth=3)
    ax.scatter(top_events["cases"], top_events["event_name"].map(lambda x: wrap_label(x, 28)), s=110, color=COLORS["orange"], edgecolor="white", zorder=3)
    ax.set_xlabel("Cases")
    style_axis(ax, "Largest registry events", "Top events ranked by case count")
    ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{x:,.0f}"))
    path = save_chart(fig, "largest_registry_events")
    charts.append({"title": "Largest registry events", "path": str(path), "insight": f"{top_events.iloc[-1]['event_name']} is the largest event by case count."})

    return charts


def build_table_data(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    tables = {
        "country_summary": df.groupby("country", as_index=False)
        .agg(events=("record_id", "count"), cases=("cases", "sum"), deaths=("deaths", "sum"))
        .assign(cfr_percent=lambda x: safe_rate(x["deaths"], x["cases"]) * 100)
        .sort_values("cases", ascending=False),
        "species_summary": df.groupby("hantavirus_species", as_index=False)
        .agg(events=("record_id", "count"), cases=("cases", "sum"), deaths=("deaths", "sum"))
        .assign(cfr_percent=lambda x: safe_rate(x["deaths"], x["cases"]) * 100)
        .sort_values("cases", ascending=False),
        "transmission_summary": df.groupby("transmission", as_index=False)
        .agg(events=("record_id", "count"), cases=("cases", "sum"), deaths=("deaths", "sum"))
        .assign(cfr_percent=lambda x: safe_rate(x["deaths"], x["cases"]) * 100)
        .sort_values("cfr_percent", ascending=False),
    }
    for name, table in tables.items():
        table.to_csv(TABLE_DIR / f"{name}.csv", index=False)
    return tables


styles = getSampleStyleSheet()
TITLE = ParagraphStyle("Title", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=26, leading=31, textColor=colors.HexColor(COLORS["ink"]), alignment=TA_CENTER, spaceAfter=12)
SUBTITLE = ParagraphStyle("Subtitle", parent=styles["Normal"], fontSize=11.5, leading=16, textColor=colors.HexColor(COLORS["muted"]), alignment=TA_CENTER, spaceAfter=20)
H1 = ParagraphStyle("H1", parent=styles["Heading1"], fontName="Helvetica-Bold", fontSize=17, leading=21, textColor=colors.HexColor(COLORS["ink"]), spaceBefore=8, spaceAfter=10)
H2 = ParagraphStyle("H2", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=12.5, leading=16, textColor=colors.HexColor(COLORS["blue"]), spaceBefore=5, spaceAfter=6)
BODY = ParagraphStyle("Body", parent=styles["BodyText"], fontSize=9.2, leading=13.2, textColor=colors.HexColor(COLORS["ink"]), spaceAfter=7)
SMALL = ParagraphStyle("Small", parent=styles["BodyText"], fontSize=7.5, leading=9, textColor=colors.HexColor(COLORS["slate"]))
CALLOUT = ParagraphStyle("Callout", parent=BODY, fontSize=10.3, leading=15, backColor=colors.HexColor("#EFF6FF"), borderColor=colors.HexColor("#BFDBFE"), borderWidth=0.7, borderPadding=8, spaceAfter=10)


def add_table(elements, title: str, rows: list[list[object]], headers: list[str], widths: list[float] | None = None, max_rows: int = 12) -> None:
    if not rows:
        return
    elements.append(Paragraph(esc(title), H2))
    data = [[Paragraph(f"<b>{esc(header)}</b>", SMALL) for header in headers]]
    for row in rows[:max_rows]:
        data.append([Paragraph(esc(value), SMALL) for value in row])
    widths = widths or [7.2 * inch / len(headers)] * len(headers)
    table = Table(data, colWidths=widths, repeatRows=1, hAlign="LEFT")
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(COLORS["ink"])),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#CBD5E1")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor(COLORS["pale"]), colors.white]),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    elements.append(table)
    elements.append(Spacer(1, 0.12 * inch))


def add_kpi_strip(elements, metrics: list[tuple[str, str, str]]) -> None:
    row = []
    for label, value, note in metrics:
        row.append(Paragraph(f"<font color='{COLORS['muted']}'>{esc(label)}</font><br/><b><font size='16'>{esc(value)}</font></b><br/><font color='{COLORS['muted']}'>{esc(note)}</font>", BODY))
    table = Table([row], colWidths=[2.35 * inch] * len(metrics), hAlign="CENTER")
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F8FAFC")),
                ("BOX", (0, 0), (-1, -1), 0.7, colors.HexColor("#D7DEE8")),
                ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 9),
                ("RIGHTPADDING", (0, 0), (-1, -1), 9),
                ("TOPPADDING", (0, 0), (-1, -1), 10),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
            ]
        )
    )
    elements.append(table)
    elements.append(Spacer(1, 0.18 * inch))


def add_chart_page(elements, chart: dict[str, str]) -> None:
    elements.append(Paragraph(esc(chart["title"]), H2))
    elements.append(Image(chart["path"], width=7.15 * inch, height=3.95 * inch))
    elements.append(Paragraph(chart["insight"], BODY))
    elements.append(Spacer(1, 0.08 * inch))


def footer(canvas, doc) -> None:
    canvas.saveState()
    canvas.setFillColor(colors.HexColor(COLORS["muted"]))
    canvas.setFont("Helvetica", 7.5)
    canvas.drawString(36, 22, "Hantavirus Global Registry Analysis")
    canvas.drawRightString(A4[0] - 36, 22, f"Page {doc.page}")
    canvas.restoreState()


def build_pdf(df: pd.DataFrame, charts: list[dict[str, str]], tables: dict[str, pd.DataFrame], summary: dict[str, object]) -> None:
    doc = SimpleDocTemplate(
        str(REPORT_PATH),
        pagesize=A4,
        leftMargin=38,
        rightMargin=38,
        topMargin=42,
        bottomMargin=42,
        title="Hantavirus Global Registry Analysis",
    )
    elements: list = []

    elements.append(Paragraph("Hantavirus Global Registry Analysis", TITLE))
    elements.append(Paragraph("Event burden, mortality severity, transmission context, ecology signals, and geographic footprint", SUBTITLE))
    add_kpi_strip(
        elements,
        [
            ("Registry events", fmt_int(summary["records"]), f"{summary['year_min']}-{summary['year_max']}"),
            ("Countries", fmt_int(summary["countries"]), "Global comparator set"),
            ("Cases", fmt_int(summary["cases"]), f"{fmt_int(summary['deaths'])} deaths"),
        ],
    )
    add_kpi_strip(
        elements,
        [
            ("Overall CFR", fmt_pct(summary["overall_cfr"]), "Deaths / cases"),
            ("Top country", str(summary["top_country"]), f"{fmt_int(summary['top_country_cases'])} cases"),
            ("Virus species", fmt_int(summary["species"]), "Species represented"),
        ],
    )
    elements.append(
        Paragraph(
            f"The registry contains <b>{fmt_int(summary['records'])}</b> curated events and records <b>{fmt_int(summary['cases'])}</b> cases with "
            f"<b>{fmt_int(summary['deaths'])}</b> deaths. The deadliest listed event is <b>{esc(summary['deadliest_event'])}</b> "
            f"with <b>{fmt_int(summary['deadliest_deaths'])}</b> deaths, while the highest-CFR event with at least five cases is "
            f"<b>{esc(summary['highest_cfr_event'])}</b> at <b>{fmt_pct(summary['highest_cfr'])}</b>.",
            CALLOUT,
        )
    )

    add_table(
        elements,
        "Event inventory",
        df[["record_id", "event_name", "country", "year", "hantavirus_species", "cases", "deaths", "cfr_percent"]]
        .sort_values(["year", "country"])
        .values.tolist(),
        ["ID", "Event", "Country", "Year", "Species", "Cases", "Deaths", "CFR %"],
        [0.62 * inch, 1.65 * inch, 0.85 * inch, 0.42 * inch, 1.18 * inch, 0.55 * inch, 0.55 * inch, 0.55 * inch],
        16,
    )

    elements.append(PageBreak())
    elements.append(Paragraph("Analytical Charts", H1))
    for index, chart in enumerate(charts, start=1):
        add_chart_page(elements, chart)
        if index in {2, 4, 6, 8}:
            elements.append(PageBreak())

    elements.append(PageBreak())
    elements.append(Paragraph("Summary Tables", H1))
    country_rows = tables["country_summary"].copy()
    country_rows["cfr_percent"] = country_rows["cfr_percent"].map(lambda x: fmt_pct(x / 100))
    add_table(elements, "Country summary", country_rows.values.tolist(), ["Country", "Events", "Cases", "Deaths", "CFR"], [1.7 * inch, 0.7 * inch, 0.9 * inch, 0.9 * inch, 0.85 * inch], 12)

    species_rows = tables["species_summary"].copy()
    species_rows["cfr_percent"] = species_rows["cfr_percent"].map(lambda x: fmt_pct(x / 100))
    add_table(elements, "Virus species summary", species_rows.values.tolist(), ["Species", "Events", "Cases", "Deaths", "CFR"], [2.25 * inch, 0.7 * inch, 0.9 * inch, 0.9 * inch, 0.85 * inch], 12)

    elements.append(Paragraph("Notes and Interpretation", H1))
    elements.append(
        Paragraph(
            "This report is descriptive and registry-based. Rates are event-level aggregates, not population incidence estimates. "
            "The geographic chart uses latitude and longitude as a lightweight spatial screen rather than a cartographic projection. "
            "Small case counts can produce unstable CFRs, so the report pairs fatality views with burden views.",
            BODY,
        )
    )

    doc.build(elements, onFirstPage=footer, onLaterPages=footer)


def main() -> None:
    start = time.time()
    df = load_registry()
    summary = summarize_data(df)
    tables = build_table_data(df)
    charts = make_charts(df)
    build_pdf(df, charts, tables, summary)

    print(f"Loaded registry rows: {len(df)}")
    print(f"Charts generated: {len(charts)}")
    print(f"Tables exported: {len(tables)}")
    print(f"PDF report: {REPORT_PATH}")
    print(f"Output folder: {OUTPUT_DIR}")
    print(f"Execution time: {time.time() - start:.2f}s")


if __name__ == "__main__":
    main()
