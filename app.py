# Streamlit dashboard for Semmelweis handwashing case study
# Some parts of this code (layout, text, and structure) were assisted by ChatGPT.

import streamlit as st
import pandas as pd
import altair as alt  # visualization library (used for vertical line & highlighting)

st.set_page_config(
    page_title="Handwashing & Childbed Fever",
    layout="wide"
)

HANDWASHING_YEAR = 1847  # historical year when Semmelweis introduced handwashing

@st.cache_data
def load_data():
    df = pd.read_csv("yearly_deaths_by_clinic.csv")
    return df

df = load_data()

# ---------- Infer column names (case-insensitive) ---------- #
col_births = col_deaths = col_year = col_clinic = None

for c in df.columns:
    name = c.strip().lower()
    if "birth" in name:
        col_births = c
    if "death" in name:
        col_deaths = c
    if "year" in name:
        col_year = c
    if "clinic" in name or "hospital" in name:
        col_clinic = c

if None in (col_births, col_deaths, col_year, col_clinic):
    st.error(
        f"Could not find expected columns for births/deaths/year/clinic.\n\n"
        f"Detected columns: {list(df.columns)}"
    )
    st.stop()

# Compute mortality rate and standardize column names
df["mortality_rate"] = df[col_deaths] / df[col_births] * 100

df_renamed = df.rename(
    columns={
        col_year: "Year",
        col_clinic: "Clinic",
        col_births: "Births",
        col_deaths: "Deaths",
    }
)

# Add period label for highlighting
df_renamed["Period"] = df_renamed["Year"].apply(
    lambda y: "Pre-handwashing" if y < HANDWASHING_YEAR else "Post-handwashing"
)

# ---------- TITLE & DESCRIPTION ---------- #
st.title("Handwashing and Childbed Fever: The Semmelweis Case")

st.markdown(
    """
    This dashboard explores yearly births, deaths, and mortality in two maternity clinics
    in Vienna where Dr. Ignaz Semmelweis investigated **childbed fever** in the 1840s.

    Use the filters to compare clinics and years, and see how outcomes changed around
    the introduction of handwashing.
    """
)

# ---------- SIDEBAR FILTERS ---------- #
st.sidebar.header("Filters")

clinics = st.sidebar.multiselect(
    "Select clinic(s):",
    options=sorted(df_renamed["Clinic"].unique()),
    default=sorted(df_renamed["Clinic"].unique())
)

year_min = int(df_renamed["Year"].min())
year_max = int(df_renamed["Year"].max())

year_range = st.sidebar.slider(
    "Select year range:",
    min_value=year_min,
    max_value=year_max,
    value=(year_min, year_max),
    step=1,
)

highlight_period = st.sidebar.checkbox(
    "Highlight pre vs post handwashing in mortality chart",
    value=True,
)

st.sidebar.markdown(
    """
    ---
    **Note:** Some code & text in this app were assisted by ChatGPT
    (per assignment guidelines).
    """
)

# Apply filters
filtered = df_renamed[
    (df_renamed["Clinic"].isin(clinics))
    & (df_renamed["Year"].between(year_range[0], year_range[1]))
]

# ---------- VISUALIZATIONS ---------- #

col1, col2 = st.columns(2)

with col1:
    st.subheader("Births vs. Deaths over time")

    births = (
        filtered
        .pivot(index="Year", columns="Clinic", values="Births")
        .sort_index()
    )
    deaths = (
        filtered
        .pivot(index="Year", columns="Clinic", values="Deaths")
        .sort_index()
    )

    st.line_chart(births, height=300)
    st.caption("Births per year by clinic")

    st.line_chart(deaths, height=300)
    st.caption("Deaths per year by clinic")

with col2:
    st.subheader("Mortality rate (%) by clinic")

    # Altair chart so we can add a vertical reference line
    mortality_df = filtered[["Year", "Clinic", "mortality_rate", "Period"]]

    if highlight_period:
        color_field = "Period"
        color_title = "Period"
    else:
        color_field = "Clinic"
        color_title = "Clinic"

    base = alt.Chart(mortality_df).mark_line(point=True).encode(
        x=alt.X("Year:O", title="Year"),
        y=alt.Y("mortality_rate:Q", title="Mortality rate (%)"),
        color=alt.Color(f"{color_field}:N", title=color_title),
        tooltip=["Year", "Clinic", "mortality_rate"]
    )

    # Vertical reference line at handwashing introduction
    rule = alt.Chart(pd.DataFrame({"Year": [HANDWASHING_YEAR]})).mark_rule(
        strokeDash=[4, 4]
    ).encode(
        x=alt.X("Year:O"),
    )

    text = alt.Chart(pd.DataFrame({"Year": [HANDWASHING_YEAR]})).mark_text(
        align="left",
        dx=5,
        dy=-50
    ).encode(
        x=alt.X("Year:O"),
        text=alt.value("Handwashing starts")
    )

    chart = (base + rule + text).properties(height=400)

    st.altair_chart(chart, use_container_width=True)
    st.caption(
        f"Mortality rate by clinic with a reference line at {HANDWASHING_YEAR}, "
        "when handwashing was introduced."
    )

# ---------- CARD-STYLE SUMMARY BOX ---------- #

st.markdown("### Summary insight")

st.markdown(
    """
    <div style="
        border-radius: 10px;
        padding: 15px 20px;
        border: 1px solid #cccccc;
        background-color: #f9f9ff;
        ">
        <b>Summary:</b> Across the observation period, births remain relatively stable, but
        mortality is consistently higher in Clinic 1 than Clinic 2. After handwashing is
        introduced around 1847, mortality in Clinic 1 drops sharply and moves much closer
        to the levels seen in Clinic 2, supporting Semmelweis’ conclusion that hand
        hygiene dramatically reduced childbed fever deaths.
    </div>
    """,
    unsafe_allow_html=True,
)

# ---------- SHORT EXPLANATION (2–3 SENTENCES) ---------- #

st.markdown("### Short Explanation of Findings")

st.markdown(
    """
    The data show that Clinic 1 initially experiences much higher death rates from childbed
    fever than Clinic 2, despite similar numbers of births. Following the introduction of
    handwashing in 1847, the mortality rate in Clinic 1 falls dramatically and stabilizes
    near Clinic 2’s levels. This pattern provides strong evidence that improved hand hygiene
    was a key driver in reducing maternal deaths.
    """
)

# ---------- DATA TABLE ---------- #

st.markdown("### Filtered data table")
st.dataframe(
    filtered.sort_values(["Clinic", "Year"]),
    use_container_width=True
)
