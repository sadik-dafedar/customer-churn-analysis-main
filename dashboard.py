"""Interactive Customer Churn Analysis Dashboard built with Streamlit and Plotly."""

from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

DATA_ARCHIVE = Path(__file__).parent / "archive (1).zip"

PALETTE = {
    "Retained": "#0B4F8A",
    "Churned": "#F97316",
}


@st.cache_data
def load_data() -> pd.DataFrame:
    """Load and clean the Telco Customer Churn dataset matching the notebook pipeline."""
    df = pd.read_csv(DATA_ARCHIVE)
    df["TotalCharges"] = pd.to_numeric(df["TotalCharges"], errors="coerce")
    df = df.dropna().copy()
    df["ChurnFlag"] = df["Churn"].map({"Yes": 1, "No": 0})
    df["ChurnStatus"] = df["Churn"].map({"Yes": "Churned", "No": "Retained"})
    df["SeniorLabel"] = df["SeniorCitizen"].map({1: "Yes", 0: "No"})
    return df


def style_figure(fig, title: str, height: int = 360):
    """Apply consistent layout styling across all Plotly charts."""
    fig.update_layout(
        title=dict(text=title, font=dict(size=16, color="#0F172A")),
        height=height,
        margin=dict(l=20, r=20, t=50, b=20),
        paper_bgcolor="white",
        plot_bgcolor="white",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1, title=None),
    )
    fig.update_xaxes(showgrid=False, linecolor="#CBD5E1")
    fig.update_yaxes(gridcolor="#E2E8F0", linecolor="#CBD5E1")
    return fig


def render_kpi_card(col, label: str, value: str, subtitle: str) -> None:
    """Render a styled metric card inside a Streamlit column."""
    col.markdown(
        f"""
        <div style="
            background: white;
            border: 1px solid #E2E8F0;
            border-top: 4px solid #0B4F8A;
            border-radius: 10px;
            padding: 16px 18px;
            box-shadow: 0 2px 6px rgba(15, 23, 42, 0.06);
        ">
            <div style="font-size: 0.85rem; color: #475569; font-weight: 600;">{label}</div>
            <div style="font-size: 2rem; color: #0F172A; font-weight: 700; margin: 4px 0;">{value}</div>
            <div style="font-size: 0.8rem; color: #64748B;">{subtitle}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def apply_filters(df: pd.DataFrame) -> pd.DataFrame:
    """Render sidebar filters and return the filtered DataFrame."""
    st.sidebar.header("Filter Customers")

    contracts = st.sidebar.multiselect(
        "Contract Type",
        options=sorted(df["Contract"].unique()),
        default=sorted(df["Contract"].unique()),
    )
    payments = st.sidebar.multiselect(
        "Payment Method",
        options=sorted(df["PaymentMethod"].unique()),
        default=sorted(df["PaymentMethod"].unique()),
    )
    internet = st.sidebar.multiselect(
        "Internet Service",
        options=sorted(df["InternetService"].unique()),
        default=sorted(df["InternetService"].unique()),
    )
    senior = st.sidebar.radio("Senior Citizen", options=["All", "Yes", "No"], index=0)

    tenure_range = st.sidebar.slider(
        "Tenure (Months)",
        min_value=int(df["tenure"].min()),
        max_value=int(df["tenure"].max()),
        value=(int(df["tenure"].min()), int(df["tenure"].max())),
    )
    charge_range = st.sidebar.slider(
        "Monthly Charges ($)",
        min_value=float(df["MonthlyCharges"].min()),
        max_value=float(df["MonthlyCharges"].max()),
        value=(float(df["MonthlyCharges"].min()), float(df["MonthlyCharges"].max())),
    )

    mask = (
        df["Contract"].isin(contracts)
        & df["PaymentMethod"].isin(payments)
        & df["InternetService"].isin(internet)
        & df["tenure"].between(tenure_range[0], tenure_range[1])
        & df["MonthlyCharges"].between(charge_range[0], charge_range[1])
    )
    if senior != "All":
        mask &= df["SeniorLabel"] == senior

    return df.loc[mask].copy()


def main() -> None:
    """Run the Streamlit Customer Churn Analysis Dashboard."""
    st.set_page_config(
        page_title="Customer Churn Analysis Dashboard",
        page_icon="📊",
        layout="wide",
    )

    st.markdown(
        """
        <style>
        .stApp { background-color: #F1F5F9; }
        .dashboard-banner {
            background: linear-gradient(120deg, #071E3D 0%, #0B3B6F 60%, #145DA0 100%);
            color: white;
            padding: 20px 26px;
            border-radius: 12px;
            margin-bottom: 18px;
        }
        .dashboard-banner h1 { margin: 0; font-size: 1.75rem; color: white; }
        .dashboard-banner p { margin: 4px 0 0 0; color: #CBD5E1; font-size: 0.95rem; }
        </style>
        <div class="dashboard-banner">
            <h1>Customer Churn Analysis Dashboard</h1>
            <p>Interactive Telco Customer Retention &amp; Churn Explorer</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    df = load_data()
    filtered = apply_filters(df)

    if filtered.empty:
        st.warning("No customers match the selected filters. Adjust the sidebar filters to view data.")
        st.stop()

    total_customers = len(filtered)
    churned_count = int(filtered["ChurnFlag"].sum())
    retained_count = total_customers - churned_count
    churn_rate = (churned_count / total_customers) * 100
    avg_monthly = filtered["MonthlyCharges"].mean()
    avg_tenure = filtered["tenure"].mean()

    c1, c2, c3, c4 = st.columns(4)
    render_kpi_card(c1, "Total Customers", f"{total_customers:,}", f"{retained_count:,} retained customers")
    render_kpi_card(c2, "Churn Rate", f"{churn_rate:.2f}%", f"{churned_count:,} churned customers")
    render_kpi_card(c3, "Avg Monthly Charges", f"${avg_monthly:.2f}", "Across selected segment")
    render_kpi_card(c4, "Avg Tenure", f"{avg_tenure:.1f} mos", "Customer lifetime in months")

    st.markdown("<div style='height: 14px;'></div>", unsafe_allow_html=True)

    # Row 1: Contract & Monthly Charges
    row1_col1, row1_col2 = st.columns(2)
    with row1_col1:
        contract_counts = (
            filtered.groupby(["Contract", "ChurnStatus"]).size().reset_index(name="Customers")
        )
        fig_contract = px.bar(
            contract_counts,
            x="Contract",
            y="Customers",
            color="ChurnStatus",
            barmode="group",
            color_discrete_map=PALETTE,
            text_auto=True,
        )
        st.plotly_chart(style_figure(fig_contract, "Customer Churn by Contract Type"))

    with row1_col2:
        fig_charges_hist = px.histogram(
            filtered,
            x="MonthlyCharges",
            color="ChurnStatus",
            nbins=30,
            barmode="overlay",
            opacity=0.75,
            color_discrete_map=PALETTE,
        )
        st.plotly_chart(style_figure(fig_charges_hist, "Churn Distribution by Monthly Charges ($)"))

    # Row 2: Tenure & Payment Method
    row2_col1, row2_col2 = st.columns(2)
    with row2_col1:
        fig_tenure = px.histogram(
            filtered,
            x="tenure",
            color="ChurnStatus",
            nbins=15,
            barmode="group",
            color_discrete_map=PALETTE,
        )
        st.plotly_chart(style_figure(fig_tenure, "Customer Churn by Tenure (Months)"))

    with row2_col2:
        payment_counts = (
            filtered.groupby(["PaymentMethod", "ChurnStatus"]).size().reset_index(name="Customers")
        )
        fig_payment = px.bar(
            payment_counts,
            x="PaymentMethod",
            y="Customers",
            color="ChurnStatus",
            barmode="group",
            color_discrete_map=PALETTE,
            text_auto=True,
        )
        fig_payment.update_xaxes(tickangle=-20)
        st.plotly_chart(style_figure(fig_payment, "Customer Churn by Payment Method"))

    # Row 3: MonthlyCharges Boxplot, Correlation Heatmap & Key Insights
    row3_col1, row3_col2, row3_col3 = st.columns([1.1, 1.2, 1])
    with row3_col1:
        fig_box = px.box(
            filtered,
            x="ChurnStatus",
            y="MonthlyCharges",
            color="ChurnStatus",
            color_discrete_map=PALETTE,
        )
        fig_box.update_layout(showlegend=False)
        st.plotly_chart(style_figure(fig_box, "Monthly Charges by Churn Status"))

    with row3_col2:
        numeric_cols = ["SeniorCitizen", "tenure", "MonthlyCharges", "TotalCharges", "ChurnFlag"]
        corr = filtered[numeric_cols].corr().round(2)
        fig_corr = px.imshow(
            corr,
            text_auto=True,
            color_continuous_scale="RdBu_r",
            zmin=-1,
            zmax=1,
            aspect="auto",
        )
        st.plotly_chart(style_figure(fig_corr, "Numeric Feature Correlation Heatmap"))

    with row3_col3:
        mtm_df = filtered[filtered["Contract"] == "Month-to-month"]
        mtm_rate = (mtm_df["ChurnFlag"].mean() * 100) if not mtm_df.empty else 0.0
        st.markdown(
            f"""
            <div style="
                background: white;
                border: 1px solid #E2E8F0;
                border-radius: 10px;
                padding: 18px 20px;
                height: 360px;
                overflow-y: auto;
                box-shadow: 0 2px 6px rgba(15, 23, 42, 0.06);
            ">
                <h4 style="margin-top: 0; color: #0F172A;">Key Insights &amp; Actions</h4>
                <ul style="color: #334155; font-size: 0.92rem; padding-left: 18px; line-height: 1.55;">
                    <li><b>Overall Churn:</b> {churn_rate:.2f}% ({churned_count:,} of {total_customers:,} customers).</li>
                    <li><b>Contract Risk:</b> Month-to-month churn rate is <b>{mtm_rate:.1f}%</b>; promote annual plans.</li>
                    <li><b>New Customer Drop-off:</b> Low-tenure customers churn most frequently—strengthen onboarding.</li>
                    <li><b>Pricing Sensitivity:</b> Churned accounts carry higher median monthly charges.</li>
                    <li><b>Payment Friction:</b> Electronic check users show noticeably higher churn than auto-pay.</li>
                </ul>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with st.expander("Explore Filtered Customer Records"):
        st.dataframe(filtered.drop(columns=["ChurnFlag", "ChurnStatus", "SeniorLabel"]), height=320)


if __name__ == "__main__":
    main()
