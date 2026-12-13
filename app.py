%%writefile app.py
from pathlib import Path
import streamlit as st
import pandas as pd
import plotly.graph_objects as go

st.set_page_config(
    page_title="DVD Shelf Inventory Decision",
    page_icon="📀",
    layout="wide"
)

# Resolve CSV path relative to app.py (works locally and on Streamlit Cloud)
BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR / "dvd_july_2005.csv"

RECOMMENDED = "Store 1 Action"
ALTERNATIVE = "Store 1 Family"

BLUE = "#1F618D"   # Recommended
AMBER = "#D68910"  # Strongest alternative
GRAY = "#BDC3C7"   # Other shelves

if not DATA_PATH.exists():
    st.error(
        "Could not find `dvd_july_2005.csv` in the repository root. "
        "Confirm it is uploaded alongside `app.py`."
    )
    st.stop()


@st.cache_data
def load_data():
    df = pd.read_csv(DATA_PATH)
    df["shelf"] = "Store " + df["store_id"].astype(str) + " " + df["category_name"]

    summary = (
        df.groupby("shelf", as_index=False)
        .agg(
            copies_stocked=("inventory_id", "nunique"),
            july_rentals=("rental_id", "nunique"),
            distinct_customers=("customer_id", "nunique"),
        )
    )
    summary["rentals_per_copy"] = summary["july_rentals"] / summary["copies_stocked"]
    summary = summary.sort_values("july_rentals", ascending=False).reset_index(drop=True)
    return df, summary


df, summary = load_data()


def get_color(shelf_name):
    if shelf_name == RECOMMENDED:
        return BLUE
    elif shelf_name == ALTERNATIVE:
        return AMBER
    return GRAY


bar_colors = [get_color(s) for s in summary["shelf"]]

# --- Header & Executive KPIs ---
st.title("Which DVD Shelf Gets the Next 10 Copies?")
st.caption("July 2005 Rental Inventory Analysis | Store 1 vs. Store 2 (Action, Comedy, Family)")

rec_row = summary[summary["shelf"] == RECOMMENDED].iloc[0]
alt_row = summary[summary["shelf"] == ALTERNATIVE].iloc[0]

k1, k2, k3 = st.columns(3)
k1.metric("Recommended Shelf", RECOMMENDED, f"{int(rec_row['july_rentals'])} rentals (+{int(rec_row['july_rentals'] - alt_row['july_rentals'])} vs. #2)")
k2.metric("Strongest Alternative", ALTERNATIVE, f"{alt_row['rentals_per_copy']:.3f} rentals/copy (vs. {rec_row['rentals_per_copy']:.3f})")
k3.metric("Audience Reach Leader", f"{int(rec_row['distinct_customers'])} Customers", f"+{int(rec_row['distinct_customers'] - alt_row['distinct_customers'])} distinct customers vs. #2")

st.caption("Color guide across all charts: **Blue** = Store 1 Action (Recommended) | **Amber** = Store 1 Family (Strongest Alternative) | **Gray** = Other Shelves")
st.divider()

# ---------------------------------------------------------
# CHART 1: Total July Rentals (Zoomed: 150 to 270)
# ---------------------------------------------------------
st.subheader("1. Where was rental demand highest?")
fig1 = go.Figure(go.Bar(
    x=summary["shelf"],
    y=summary["july_rentals"],
    marker_color=bar_colors,
    text=summary["july_rentals"].astype(int),
    textposition="outside",
    customdata=summary["copies_stocked"],
    hovertemplate="<b>%{x}</b><br>July Rentals: %{y}<br>Copies Stocked: %{customdata}<extra></extra>"
))
fig1.update_layout(
    title="Store 1 Action Led Total July Demand with 252 Rentals (+17 Ahead of Store 1 Family)",
    yaxis_title="Total July Rentals (Checkouts)",
    xaxis_title="",
    yaxis=dict(range=[150, 270]),
    height=420
)
st.plotly_chart(fig1, use_container_width=True)
st.caption("Note: Y-axis zoomed to 150–270 to highlight differences across shelves.")

# ---------------------------------------------------------
# CHART 2: Rentals per Stocked Copy (Zoomed: 1.35 to 1.53)
# ---------------------------------------------------------
st.subheader("2. Which shelves worked hardest?")
fig2 = go.Figure(go.Bar(
    x=summary["shelf"],
    y=summary["rentals_per_copy"],
    marker_color=bar_colors,
    text=[f"{v:.3f}" for v in summary["rentals_per_copy"]],
    textposition="outside",
    customdata=summary[["july_rentals", "copies_stocked"]],
    hovertemplate="<b>%{x}</b><br>Rentals / Copy: %{y:.3f}<br>Rentals: %{customdata[0]} | Copies: %{customdata[1]}<extra></extra>"
))
fig2.update_layout(
    title="Store 1 Family (1.497) and Store 1 Action (1.491) Virtually Tied in Rentals per Stocked Copy",
    yaxis_title="Rentals per Stocked Copy",
    xaxis_title="",
    yaxis=dict(range=[1.35, 1.53]),
    height=420
)
st.plotly_chart(fig2, use_container_width=True)
st.caption("Note: Y-axis zoomed to 1.35–1.53 to make small per-copy differences visible.")

# ---------------------------------------------------------
# CHART 3: Distinct Customers (Zoomed: 140 to 225)
# ---------------------------------------------------------
st.subheader("3. How broad was the customer base?")
fig3 = go.Figure(go.Bar(
    x=summary["shelf"],
    y=summary["distinct_customers"],
    marker_color=bar_colors,
    text=summary["distinct_customers"].astype(int),
    textposition="outside",
    customdata=summary["july_rentals"],
    hovertemplate="<b>%{x}</b><br>Distinct Customers: %{y}<br>Total Rentals: %{customdata}<extra></extra>"
))
fig3.update_layout(
    title="Store 1 Action Reached the Broadest Audience with 209 Distinct Customers",
    yaxis_title="Distinct Customers",
    xaxis_title="",
    yaxis=dict(range=[140, 225]),
    height=420
)
st.plotly_chart(fig3, use_container_width=True)
st.caption("Note: Y-axis zoomed to 140–225 to highlight differences in audience reach.")

# ---------------------------------------------------------
# CHART 4: Top 3 Films vs. Remaining Films (Finalists Only)
# ---------------------------------------------------------
st.subheader("4. Was demand spread across titles or concentrated in one hit?")

finalists = [RECOMMENDED, ALTERNATIVE]
top3_pcts = []
rest_pcts = []
top3_labels = []

for shelf in finalists:
    sub = df[df["shelf"] == shelf]
    total_rentals = sub["rental_id"].nunique()
    film_counts = (
        sub.groupby("film_title", as_index=False)["rental_id"]
        .nunique()
        .rename(columns={"rental_id": "rentals"})
        .sort_values(["rentals", "film_title"], ascending=[False, True])
    )
    top3 = film_counts.head(3)
    top3_share = (top3["rentals"].sum() / total_rentals) * 100
    top3_pcts.append(top3_share)
    rest_pcts.append(100 - top3_share)
    titles_text = ", ".join([f"{row['film_title']} ({int(row['rentals'])})" for _, row in top3.iterrows()])
    top3_labels.append(titles_text)

fig4 = go.Figure()
fig4.add_trace(go.Bar(
    y=finalists,
    x=top3_pcts,
    name="Top 3 Most-Rented Films",
    orientation="h",
    marker_color=[BLUE, AMBER],
    text=[f"{v:.1f}%" for v in top3_pcts],
    textposition="inside",
    customdata=top3_labels,
    hovertemplate="<b>%{y} — Top 3 Films</b><br>Share: %{x:.1f}%<br>Titles: %{customdata}<extra></extra>"
))
fig4.add_trace(go.Bar(
    y=finalists,
    x=rest_pcts,
    name="All Remaining Films",
    orientation="h",
    marker_color="#D5D8DC",
    text=[f"{v:.1f}%" for v in rest_pcts],
    textposition="inside",
    hovertemplate="<b>%{y} — Remaining Films</b><br>Share: %{x:.1f}%<extra></extra>"
))
fig4.update_layout(
    barmode="stack",
    title="Demand Was Broadly Spread: Top 3 Films Accounted for Under 10% in Both Finalists",
    xaxis_title="Share of July Rentals (%)",
    yaxis=dict(autorange="reversed"),
    xaxis=dict(range=[0, 100], ticksuffix="%"),
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    height=340
)
st.plotly_chart(fig4, use_container_width=True)

st.markdown(f"**{RECOMMENDED} Top 3 Films:** {top3_labels[0]}")
st.markdown(f"**{ALTERNATIVE} Top 3 Films:** {top3_labels[1]}")

# ---------------------------------------------------------
# CHART 5: Interactive Challenge Test (Fixed Zoom: 1.45 to 1.515)
# ---------------------------------------------------------
st.subheader("5. Does your recommendation survive a challenge?")

mode = st.radio(
    "Include or exclude each finalist's #1 most-rented film (removes both its rentals and inventory copies):",
    ["Include #1 Film (All Titles)", "Exclude #1 Film from Each Finalist"],
    horizontal=True,
)

challenge_rows = []
excluded_notes = []

for shelf in finalists:
    sub = df[df["shelf"] == shelf]
    film_counts = (
        sub.groupby(["film_id", "film_title"], as_index=False)["rental_id"]
        .nunique()
        .rename(columns={"rental_id": "rentals"})
        .sort_values(["rentals", "film_title"], ascending=[False, True])
    )
    top1_id = film_counts.iloc[0]["film_id"]
    top1_title = film_counts.iloc[0]["film_title"]
    top1_rentals = int(film_counts.iloc[0]["rentals"])
    top1_copies = sub[sub["film_id"] == top1_id]["inventory_id"].nunique()
    excluded_notes.append(f"**{shelf}:** {top1_title} ({top1_rentals} rentals, {top1_copies} copies)")

    if mode == "Exclude #1 Film from Each Finalist":
        sub = sub[sub["film_id"] != top1_id]

    rentals = sub["rental_id"].nunique()
    copies = sub["inventory_id"].nunique()
    challenge_rows.append({
        "shelf": shelf,
        "rentals": rentals,
        "copies": copies,
        "rpc": rentals / copies
    })

challenge_df = pd.DataFrame(challenge_rows)

chart5_title = (
    "With All Films Included: Store 1 Family Edges Store 1 Action (1.497 vs. 1.491)"
    if mode == "Include #1 Film (All Titles)"
    else "Excluding #1 Film: Store 1 Family Still Leads Slightly (1.490 vs. 1.479)"
)

fig5 = go.Figure(go.Bar(
    x=challenge_df["shelf"],
    y=challenge_df["rpc"],
    marker_color=[BLUE, AMBER],
    width=0.45,
    text=[f"{v:.3f}" for v in challenge_df["rpc"]],
    textposition="outside",
    customdata=challenge_df[["rentals", "copies"]],
    hovertemplate="<b>%{x}</b><br>Rentals / Copy: %{y:.3f}<br>Rentals: %{customdata[0]} | Copies: %{customdata[1]}<extra></extra>"
))
fig5.update_layout(
    title=chart5_title,
    yaxis_title="Rentals per Stocked Copy",
    xaxis_title="",
    yaxis=dict(range=[1.45, 1.515]),
    height=400
)
st.plotly_chart(fig5, use_container_width=True)

st.caption("Note: Y-axis fixed at 1.45–1.515 across both toggle settings | Top film removed when excluded — " + " | ".join(excluded_notes))

if mode == "Exclude #1 Film from Each Finalist":
    st.info(
        "Removing the top film from each finalist does **not** change the ranking: "
        "Store 1 Family stays slightly ahead on rentals per copy (1.490 vs. 1.479), while "
        "Store 1 Action still leads in total rental volume (244 vs. 228). Neither shelf relies on a single hit."
    )

with st.expander("Preview Summary Table & Raw Extract"):
    st.dataframe(summary, use_container_width=True)
    st.dataframe(df.head(10), use_container_width=True)
