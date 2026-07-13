import pandas as pd
import plotly.express as px
import pydeck as pdk
import streamlit as st


# =========================================================
# PAGE CONFIGURATION
# =========================================================

st.set_page_config(
    page_title="Airbnb Analytics Dashboard",
    page_icon="🏠",
    layout="wide",
    initial_sidebar_state="expanded"
)


# =========================================================
# CUSTOM DESIGN
# =========================================================

st.markdown(
    """
    <style>
        .block-container {
            padding-top: 2rem;
            padding-bottom: 2rem;
        }

        [data-testid="stMetric"] {
            background-color: #ffffff;
            border: 1px solid #e7e9ee;
            padding: 18px;
            border-radius: 14px;
            box-shadow: 0 3px 12px rgba(0, 0, 0, 0.05);
        }

        [data-testid="stMetricLabel"] {
            font-size: 14px;
        }

        [data-testid="stMetricValue"] {
            font-size: 28px;
            font-weight: 700;
        }

        .dashboard-subtitle {
            color: #60646c;
            font-size: 16px;
            margin-top: -10px;
            margin-bottom: 25px;
        }

        .section-note {
            color: #6b7280;
            font-size: 13px;
        }

        div[data-testid="stDataFrame"] {
            border: 1px solid #e7e9ee;
            border-radius: 12px;
            overflow: hidden;
        }
    </style>
    """,
    unsafe_allow_html=True
)


# =========================================================
# LOAD AND CLEAN DATA
# =========================================================

@st.cache_data
def load_data():
    df = pd.read_csv(
        "data/airbnb_data.csv",
        dtype={
            "id": "string",
            "host_id": "string"
        }
    )

    df.columns = df.columns.str.strip()

    numeric_columns = [
        "price",
        "rating",
        "latitude",
        "longitude",
        "availability_365",
        "beds",
        "bedrooms",
        "reviews_per_month",
        "number_of_reviews",
        "calculated_host_listings_count"
    ]

    for column in numeric_columns:
        if column in df.columns:
            df[column] = pd.to_numeric(
                df[column],
                errors="coerce"
            )

    # Clean listing name
    if "name" in df.columns:
        df["clean_name"] = (
            df["name"]
            .astype("string")
            .str.split("·")
            .str[0]
            .str.strip()
        )
    else:
        df["clean_name"] = "Not available"

    # Shortened ID only for display
    def format_listing_id(value):
        if pd.isna(value):
            return "N/A"

        value = str(value).strip()

        if value.endswith(".0"):
            value = value[:-2]

        if len(value) > 12:
            return f"{value[:6]}…{value[-4:]}"

        return value

    if "id" in df.columns:
        df["listing_id_display"] = df["id"].apply(
            format_listing_id
        )
    else:
        df["listing_id_display"] = "N/A"

    # Clean bathroom information
    if "baths" in df.columns:
        df["bathrooms_display"] = (
            df["baths"]
            .astype("string")
            .replace(
                {
                    "<NA>": "Not specified",
                    "nan": "Not specified",
                    "None": "Not specified"
                }
            )
        )
    else:
        df["bathrooms_display"] = "Not specified"

    return df


df = load_data()


# =========================================================
# HEADER
# =========================================================

st.title("Airbnb Analytics Dashboard")

st.markdown(
    '<div class="dashboard-subtitle">'
    "Interactive analysis of Airbnb listings, prices, ratings, "
    "room types, neighbourhoods and availability."
    "</div>",
    unsafe_allow_html=True
)


# =========================================================
# SIDEBAR FILTERS
# =========================================================

st.sidebar.title("Dashboard Filters")

neighbourhood_options = sorted(
    df["neighbourhood_group"]
    .dropna()
    .astype(str)
    .unique()
    .tolist()
)

selected_neighbourhoods = st.sidebar.multiselect(
    "Neighbourhood group",
    options=neighbourhood_options,
    default=neighbourhood_options
)

room_type_options = sorted(
    df["room_type"]
    .dropna()
    .astype(str)
    .unique()
    .tolist()
)

selected_room_types = st.sidebar.multiselect(
    "Room type",
    options=room_type_options,
    default=room_type_options
)

price_values = df["price"].dropna()

price_min = int(price_values.quantile(0.01))
price_max = int(price_values.quantile(0.99))

selected_price_range = st.sidebar.slider(
    "Price per night",
    min_value=price_min,
    max_value=price_max,
    value=(price_min, price_max),
    format="$%d"
)

if "rating" in df.columns:
    rating_values = df["rating"].dropna()

    if not rating_values.empty:
        minimum_rating = st.sidebar.slider(
            "Minimum rating",
            min_value=float(rating_values.min()),
            max_value=float(rating_values.max()),
            value=float(rating_values.min()),
            step=0.1
        )
    else:
        minimum_rating = None
else:
    minimum_rating = None

show_only_available = st.sidebar.checkbox(
    "Show listings available during the year"
)


# =========================================================
# APPLY FILTERS
# =========================================================

filter_condition = (
    df["neighbourhood_group"].isin(selected_neighbourhoods)
    & df["room_type"].isin(selected_room_types)
    & df["price"].between(
        selected_price_range[0],
        selected_price_range[1]
    )
)

if minimum_rating is not None:
    filter_condition &= (
        df["rating"].isna()
        | (df["rating"] >= minimum_rating)
    )

if show_only_available:
    filter_condition &= df["availability_365"] > 0

filtered_df = df[filter_condition].copy()

if filtered_df.empty:
    st.warning(
        "No listings match the selected filters. "
        "Please adjust your filter selections."
    )
    st.stop()


# =========================================================
# KPI CARDS
# =========================================================

average_price = filtered_df["price"].mean()
median_price = filtered_df["price"].median()
average_rating = filtered_df["rating"].mean()
average_availability = filtered_df["availability_365"].mean()

kpi1, kpi2, kpi3, kpi4, kpi5 = st.columns(5)

kpi1.metric(
    "Total Listings",
    f"{len(filtered_df):,}"
)

kpi2.metric(
    "Average Price",
    f"${average_price:,.0f}"
    if pd.notna(average_price)
    else "N/A"
)

kpi3.metric(
    "Median Price",
    f"${median_price:,.0f}"
    if pd.notna(median_price)
    else "N/A"
)

kpi4.metric(
    "Average Rating",
    f"{average_rating:.2f}"
    if pd.notna(average_rating)
    else "N/A"
)

kpi5.metric(
    "Average Availability",
    f"{average_availability:.0f} days"
    if pd.notna(average_availability)
    else "N/A"
)


# =========================================================
# DASHBOARD TABS
# =========================================================

overview_tab, price_tab, location_tab, data_tab = st.tabs(
    [
        "Overview",
        "Price Analysis",
        "Location Analysis",
        "Data Explorer"
    ]
)


# =========================================================
# OVERVIEW TAB
# =========================================================

with overview_tab:

    chart_col1, chart_col2 = st.columns(2)

    with chart_col1:
        st.subheader("Listings by Room Type")

        room_counts = (
            filtered_df["room_type"]
            .value_counts()
            .rename_axis("Room Type")
            .reset_index(name="Listings")
        )

        room_chart = px.bar(
            room_counts,
            x="Room Type",
            y="Listings",
            text="Listings",
            color="Room Type",
            title="Distribution of Listings by Room Type"
        )

        room_chart.update_traces(
            textposition="outside"
        )

        room_chart.update_layout(
            showlegend=False,
            xaxis_title="Room Type",
            yaxis_title="Number of Listings",
            margin=dict(t=60, l=20, r=20, b=20)
        )

        st.plotly_chart(
            room_chart,
            use_container_width=True
        )

    with chart_col2:
        st.subheader("Listings by Neighbourhood")

        neighbourhood_counts = (
            filtered_df["neighbourhood_group"]
            .value_counts()
            .rename_axis("Neighbourhood Group")
            .reset_index(name="Listings")
        )

        neighbourhood_chart = px.bar(
            neighbourhood_counts,
            x="Neighbourhood Group",
            y="Listings",
            text="Listings",
            color="Neighbourhood Group",
            title="Listings Across Neighbourhood Groups"
        )

        neighbourhood_chart.update_traces(
            textposition="outside"
        )

        neighbourhood_chart.update_layout(
            showlegend=False,
            xaxis_title="Neighbourhood Group",
            yaxis_title="Number of Listings",
            margin=dict(t=60, l=20, r=20, b=20)
        )

        st.plotly_chart(
            neighbourhood_chart,
            use_container_width=True
        )

    lower_col1, lower_col2 = st.columns(2)

    with lower_col1:
        st.subheader("Average Price by Room Type")

        room_price = (
            filtered_df.groupby(
                "room_type",
                as_index=False
            )["price"]
            .mean()
            .sort_values(
                "price",
                ascending=False
            )
        )

        room_price_chart = px.bar(
            room_price,
            x="room_type",
            y="price",
            color="room_type",
            text_auto=".0f",
            title="Average Nightly Price by Room Type"
        )

        room_price_chart.update_layout(
            showlegend=False,
            xaxis_title="Room Type",
            yaxis_title="Average Price ($)",
            margin=dict(t=60, l=20, r=20, b=20)
        )

        st.plotly_chart(
            room_price_chart,
            use_container_width=True
        )

    with lower_col2:
        st.subheader("Availability Overview")

        availability_groups = pd.cut(
            filtered_df["availability_365"],
            bins=[-1, 0, 90, 180, 270, 365],
            labels=[
                "Not available",
                "1–90 days",
                "91–180 days",
                "181–270 days",
                "271–365 days"
            ]
        )

        availability_counts = (
            availability_groups
            .value_counts(sort=False)
            .rename_axis("Availability Range")
            .reset_index(name="Listings")
        )

        availability_chart = px.bar(
            availability_counts,
            x="Availability Range",
            y="Listings",
            text="Listings",
            title="Listings by Annual Availability"
        )

        availability_chart.update_traces(
            textposition="outside",
            hovertemplate=(
                "<b>%{x}</b><br>"
                "Listings: %{y:,}"
                "<extra></extra>"
            )
        )

        availability_chart.update_layout(
            xaxis_title=None,
            yaxis_title="Number of Listings",
            showlegend=False,
            height=430,
            bargap=0.28,
            margin=dict(t=65, l=30, r=20, b=60),
            xaxis=dict(
                tickangle=0,
                showgrid=False
            ),
            yaxis=dict(
                gridcolor="rgba(0,0,0,0.08)"
            )
        )

        st.plotly_chart(
            availability_chart,
            use_container_width=True
        )


# =========================================================
# PRICE ANALYSIS TAB
# =========================================================

with price_tab:

    price_limit = filtered_df["price"].quantile(0.99)

    price_chart_df = filtered_df[
        filtered_df["price"].between(
            0,
            price_limit
        )
    ].copy()

    st.info(
        "The visualizations in this section exclude the highest "
        "1% of prices so extreme outliers do not flatten the charts. "
        "The original records remain available in the data table."
    )

    price_col1, price_col2 = st.columns(2)

    with price_col1:
        st.subheader("Price Distribution")

        price_histogram = px.histogram(
            price_chart_df,
            x="price",
            nbins=28,
            title="Distribution of Nightly Prices"
        )

        price_histogram.update_traces(
            opacity=0.85,
            hovertemplate=(
                "Price range: %{x}<br>"
                "Listings: %{y:,}"
                "<extra></extra>"
            )
        )

        price_histogram.update_layout(
            xaxis_title="Price per Night ($)",
            yaxis_title="Number of Listings",
            showlegend=False,
            height=430,
            bargap=0.06,
            margin=dict(t=65, l=35, r=20, b=50),
            xaxis=dict(
                showgrid=False,
                tickprefix="$"
            ),
            yaxis=dict(
                gridcolor="rgba(0,0,0,0.08)"
            )
        )

        st.plotly_chart(
            price_histogram,
            use_container_width=True
        )

    with price_col2:
        st.subheader("Price by Neighbourhood")

        neighbourhood_box = px.box(
            price_chart_df,
            x="neighbourhood_group",
            y="price",
            color="neighbourhood_group",
            points="outliers",
            title="Box-and-Whisker Plot by Neighbourhood"
        )

        neighbourhood_box.update_layout(
            showlegend=False,
            xaxis_title="Neighbourhood Group",
            yaxis_title="Price per Night ($)",
            margin=dict(t=60, l=20, r=20, b=20)
        )

        st.plotly_chart(
            neighbourhood_box,
            use_container_width=True
        )

    st.subheader("Price and Rating Relationship")

    scatter_df = price_chart_df.dropna(
        subset=["price", "rating"]
    ).copy()

    if not scatter_df.empty:
        price_rating_scatter = px.scatter(
            scatter_df,
            x="rating",
            y="price",
            color="neighbourhood_group",
            symbol="room_type",
            hover_name="clean_name",
            hover_data={
                "price": ":$,.0f",
                "rating": ":.2f",
                "neighbourhood_group": True,
                "room_type": True,
                "clean_name": False
            },
            title="Nightly Price Compared with Guest Rating"
        )

        price_rating_scatter.update_layout(
            xaxis_title="Rating",
            yaxis_title="Price per Night ($)",
            margin=dict(t=60, l=20, r=20, b=20)
        )

        st.plotly_chart(
            price_rating_scatter,
            use_container_width=True
        )
    else:
        st.info(
            "No valid rating and price combinations are available "
            "for the selected filters."
        )

    st.subheader("Nightly Price Range by Room Type")

    room_type_box = px.box(
        price_chart_df,
        x="room_type",
        y="price",
        color="room_type",
        points=False,
        title="Price Spread Across Room Types"
    )

    room_type_box.update_layout(
        showlegend=False,
        xaxis_title=None,
        yaxis_title="Price per Night ($)",
        height=430,
        margin=dict(t=65, l=35, r=20, b=45),
        xaxis=dict(showgrid=False),
        yaxis=dict(
            tickprefix="$",
            gridcolor="rgba(0,0,0,0.08)"
        )
    )

    st.plotly_chart(
        room_type_box,
        use_container_width=True
    )


# =========================================================
# LOCATION ANALYSIS TAB
# =========================================================

with location_tab:
    st.subheader("Airbnb Listings Map by Price Category")

    map_columns = [
        "latitude",
        "longitude",
        "price",
        "clean_name",
        "neighbourhood_group",
        "neighbourhood",
        "room_type",
        "rating"
    ]

    map_df = (
        filtered_df[map_columns]
        .dropna(subset=["latitude", "longitude", "price"])
        .copy()
    )

    if map_df.empty:
        st.info(
            "No valid map coordinates are available for "
            "the selected filters."
        )
    else:
        map_df["price_category"] = pd.cut(
            map_df["price"],
            bins=[-float("inf"), 100, 250, 500, float("inf")],
            labels=["Budget", "Moderate", "Expensive", "Luxury"]
        )

        color_mapping = {
            "Budget": [34, 197, 94, 180],
            "Moderate": [59, 130, 246, 180],
            "Expensive": [249, 115, 22, 190],
            "Luxury": [220, 38, 38, 200]
        }

        map_df["color"] = (
            map_df["price_category"]
            .astype(str)
            .map(color_mapping)
        )

        map_df["price_display"] = (
            map_df["price"]
            .round(0)
            .astype(int)
        )

        map_df["rating_display"] = (
            map_df["rating"]
            .round(2)
            .fillna("N/A")
            .astype(str)
        )

        map_layer = pdk.Layer(
            "ScatterplotLayer",
            data=map_df,
            get_position="[longitude, latitude]",
            get_fill_color="color",
            get_radius=55,
            radius_min_pixels=2,
            radius_max_pixels=9,
            pickable=True,
            opacity=0.70,
            stroked=True,
            get_line_color=[255, 255, 255],
            line_width_min_pixels=0.5
        )

        map_view = pdk.ViewState(
            latitude=float(map_df["latitude"].mean()),
            longitude=float(map_df["longitude"].mean()),
            zoom=9.5,
            pitch=0
        )

        map_deck = pdk.Deck(
            layers=[map_layer],
            initial_view_state=map_view,
            tooltip={
                "html": """
                    <b>{clean_name}</b><br/>
                    Price: ${price_display}<br/>
                    Rating: {rating_display}<br/>
                    Category: {price_category}<br/>
                    Area: {neighbourhood_group}<br/>
                    Neighbourhood: {neighbourhood}<br/>
                    Room type: {room_type}
                """,
                "style": {
                    "backgroundColor": "white",
                    "color": "black",
                    "fontSize": "13px"
                }
            }
        )

        st.markdown("#### Price Categories")

        legend_col1, legend_col2, legend_col3, legend_col4 = st.columns(4)

        with legend_col1:
            st.markdown("🟢 **Budget**")
            st.caption("USD 0–100")

        with legend_col2:
            st.markdown("🔵 **Moderate**")
            st.caption("USD 101–250")

        with legend_col3:
            st.markdown("🟠 **Expensive**")
            st.caption("USD 251–500")

        with legend_col4:
            st.markdown("🔴 **Luxury**")
            st.caption("Above USD 500")

        st.pydeck_chart(
            map_deck,
            use_container_width=True
        )

        st.caption(
            "Hover over a point to view listing details. "
            "Colors represent the nightly price category."
        )


# =========================================================
# DATA EXPLORER TAB
# =========================================================

with data_tab:

    st.subheader("Filtered Listings")

    search_text = st.text_input(
        "Search listing, host or neighbourhood"
    )

    table_source = filtered_df.copy()

    if search_text:
        search_mask = (
            table_source["clean_name"]
            .astype(str)
            .str.contains(
                search_text,
                case=False,
                na=False
            )
            |
            table_source["host_name"]
            .astype(str)
            .str.contains(
                search_text,
                case=False,
                na=False
            )
            |
            table_source["neighbourhood"]
            .astype(str)
            .str.contains(
                search_text,
                case=False,
                na=False
            )
        )

        table_source = table_source[
            search_mask
        ].copy()

    display_columns = [
        "listing_id_display",
        "clean_name",
        "host_name",
        "neighbourhood_group",
        "neighbourhood",
        "room_type",
        "price",
        "rating",
        "bedrooms",
        "beds",
        "bathrooms_display",
        "availability_365"
    ]

    display_columns = [
        column
        for column in display_columns
        if column in table_source.columns
    ]

    table_df = table_source[
        display_columns
    ].copy()

    st.dataframe(
        table_df,
        use_container_width=True,
        hide_index=True,
        height=520,
        column_config={
            "listing_id_display":
                st.column_config.TextColumn(
                    "Listing ID",
                    width="small"
                ),
            "clean_name":
                st.column_config.TextColumn(
                    "Listing Name",
                    width="large"
                ),
            "host_name":
                st.column_config.TextColumn(
                    "Host"
                ),
            "neighbourhood_group":
                st.column_config.TextColumn(
                    "Area"
                ),
            "neighbourhood":
                st.column_config.TextColumn(
                    "Neighbourhood"
                ),
            "room_type":
                st.column_config.TextColumn(
                    "Room Type"
                ),
            "price":
                st.column_config.NumberColumn(
                    "Price",
                    format="$%.0f"
                ),
            "rating":
                st.column_config.NumberColumn(
                    "Rating",
                    format="%.2f"
                ),
            "bedrooms":
                st.column_config.NumberColumn(
                    "Bedrooms",
                    format="%.0f"
                ),
            "beds":
                st.column_config.NumberColumn(
                    "Beds",
                    format="%.0f"
                ),
            "bathrooms_display":
                st.column_config.TextColumn(
                    "Bathrooms"
                ),
            "availability_365":
                st.column_config.NumberColumn(
                    "Availability",
                    format="%.0f days"
                )
        }
    )

    st.write(
        f"Showing **{len(table_df):,}** listings."
    )

    download_df = table_source.drop(
        columns=["listing_id_display"],
        errors="ignore"
    )

    csv_data = download_df.to_csv(
        index=False
    ).encode("utf-8")

    st.download_button(
        label="Download Filtered Data",
        data=csv_data,
        file_name="filtered_airbnb_data.csv",
        mime="text/csv"
    )