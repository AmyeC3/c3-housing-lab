import streamlit as st
import pandas as pd
from pathlib import Path

st.set_page_config(page_title="C3 Housing Labs", page_icon="🏘️", layout="wide")
st.title("C3 Housing Labs")
st.subheader("Follow the money. Measure the outcomes.")
st.write("Independent public-interest research on housing and homelessness spending.")
st.info("Initial scope: City of Los Angeles LAHD projects. This is not all of Los Angeles County.")

data_file = Path(__file__).parent / "data" / "lahd_affordable_housing_projects.csv"
if not data_file.exists():
    st.warning("The reviewed public CSV has not yet been added to the repository.")
    st.write("Add data/lahd_affordable_housing_projects.csv to display project data.")
    st.stop()

df = pd.read_csv(data_file, dtype=str, keep_default_na=False)
if "project_number" not in df.columns:
    st.error("Missing required project_number field.")
    st.stop()

def numeric(col):
    return pd.to_numeric(df[col].replace("", pd.NA), errors="coerce") if col in df else None

projects = df.drop_duplicates("project_number")
funding = numeric("hcidla_funded")
units = numeric("project_total_units")
funding_total = projects.assign(_v=funding).drop_duplicates("project_number")["_v"].sum(min_count=1) if funding is not None else None
unit_total = projects.assign(_v=units).drop_duplicates("project_number")["_v"].sum(min_count=1) if units is not None else None

a, b, c = st.columns(3)
a.metric("Distinct projects", f"{df['project_number'].replace('', pd.NA).nunique():,}")
b.metric("Reported LAHD financing", "Unavailable" if funding_total is None else f"${funding_total:,.0f}")
c.metric("Reported project units", "Unavailable" if unit_total is None else f"{unit_total:,.0f}")
st.caption("Financing is not necessarily a disbursement or expenditure. Project units are not necessarily completed, affordable, or occupied.")

st.header("Explore projects")
view = df.copy()
for col, label in [("development_stage", "Development stage"), ("housing_type", "Housing type")]:
    if col in view:
        opts = sorted(x for x in view[col].unique() if x)
        selected = st.multiselect(label, opts, default=opts)
        if selected:
            view = view[view[col].isin(selected)]
term = st.text_input("Search project name, number, developer, or address")
if term:
    cols = [x for x in ["name", "project_number", "developer", "address"] if x in view]
    mask = pd.Series(False, index=view.index)
    for col in cols:
        mask |= view[col].str.contains(term, case=False, na=False)
    view = view[mask]

cols = [x for x in ["project_number","name","address","development_stage","construction_type","housing_type","supportive_housing","site_units","project_total_units","hcidla_funded","developer","in_service_date"] if x in view]
st.write(f"Showing {len(view):,} source rows")
st.dataframe(view[cols], use_container_width=True, hide_index=True)
st.download_button("Download filtered records as CSV", view.to_csv(index=False).encode("utf-8-sig"), "c3_housing_labs_filtered_projects.csv", "text/csv")

st.header("Source and methodology")
st.markdown("""**Source:** City of Los Angeles Housing Department, Affordable Housing Projects List – 2003 to Present.

[Official dataset page](https://data.lacity.org/Housing-and-Real-Estate/LAHD-Affordable-Housing-Projects-List-2003-to-Pres/mymu-zi3s)

- Site-level source rows may repeat a project.
- Distinct projects are counted by project number.
- Project-level financing and project unit totals are counted once per project.
- Missing values are not treated as zero.
- Financing is not proof of disbursement or expenditure.
- Project units do not establish affordability, completion, or occupancy.
- This initial dashboard does not cover all government housing and homelessness spending.
""")
st.caption("C3 Housing Labs — preliminary public research dashboard.")
