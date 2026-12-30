import streamlit as st
import pandas as pd
import plotly.express as px

from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from database import (
    create_database,
    add_expense,
    get_expenses,
    delete_expense,
    save_monthly_budget,
    get_monthly_budget
)

from analytics import (
    prepare_dataframe,
    get_monthly_expenses,
    get_total_expenses_paise,
    get_category_summary,
    get_daily_summary
)


# ----------------------------------
# Application configuration
# ----------------------------------

st.set_page_config(
    page_title="Expense Tracker",
    page_icon="💰",
    layout="wide"
)

create_database()


# ----------------------------------
# Helper functions
# ----------------------------------

def rupees_to_paise(amount):
    return int(
        (Decimal(str(amount)) * 100).quantize(
            Decimal("1"),
            rounding=ROUND_HALF_UP
        )
    )


def format_currency(paise):
    return f"₹{paise / 100:,.2f}"


# ----------------------------------
# Load data
# ----------------------------------

expenses = get_expenses()
df = prepare_dataframe(expenses)


# ----------------------------------
# Sidebar
# ----------------------------------

st.sidebar.title("💰 Expense Tracker")

menu = st.sidebar.radio(
    "Navigation",
    [
        "Dashboard",
        "Add Expense",
        "View Expenses",
        "Budget Settings"
    ]
)

st.sidebar.divider()
st.sidebar.caption("Personal Expense Management")


# ==================================
# PAGE 1: ADD EXPENSE
# ==================================

if menu == "Add Expense":

    st.title("➕ Add New Expense")

    with st.form("add_expense_form", clear_on_submit=True):

        expense_date = st.date_input(
            "Expense Date",
            value=date.today()
        )

        category = st.selectbox(
            "Category",
            [
                "Food",
                "Travel",
                "Shopping",
                "Bills",
                "Rent",
                "Healthcare",
                "Entertainment",
                "Education",
                "Others"
            ]
        )

        amount = st.number_input(
            "Amount (₹)",
            min_value=0.01,
            value=100.00,
            step=10.00,
            format="%.2f"
        )

        description = st.text_area(
            "Description",
            placeholder="Example: Lunch at restaurant"
        )

        submitted = st.form_submit_button(
            "💾 Save Expense",
            use_container_width=True
        )

        if submitted:

            amount_paise = rupees_to_paise(amount)

            if amount_paise <= 0:
                st.error("Enter a valid expense amount.")

            else:
                add_expense(
                    expense_date,
                    category,
                    amount_paise,
                    description.strip()
                )

                st.success(
                    "Expense added successfully!"
                )

                st.balloons()


# ==================================
# PAGE 2: VIEW EXPENSES
# ==================================

elif menu == "View Expenses":

    st.title("📋 Expense History")

    if df.empty:
        st.info("No expenses recorded yet.")

    else:

        col1, col2 = st.columns(2)

        with col1:
            categories = sorted(
                df["category"].unique().tolist()
            )

            selected_categories = st.multiselect(
                "Filter by Category",
                options=categories,
                default=categories
            )

        with col2:
            selected_month = st.selectbox(
                "Filter by Month",
                options=["All Months"] + list(range(1, 13)),
                format_func=lambda x: (
                    "All Months"
                    if x == "All Months"
                    else pd.Timestamp(2000, x, 1).strftime("%B")
                )
            )

        filtered_df = df[
            df["category"].isin(selected_categories)
        ].copy()

        if selected_month != "All Months":
            filtered_df = filtered_df[
                filtered_df["date"].dt.month == selected_month
            ]

        total_paise = get_total_expenses_paise(filtered_df)

        st.metric(
            "Filtered Total",
            format_currency(total_paise)
        )

        display_df = filtered_df[
            ["id", "date", "category", "amount", "description"]
        ].copy()

        display_df["date"] = display_df["date"].dt.date

        st.dataframe(
            display_df,
            use_container_width=True,
            hide_index=True
        )

        # Download expenses
        csv_data = display_df.to_csv(index=False)

        st.download_button(
            "📥 Download CSV",
            data=csv_data,
            file_name="expenses.csv",
            mime="text/csv"
        )

        st.divider()

        # Delete expense
        st.subheader("🗑️ Delete Expense")

        expense_options = {
            int(row["id"]): (
                f"#{int(row['id'])} | "
                f"{row['date'].strftime('%Y-%m-%d')} | "
                f"{row['category']} | "
                f"{format_currency(int(row['amount_paise']))}"
            )
            for _, row in df.iterrows()
        }

        selected_id = st.selectbox(
            "Select Expense",
            options=list(expense_options.keys()),
            format_func=lambda x: expense_options[x]
        )

        confirm_delete = st.checkbox(
            "I confirm that I want to delete this expense"
        )

        if st.button(
            "Delete Selected Expense",
            type="primary"
        ):

            if not confirm_delete:
                st.warning(
                    "Please confirm deletion first."
                )

            else:
                deleted = delete_expense(selected_id)

                if deleted:
                    st.success("Expense deleted successfully!")
                    st.rerun()
                else:
                    st.error("Expense not found.")


# ==================================
# PAGE 3: DASHBOARD
# ==================================

elif menu == "Dashboard":

    st.title("📊 Expense Dashboard")

    today = date.today()

    col1, col2 = st.columns(2)

    with col1:
        selected_year = st.number_input(
            "Year",
            min_value=2000,
            max_value=2100,
            value=today.year,
            step=1
        )

    with col2:
        selected_month = st.selectbox(
            "Month",
            options=list(range(1, 13)),
            index=today.month - 1,
            format_func=lambda x: (
                pd.Timestamp(2000, x, 1).strftime("%B")
            )
        )

    monthly_df = get_monthly_expenses(
        df,
        selected_year,
        selected_month
    )

    monthly_total_paise = get_total_expenses_paise(
        monthly_df
    )

    overall_total_paise = get_total_expenses_paise(df)

    budget_paise = get_monthly_budget()

    remaining_paise = budget_paise - monthly_total_paise

    # Dashboard metrics
    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric(
            "Monthly Expenses",
            format_currency(monthly_total_paise)
        )

    with col2:
        st.metric(
            "Overall Expenses",
            format_currency(overall_total_paise)
        )

    with col3:
        st.metric(
            "Budget Remaining",
            format_currency(remaining_paise)
        )

    # Budget progress
    st.subheader("🎯 Monthly Budget")

    if budget_paise > 0:

        percentage = (
            monthly_total_paise / budget_paise
        )

        st.progress(
            min(percentage, 1.0)
        )

        st.write(
            f"{percentage * 100:.1f}% of monthly budget used"
        )

        if monthly_total_paise > budget_paise:
            st.error(
                "⚠️ You have exceeded your monthly budget!"
            )

        elif percentage >= 0.8:
            st.warning(
                "You have used at least 80% of your budget."
            )

        else:
            st.success(
                "Your spending is within budget."
            )

    else:
        st.info(
            "Set a monthly budget in Budget Settings."
        )

    st.divider()

    # Charts
    if monthly_df.empty:

        st.info(
            "No expenses found for the selected month."
        )

    else:

        col1, col2 = st.columns(2)

        category_data = get_category_summary(
            monthly_df
        )

        daily_data = get_daily_summary(
            monthly_df
        )

        with col1:

            st.subheader("Expenses by Category")

            fig_pie = px.pie(
                category_data,
                names="category",
                values="amount",
                hole=0.4
            )

            st.plotly_chart(
                fig_pie,
                use_container_width=True
            )

        with col2:

            st.subheader("Daily Spending")

            fig_line = px.line(
                daily_data,
                x="date",
                y="amount",
                markers=True
            )

            fig_line.update_layout(
                xaxis_title="Date",
                yaxis_title="Amount (₹)"
            )

            st.plotly_chart(
                fig_line,
                use_container_width=True
            )

        st.subheader("Category Summary")

        st.dataframe(
            category_data[["category", "amount"]],
            use_container_width=True,
            hide_index=True
        )


# ==================================
# PAGE 4: BUDGET SETTINGS
# ==================================

elif menu == "Budget Settings":

    st.title("⚙️ Budget Settings")

    current_budget = get_monthly_budget()

    st.info(
        f"Current Monthly Budget: "
        f"{format_currency(current_budget)}"
    )

    with st.form("budget_form"):

        budget = st.number_input(
            "Set Monthly Budget (₹)",
            min_value=0.0,
            value=current_budget / 100,
            step=500.0,
            format="%.2f"
        )

        submitted = st.form_submit_button(
            "Save Budget"
        )

        if submitted:

            budget_paise = rupees_to_paise(budget)

            save_monthly_budget(budget_paise)

            st.success(
                "Monthly budget updated successfully!"
            )

            st.rerun()