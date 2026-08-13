
import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(
    page_title="Global Earthquake Analysis",
    page_icon="🌍",
    layout="wide"
)

st.title("🌍 Global Earthquake Analysis")
st.markdown("### USGS Earthquake Data — 2020–2024")

# --------------------------------------------------
# Upload dataset
# --------------------------------------------------

uploaded_file = st.sidebar.file_uploader(
    "Upload Earthquake CSV",
    type=["csv"]
)

if uploaded_file is None:
    st.info("👈 Upload your earthquake CSV file from the sidebar.")
    st.stop()


@st.cache_data(show_spinner="Loading and preparing data...")
def load_data(file):
    data = pd.read_csv(file)
    data["time"] = pd.to_datetime(data["time"], errors="coerce")
    data["year"] = data["time"].dt.year
    data["month"] = data["time"].dt.month
    data["month_name"] = data["time"].dt.strftime("%b")
    return data


# Cached: the CSV is only re-parsed when a new file is uploaded, not on every
# slider/filter interaction (Streamlit reruns the whole script each time).
df = load_data(uploaded_file)

# --------------------------------------------------
# Sidebar filters
# --------------------------------------------------

st.sidebar.header("🔎 Filters")

min_mag = float(df["magnitude"].min())
max_mag = float(df["magnitude"].max())

mag_range = st.sidebar.slider(
    "Magnitude",
    min_value=min_mag,
    max_value=max_mag,
    value=(min_mag, max_mag)
)

filtered_df = df[
    (df["magnitude"] >= mag_range[0]) &
    (df["magnitude"] <= mag_range[1])
]

# --------------------------------------------------
# KPI cards
# --------------------------------------------------

col1, col2, col3, col4 = st.columns(4)

col1.metric(
    "Total Earthquakes",
    f"{len(filtered_df):,}"
)

col2.metric(
    "Average Magnitude",
    f"{filtered_df['magnitude'].mean():.2f}"
)

col3.metric(
    "Maximum Magnitude",
    f"{filtered_df['magnitude'].max():.2f}"
)

col4.metric(
    "Average Depth",
    f"{filtered_df['depth'].mean():.2f} km"
)

# --------------------------------------------------
# Tabs
# --------------------------------------------------

tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📊 Overview",
    "📈 Univariate",
    "🔗 Bivariate",
    "🌍 Map",
    "📋 Data"
])

# ==================================================
# OVERVIEW
# ==================================================

with tab1:

    st.header("Earthquake Activity by Year")

    yearly = (
        filtered_df["year"]
        .value_counts()
        .sort_index()
        .reset_index()
    )

    yearly.columns = ["year", "count"]

    fig = px.bar(
        yearly,
        x="year",
        y="count",
        text_auto=True,
        title="Number of Earthquakes by Year"
    )

    st.plotly_chart(fig, use_container_width=True)

    # Tsunami
    st.header("🌊 Tsunami Events")

    tsunami_counts = (
        filtered_df["tsunami"]
        .map({0: "No Tsunami", 1: "Tsunami"})
        .value_counts()
        .reset_index()
    )

    tsunami_counts.columns = ["status", "count"]

    fig = px.pie(
        tsunami_counts,
        names="status",
        values="count",
        title="Tsunami Distribution"
    )

    st.plotly_chart(fig, use_container_width=True)


# ==================================================
# UNIVARIATE
# ==================================================

with tab2:

    st.header("Univariate Analysis")

    st.subheader("Magnitude Distribution")

    fig = px.histogram(
        filtered_df,
        x="magnitude",
        nbins=50,
        marginal="box",
        title="Earthquake Magnitude Distribution"
    )

    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Depth Distribution")

    fig = px.histogram(
        filtered_df,
        x="depth",
        nbins=50,
        marginal="box",
        title="Earthquake Depth Distribution"
    )

    st.plotly_chart(fig, use_container_width=True)

    st.subheader("PAGER Alert Levels")

    alert_counts = (
        filtered_df["alert"]
        .fillna("Missing")
        .value_counts()
        .reset_index()
    )

    alert_counts.columns = ["alert", "count"]

    fig = px.bar(
        alert_counts,
        x="alert",
        y="count",
        text_auto=True,
        title="PAGER Alert Distribution"
    )

    st.plotly_chart(fig, use_container_width=True)


# ==================================================
# BIVARIATE
# ==================================================

with tab3:

    st.header("Bivariate Analysis")

    st.subheader("Magnitude vs Depth")

    p = filtered_df.dropna(
        subset=["magnitude", "depth"]
    )

    # Sample for visualization
    sample_size = min(5000, len(p))

    p_sample = p.sample(
        sample_size,
        random_state=42
    )

    fig = px.scatter(
        p_sample,
        x="depth",
        y="magnitude",
        color="tsunami",
        opacity=0.6,
        hover_data=["place", "alert"],
        title=f"Magnitude vs Depth — Sample of {sample_size:,}"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    correlation = p[
        ["magnitude", "depth"]
    ].corr().iloc[0, 1]

    st.metric(
        "Magnitude–Depth Correlation",
        f"{correlation:.3f}"
    )

    # ----------------------------------------------

    st.subheader("Magnitude vs Significance")

    p2 = filtered_df.dropna(
        subset=["magnitude", "sig"]
    )

    sample_size = min(5000, len(p2))

    p2_sample = p2.sample(
        sample_size,
        random_state=42
    )

    fig = px.scatter(
        p2_sample,
        x="magnitude",
        y="sig",
        color="tsunami",
        opacity=0.6,
        hover_data=["place", "depth", "alert"],
        title="Magnitude vs Significance"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    # ----------------------------------------------

    st.subheader("Magnitude vs Tsunami")

    fig = px.box(
        filtered_df,
        x="tsunami",
        y="magnitude",
        points=False,
        title="Magnitude Distribution by Tsunami Flag"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    # ----------------------------------------------

    st.subheader("Magnitude vs PAGER Alert")

    alert_df = filtered_df.dropna(
        subset=["alert", "magnitude"]
    )

    fig = px.box(
        alert_df,
        x="alert",
        y="magnitude",
        points=False,
        title="Magnitude by PAGER Alert Level"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )


# ==================================================
# MAP
# ==================================================

with tab4:

    st.header("🌍 Global Earthquake Map")

    m = filtered_df.dropna(
        subset=[
            "latitude",
            "longitude",
            "magnitude"
        ]
    )

    # Sample for performance
    map_size = min(5000, len(m))

    m_sample = m.sample(
        map_size,
        random_state=42
    )

    fig = px.scatter_geo(
        m_sample,
        lat="latitude",
        lon="longitude",
        color="magnitude",
        size="magnitude",
        hover_name="place",
        hover_data={
            "magnitude": ":.2f",
            "depth": ":.2f",
            "sig": True
        },
        projection="natural earth",
        title=f"Global Earthquake Distribution — {map_size:,} Sampled Events"
    )

    fig.update_layout(
        height=650
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )


# ==================================================
# DATA
# ==================================================

with tab5:

    st.header("📋 Dataset")

    st.write(
        f"Showing {len(filtered_df):,} filtered records"
    )

    st.dataframe(
        filtered_df,
        use_container_width=True
    )
