import json
from pathlib import Path

import pandas as pd
import pydeck as pdk
import streamlit as st

# ------------------------------------------------------------
# C3 Housing Lab — LAHD project explorer
# Map points use the longitude/latitude supplied in the LAHD CSV.
# A point represents a source site record; project profiles group
# all site records with the same project_number.
# ------------------------------------------------------------

st.set_page_config(
    page_title="C3 Housing Lab",
    page_icon="⌂",
    layout="wide",
    initial_sidebar_state="expanded",
)

DATA_FILE = Path(__file__).parent / "data" / "lahd_affordable_housing_projects.csv"
SOURCE_URL = (
    "https://data.lacity.org/Housing-and-Real-Estate/"
    "LAHD-Affordable-Housing-Projects-List-2003-to-Pres/mymu-zi3s"
)

# Nautical Grace-inspired palette
NAVY = "#071522"
PANEL = "#102638"
PANEL_2 = "#163448"
MINT = "#82E6D0"
SEAFOAM = "#B8F0E3"
JADE = "#C8E8D8"
BLUSH = "#F3D9DE"
MIST = "#D7E7EF"
SLATE = "#91A9B8"
WHITE = "#F4F8FA"

st.markdown(
    f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600;700;800&display=swap');
    html, body, [class*="css"] {{
        font-family: 'Manrope', sans-serif;
    }}
    .stApp {{
        background:
          radial-gradient(ellipse at 70% 8%, rgba(32,92,111,.22), transparent 38%),
          linear-gradient(145deg, #071522 0%, #091b2b 55%, #0b2030 100%);
        color: {WHITE};
    }}
    [data-testid="stSidebar"] {{
        background: linear-gradient(180deg, #0b1d2b 0%, #102638 100%);
        border-right: 1px solid rgba(130,230,208,.16);
    }}
    h1, h2, h3, p, label, .stMarkdown {{
        color: {WHITE};
    }}
    .eyebrow {{
        color: {MINT}; text-transform: uppercase; letter-spacing: .18em;
        font-size: .72rem; font-weight: 800; margin-bottom: .35rem;
    }}
    .hero-title {{
        font-size: clamp(2rem, 4vw, 3.25rem); line-height: 1.05;
        font-weight: 800; letter-spacing: -.045em; color: {WHITE};
        margin: 0;
    }}
    .hero-sub {{
        color: {SEAFOAM}; font-size: 1rem; margin-top: .65rem;
    }}
    .metric-card {{
        padding: 1.05rem 1.15rem; border-radius: 17px;
        background: rgba(16,38,56,.82);
        border: 1px solid rgba(184,240,227,.13);
        min-height: 112px; box-shadow: 0 12px 30px rgba(0,0,0,.15);
    }}
    .metric-label {{
        color: #b7cbd5; font-size: .76rem; letter-spacing: .09em;
        text-transform: uppercase; font-weight: 700;
    }}
    .metric-value {{
        color: {WHITE}; font-size: clamp(1.35rem, 2.4vw, 2rem);
        font-weight: 800; margin-top: .38rem; line-height: 1.15;
    }}
    .metric-jade {{
        background: linear-gradient(145deg, rgba(200,232,216,.98), rgba(151,207,187,.95));
        border: 1px solid rgba(230,255,245,.5);
    }}
    .metric-jade .metric-label, .metric-jade .metric-value {{ color: #15382f; }}
    .metric-blush {{
        background: linear-gradient(145deg, rgba(243,217,222,.98), rgba(224,188,198,.96));
        border: 1px solid rgba(255,239,243,.5);
    }}
    .metric-blush .metric-label, .metric-blush .metric-value {{ color: #482b36; }}
    .section-kicker {{
        color: {MINT}; font-size: .75rem; font-weight: 800;
        letter-spacing: .16em; text-transform: uppercase;
    }}
    .glass-panel {{
        background: rgba(16,38,56,.76);
        border: 1px solid rgba(184,240,227,.14);
        border-radius: 18px; padding: 1.1rem 1.2rem;
    }}
    .muted {{ color: #a9bdc9; font-size: .86rem; }}
    div[data-testid="stDataFrame"] {{ border: 1px solid rgba(184,240,227,.12); }}
    .stButton button {{
        border-radius: 10px; border: 1px solid rgba(130,230,208,.35);
        background: #123448; color: #eaf8f5;
    }}
    </style>
    """,
    unsafe_allow_html=True,
)

if not DATA_FILE.exists():
    st.error("The LAHD project CSV was not found.")
    st.info("Add data/lahd_affordable_housing_projects.csv to the repository.")
    st.stop()

df = pd.read_csv(DATA_FILE, dtype=str, keep_default_na=False)
if "project_number" not in df.columns:
    st.error("The source file is missing the project_number field.")
    st.stop()

def as_num(series):
    return pd.to_numeric(series.replace("", pd.NA), errors="coerce")

def first_value(frame, column):
    if column not in frame.columns:
        return "Not reported"
    vals = frame[column].astype(str).str.strip()
    vals = vals[vals.ne("") & vals.str.lower().ne("nan")]
    return vals.iloc[0] if not vals.empty else "Not reported"

def money(value):
    try:
        if pd.isna(value):
            return "Not reported"
        return f"${float(value):,.0f}"
    except (TypeError, ValueError):
        return "Not reported"

# Project-level table: one row per project number.
project_rows = []
for project_number, group in df[df["project_number"].astype(str).str.strip().ne("")].groupby("project_number", sort=False):
    row = {"project_number": project_number}
    for col in df.columns:
        row[col] = first_value(group, col)
    # These are project-level source values; count them once per project.
    row["_financing"] = pd.to_numeric(
        group.get("hcidla_funded", pd.Series(dtype=str)).replace("", pd.NA),
        errors="coerce",
    ).dropna().iloc[0] if "hcidla_funded" in group and pd.to_numeric(
        group["hcidla_funded"].replace("", pd.NA), errors="coerce"
    ).notna().any() else pd.NA
    row["_units"] = pd.to_numeric(
        group.get("project_total_units", pd.Series(dtype=str)).replace("", pd.NA),
        errors="coerce",
    ).dropna().iloc[0] if "project_total_units" in group and pd.to_numeric(
        group["project_total_units"].replace("", pd.NA), errors="coerce"
    ).notna().any() else pd.NA
    project_rows.append(row)

projects = pd.DataFrame(project_rows)
projects["_financing"] = pd.to_numeric(projects["_financing"], errors="coerce")
projects["_units"] = pd.to_numeric(projects["_units"], errors="coerce")
financing_total = projects["_financing"].sum(min_count=1)
units_total = projects["_units"].sum(min_count=1)

# Header
st.markdown('<div class="eyebrow">C3 HOUSING LAB · LOS ANGELES</div>', unsafe_allow_html=True)
st.markdown('<div class="hero-title">Public Investment.<br/> Public Accountability.</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="hero-sub">An open, public-interest view of housing investment and the projects it supports.</div>',
    unsafe_allow_html=True,
)
st.caption("Initial scope: City of Los Angeles Housing Department (LAHD) project records. This is not all of Los Angeles County.")

# Metrics
m1, m2, m3 = st.columns(3)
with m1:
    st.markdown(
        f'<div class="metric-card metric-jade"><div class="metric-label">Distinct projects</div>'
        f'<div class="metric-value">{len(projects):,}</div></div>',
        unsafe_allow_html=True,
    )
with m2:
    amount = "Unavailable" if pd.isna(financing_total) else money(financing_total)
    st.markdown(
        f'<div class="metric-card metric-blush"><div class="metric-label">Reported LAHD financing</div>'
        f'<div class="metric-value">{amount}</div></div>',
        unsafe_allow_html=True,
    )
with m3:
    unit_text = "Unavailable" if pd.isna(units_total) else f"{units_total:,.0f}"
    st.markdown(
        f'<div class="metric-card"><div class="metric-label">Reported project units</div>'
        f'<div class="metric-value">{unit_text}</div></div>',
        unsafe_allow_html=True,
    )

st.markdown(
    '<p class="muted">These are source-reported project totals. Financing is not proof of disbursement or expenditure; '
    'reported project units are not necessarily completed, affordable, or occupied units.</p>',
    unsafe_allow_html=True,
)

# Sidebar filters
st.sidebar.markdown("## Explore the data")
st.sidebar.caption("Filters apply to both the map and project list.")
stage_values = sorted(x for x in projects.get("development_stage", pd.Series(dtype=str)).unique() if x and x != "Not reported")
housing_values = sorted(x for x in projects.get("housing_type", pd.Series(dtype=str)).unique() if x and x != "Not reported")
selected_stages = st.sidebar.multiselect("Development stage", stage_values, default=stage_values)
selected_housing = st.sidebar.multiselect("Housing type", housing_values, default=housing_values)
search_term = st.sidebar.text_input("Search name, project number, developer, or address")

filtered = projects.copy()
if selected_stages and "development_stage" in filtered:
    filtered = filtered[filtered["development_stage"].isin(selected_stages)]
if selected_housing and "housing_type" in filtered:
    filtered = filtered[filtered["housing_type"].isin(selected_housing)]
elif not selected_housing and housing_values:
    filtered = filtered.iloc[0:0]
if search_term:
    search_cols = [c for c in ["name", "project_number", "developer", "address"] if c in filtered.columns]
    mask = pd.Series(False, index=filtered.index)
    for col in search_cols:
        mask |= filtered[col].astype(str).str.contains(search_term, case=False, na=False)
    filtered = filtered[mask]

# Site rows retain each source location. Coordinates are used as supplied.
site_rows = df[df["project_number"].isin(filtered["project_number"])].copy()
for col in ["longitude", "latitude"]:
    if col in site_rows:
        site_rows[col] = pd.to_numeric(site_rows[col], errors="coerce")
    else:
        site_rows[col] = pd.NA
mapped_sites = site_rows.dropna(subset=["longitude", "latitude"]).copy()
mapped_sites = mapped_sites[
    mapped_sites["longitude"].between(-119.0, -117.0)
    & mapped_sites["latitude"].between(33.0, 35.0)
]
mapped_sites["project_number"] = mapped_sites["project_number"].astype(str)
mapped_sites["map_label"] = mapped_sites.apply(
    lambda r: f"{r.get('name', '')} · {r['project_number']}", axis=1
)
mapped_sites["marker_color"] = [[130, 230, 208, 220]] * len(mapped_sites)
mapped_sites["marker_radius"] = 95

map_col, detail_col = st.columns([1.7, 1], gap="large")

with map_col:
    st.markdown('<div class="section-kicker">01 / Project geography</div>', unsafe_allow_html=True)
    st.subheader("Los Angeles project map")
    st.caption(
        f"{len(mapped_sites):,} source site records with usable coordinates across "
        f"{mapped_sites['project_number'].nunique():,} distinct projects."
    )
    if mapped_sites.empty:
        st.warning("No mapped sites match the current filters.")
    else:
        # Dark CARTO basemap. Project markers are source-coordinate points,
        # not modeled building footprints.
        view_state = pdk.ViewState(
            latitude=float(mapped_sites["latitude"].median()),
            longitude=float(mapped_sites["longitude"].median()),
            zoom=9.2,
            pitch=42,
            bearing=-12,
        )
        layer = pdk.Layer(
            "ScatterplotLayer",
            data=mapped_sites,
            id="project-sites",
            get_position="[longitude, latitude]",
            get_fill_color=[130, 230, 208, 220],
            get_line_color=[220, 255, 247, 210],
            get_radius=105,
            radius_min_pixels=3,
            radius_max_pixels=11,
            line_width_min_pixels=1,
            stroked=True,
            filled=True,
            pickable=True,
            auto_highlight=True,
        )
        tooltip = {
            "html": (
                "<div style='font-family:Manrope;padding:8px;color:#eaf8f5;"
                "background:#102638;border-radius:8px'>"
                "<b>{name}</b><br/>Project: {project_number}<br/>"
                "Address: {address}<br/>Stage: {development_stage}</div>"
            ),
            "style": {"backgroundColor": "#102638", "color": "#eaf8f5"},
        }
        deck = pdk.Deck(
            layers=[layer],
            initial_view_state=view_state,
            map_style="https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json",
            tooltip=tooltip,
        )
        map_event = st.pydeck_chart(
            deck,
            use_container_width=True,
            height=570,
            on_select="rerun",
            selection_mode="single-object",
            key="lahd_project_map",
        )
        st.caption("Select a mint marker to open its project profile. Each marker represents a source site record.")

with detail_col:
    st.markdown('<div class="section-kicker">02 / Project profile</div>', unsafe_allow_html=True)
    selected_project_number = None
    try:
        selected_objects = map_event.selection.get("objects", {}) if map_event else {}
        picked = selected_objects.get("project-sites", [])
        if picked:
            selected_project_number = str(picked[0].get("project_number", ""))
    except Exception:
        selected_project_number = None

    available_numbers = filtered["project_number"].astype(str).tolist()
    if selected_project_number not in available_numbers:
        selected_project_number = None

    if available_numbers:
        default_index = available_numbers.index(selected_project_number) if selected_project_number else 0
        chosen_number = st.selectbox(
            "Choose a project",
            available_numbers,
            index=default_index,
            format_func=lambda n: (
                f"{first_value(filtered[filtered['project_number'].astype(str) == str(n)], 'name')} · {n}"
            ),
            key="project_picker",
        )
        selected_project_number = chosen_number
        project = filtered[filtered["project_number"].astype(str) == str(selected_project_number)].iloc[0]
        project_sites = df[df["project_number"].astype(str) == str(selected_project_number)].copy()

        st.markdown(f"### {project.get('name', 'Project name not reported')}")
        st.caption(f"LAHD project number · {selected_project_number}")
        st.markdown('<div class="glass-panel">', unsafe_allow_html=True)
        st.markdown(f"**Development stage**  \n{project.get('development_stage', 'Not reported')}")
        st.markdown(f"**Address**  \n{project.get('address', 'Not reported')}")
        st.markdown(f"**Developer**  \n{project.get('developer', 'Not reported')}")
        st.markdown(f"**Management company**  \n{project.get('management_company', 'Not reported')}")
        st.markdown(f"**Housing type**  \n{project.get('housing_type', 'Not reported')}")
        st.markdown(f"**Supportive housing**  \n{project.get('supportive_housing', 'Not reported')}")
        st.markdown(f"**Reported LAHD financing**  \n{money(project.get('_financing'))}")
        project_units_value = project.get("_units")
        project_units_text = "Not reported" if pd.isna(project_units_value) else f"{project_units_value:,.0f}"
        st.markdown(f"**Reported project units**  \\n{project_units_text}")
        st.markdown(f"**In-service date**  \n{project.get('in_service_date', 'Not reported')}")
        st.markdown("</div>", unsafe_allow_html=True)

        st.markdown("**Site records in the source**")
        site_cols = [c for c in ["site_cd", "address", "site_units", "longitude", "latitude"] if c in project_sites]
        st.dataframe(project_sites[site_cols], use_container_width=True, hide_index=True)
        st.caption(
            "A project may have multiple site records. The project-level financing and unit totals above "
            "are shown once, not added across repeated site rows."
        )
    else:
        st.info("No projects match the current filters.")

# Filtered project list
st.markdown("---")
st.markdown('<div class="section-kicker">03 / Project register</div>', unsafe_allow_html=True)
st.subheader("Browse the projects")
display_cols = [
    c for c in [
        "project_number", "name", "address", "development_stage",
        "construction_type", "housing_type", "supportive_housing",
        "_units", "_financing", "developer", "in_service_date"
    ] if c in filtered.columns
]
register = filtered[display_cols].copy()
if "_units" in register:
    register = register.rename(columns={"_units": "reported_project_units"})
if "_financing" in register:
    register = register.rename(columns={"_financing": "reported_lahd_financing"})
st.write(f"Showing {len(filtered):,} distinct projects")
st.dataframe(register, use_container_width=True, hide_index=True)
st.download_button(
    "Download filtered project register",
    register.to_csv(index=False).encode("utf-8-sig"),
    "c3_housing_lab_filtered_projects.csv",
    "text/csv",
)

with st.expander("Source, definitions, and limitations"):
    st.markdown(
        f"""
        **Source:** City of Los Angeles Housing Department, Affordable Housing Projects List – 2003 to Present.

        [Open the official dataset]({SOURCE_URL})

        - The map uses the source CSV's `longitude` and `latitude` fields.
        - A map marker represents a source site row, not a modeled building footprint.
        - Site-level records can repeat the same project number.
        - Distinct projects are counted by project number.
        - Project-level financing and project unit totals are counted once per project.
        - Missing values are displayed as not reported; they are not treated as zero.
        - Financing is not proof of disbursement or expenditure.
        - Project units do not establish affordability, completion, or occupancy.
        - This initial dashboard covers LAHD project records, not all public housing or homelessness spending.
        """
    )

st.caption("C3 Housing Lab · Preliminary public research dashboard · Follow the money. Measure the outcomes.")
