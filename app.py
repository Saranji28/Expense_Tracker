import streamlit as st
import pandas as pd
import plotly.express as px
from streamlit_option_menu import option_menu

from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from database import (
    create_database,
    register_user,
    login_user,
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


# ==========================================
# APPLICATION CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="Multi-User Expense Tracker",
    page_icon="💰",
    layout="wide"
)

st.markdown("""
<style>

/* Main application */

.stApp {
    background-color: #f5f7fb;
    color: #172033;
}

/* Responsive content area */

.block-container {
    width: 100%;
    max-width: 1400px;
    padding: 1.5rem 1.5rem 4rem;
    margin: auto;
    box-sizing: border-box;
}

/* Prevent oversized content */

.block-container * {
    box-sizing: border-box;
}

/* Dashboard headings */

.dashboard-title {
    font-size: clamp(24px, 4vw, 34px);
    font-weight: 750;
    color: #172033;
}

.dashboard-subtitle {
    font-size: 14px;
    color: #64748b;
    margin-bottom: 20px;
}

/* Financial metric cards */

.metric-card {
    width: 100%;
    min-width: 0;
    background: #ffffff;
    padding: 18px;
    border-radius: 16px;
    border: 1px solid #e2e8f0;
    box-shadow: 0 4px 12px rgba(0,0,0,0.04);
    overflow-wrap: anywhere;
}

.metric-label {
    font-size: 13px;
    color: #64748b;
    margin-bottom: 10px;
}

.metric-value {
    font-size: clamp(19px, 2vw, 28px);
    font-weight: 750;
    color: #172033;
    overflow-wrap: anywhere;
}

.metric-caption {
    font-size: 12px;
    color: #94a3b8;
    margin-top: 8px;
}

/* Section headings */

.section-title {
    font-size: 20px;
    font-weight: 700;
    color: #172033;
    margin: 24px 0 14px;
}

/* Charts */

[data-testid="stPlotlyChart"] {
    width: 100%;
    max-width: 100%;
}

/* Dataframes */

[data-testid="stDataFrame"] {
    max-width: 100%;
    overflow-x: auto;
}

/* Buttons */

.stButton > button {
    width: 100%;
    min-height: 44px;
    border-radius: 10px;
}

/* Mobile screens */

@media (max-width: 768px) {

    .block-container {
        padding: 1rem 0.75rem 3rem;
    }

    .dashboard-title {
        font-size: 25px;
    }

    .section-title {
        font-size: 18px;
    }

    .metric-card {
        padding: 14px;
        margin-bottom: 8px;
    }

    .metric-value {
        font-size: 21px;
    }

    .metric-label {
        font-size: 12px;
    }

    .metric-caption {
        font-size: 11px;
    }

}

</style>
""", unsafe_allow_html=True)

# ==========================================
# INITIALIZE DATABASE
# ==========================================

create_database()


# ==========================================
# HELPER FUNCTIONS
# ==========================================

def rupees_to_paise(amount):

    return int(
        (
            Decimal(str(amount)) * 100
        ).quantize(
            Decimal("1"),
            rounding=ROUND_HALF_UP
        )
    )


def format_currency(paise):

    return f"₹{paise / 100:,.2f}"


# ==========================================
# SESSION MANAGEMENT
# ==========================================

if "user" not in st.session_state:

    st.session_state.user = None


# ==========================================
# LOGIN / REGISTRATION PAGE
# ==========================================

if st.session_state.user is None:

    st.title("💰 Personal Expense Tracker")

    st.subheader("Welcome!")

    option = st.radio(
        "Select Option",
        [
            "Login",
            "Register"
        ],
        horizontal=True
    )

    with st.form("authentication_form"):

        username = st.text_input(
            "Username"
        )

        password = st.text_input(
            "Password",
            type="password"
        )

        submitted = st.form_submit_button(
            option,
            use_container_width=True
        )

    if submitted:

        if not username.strip() or not password:

            st.error(
                "Please enter username and password."
            )

        elif option == "Register":

            if len(password) < 12:

                st.error(
                    "Password must contain at least "
                    "12 characters."
                )

            else:

                registered = register_user(
                    username,
                    password
                )

                if registered:

                    st.success(
                        "Account created successfully! "
                        "Please log in."
                    )

                else:

                    st.error(
                        "Registration failed. "
                        "Username may already exist."
                    )

        else:

            user = login_user(
                username,
                password
            )

            if user:

                st.session_state.user = user

                st.rerun()

            else:

                st.error(
                    "Invalid username or password."
                )

    st.stop()


# ==========================================
# LOGGED-IN USER
# ==========================================

user = st.session_state.user

user_id = user["id"]

username = user["username"]


# ==========================================
# SIDEBAR
# ==========================================

st.sidebar.title("💰 Expense Tracker")

st.sidebar.success(
    f"Logged in as: {username}"
)

menu = option_menu(
    menu_title=None,

    options=[
        "Dashboard",
        "Add Expense",
        "View Expenses",
        "Budget Settings"
    ],

    icons=[
        "speedometer2",
        "plus-circle",
        "receipt",
        "gear"
    ],

    menu_icon="wallet2",

    default_index=0,

    orientation="horizontal",

    styles={
        "container": {
            "padding": "5px",
            "background-color": "#ffffff",
            "border-radius": "12px"
        },

        "icon": {
            "color": "#2563eb",
            "font-size": "18px"
        },

        "nav-link": {
            "font-size": "13px",
            "text-align": "center",
            "margin": "2px",
            "border-radius": "10px"
        },

        "nav-link-selected": {
            "background-color": "#2563eb",
            "color": "white"
        }
    }
)

st.sidebar.divider()

if st.sidebar.button(
    "🚪 Logout",
    use_container_width=True
):

    st.session_state.user = None

    st.rerun()


# ==========================================
# LOAD USER EXPENSES
# ==========================================

expenses = get_expenses(user_id)

df = prepare_dataframe(expenses)

today = date.today()


# ==========================================
# PAGE 1: DASHBOARD
# ==========================================

if menu == "Dashboard":

    st.title("📊 Expense Dashboard")

    st.write(
        f"Welcome back, **{username}**!"
    )

    col1, col2 = st.columns(2)

    with col1:

        selected_year = st.number_input(
            "Select Year",
            min_value=2000,
            max_value=2100,
            value=today.year,
            step=1
        )

    with col2:

        selected_month = st.selectbox(
            "Select Month",
            options=list(range(1, 13)),
            index=today.month - 1,
            format_func=lambda x:
                date(2000, x, 1).strftime("%B")
        )

    monthly_df = get_monthly_expenses(
        df,
        selected_year,
        selected_month
    )

    monthly_total = get_total_expenses_paise(
        monthly_df
    )

    overall_total = get_total_expenses_paise(
        df
    )

    budget = get_monthly_budget(
        user_id,
        selected_year,
        selected_month
    )

    remaining = budget - monthly_total

    col1, col2, col3 = st.columns(3)

    with col1:

        st.metric(
            "Monthly Expenses",
            format_currency(monthly_total)
        )

    with col2:

        st.metric(
            "Overall Expenses",
            format_currency(overall_total)
        )

    with col3:

        st.metric(
            "Budget Remaining",
            format_currency(remaining)
            if budget > 0 else "Not Set"
        )

    st.divider()

    # Monthly budget progress

    st.subheader("🎯 Monthly Budget")

    if budget > 0:

        percentage = monthly_total / budget

        st.progress(
            min(percentage, 1.0)
        )

        st.write(
            f"{percentage * 100:.1f}% of budget used"
        )

        if monthly_total > budget:

            st.error(
                "⚠️ Monthly budget exceeded!"
            )

        elif percentage >= 0.8:

            st.warning(
                "You have used at least 80% "
                "of your monthly budget."
            )

        else:

            st.success(
                "Your spending is within budget."
            )

    else:

        st.info(
            "Set your monthly budget "
            "in Budget Settings."
        )

    st.divider()

    # Charts

    if monthly_df.empty:

        st.info(
            "No expenses recorded for this month."
        )

    else:

        category_data = get_category_summary(
            monthly_df
        )

        daily_data = get_daily_summary(
            monthly_df
        )

        col1, col2 = st.columns(2)

        with col1:

            st.subheader(
                "Expenses by Category"
            )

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

            st.subheader(
                "Daily Spending"
            )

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

        st.subheader(
            "Category Summary"
        )

        st.dataframe(
            category_data[
                ["category", "amount"]
            ],
            use_container_width=True,
            hide_index=True
        )


# ==========================================
# PAGE 2: ADD EXPENSE
# ==========================================

elif menu == "Add Expense":

    st.title("➕ Add New Expense")

    with st.form(
        "expense_form",
        clear_on_submit=True
    ):

        expense_date = st.date_input(
            "Expense Date",
            value=today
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
            value=100.0,
            step=10.0,
            format="%.2f"
        )

        description = st.text_area(
            "Description",
            placeholder="Enter expense details"
        )

        submitted = st.form_submit_button(
            "💾 Save Expense",
            use_container_width=True
        )

    if submitted:

        amount_paise = rupees_to_paise(
            amount
        )

        if amount_paise <= 0:

            st.error(
                "Please enter a valid amount."
            )

        else:

            add_expense(
                user_id,
                expense_date,
                category,
                amount_paise,
                description.strip()
            )

            st.success(
                "Expense added successfully!"
            )


# ==========================================
# PAGE 3: VIEW EXPENSES
# ==========================================

elif menu == "View Expenses":

    st.title("📋 My Expense History")

    if df.empty:

        st.info(
            "No expenses recorded yet."
        )

    else:

        col1, col2 = st.columns(2)

        with col1:

            categories = sorted(
                df["category"].unique().tolist()
            )

            selected_categories = st.multiselect(
                "Filter by Category",
                categories,
                default=categories
            )

        with col2:

            month_options = (
                df["date"]
                .dt.to_period("M")
                .astype(str)
                .unique()
                .tolist()
            )

            selected_period = st.selectbox(
                "Filter by Month",
                ["All Months"] + sorted(
                    month_options,
                    reverse=True
                )
            )

        filtered_df = df[
            df["category"].isin(
                selected_categories
            )
        ].copy()

        if selected_period != "All Months":

            filtered_df = filtered_df[
                filtered_df["date"]
                .dt.strftime("%Y-%m")
                == selected_period
            ]

        total = get_total_expenses_paise(
            filtered_df
        )

        st.metric(
            "Filtered Expenses",
            format_currency(total)
        )

        display_df = filtered_df[
            [
                "id",
                "date",
                "category",
                "amount",
                "description"
            ]
        ].copy()

        display_df["date"] = (
            display_df["date"].dt.date
        )

        st.dataframe(
            display_df,
            use_container_width=True,
            hide_index=True
        )

        csv_data = display_df.to_csv(
            index=False
        )

        st.download_button(
            "📥 Download CSV",
            data=csv_data,
            file_name="my_expenses.csv",
            mime="text/csv"
        )

        st.divider()

        # Delete expense

        st.subheader(
            "🗑️ Delete Expense"
        )

        expense_options = {
            int(row["id"]): (
                f"#{int(row['id'])} | "
                f"{row['category']} | "
                f"{format_currency(int(row['amount_paise']))}"
            )
            for _, row in df.iterrows()
        }

        selected_id = st.selectbox(
            "Select Expense",
            options=list(
                expense_options.keys()
            ),
            format_func=lambda x:
                expense_options[x]
        )

        confirm_delete = st.checkbox(
            "I confirm that I want "
            "to delete this expense."
        )

        if st.button(
            "Delete Selected Expense"
        ):

            if not confirm_delete:

                st.warning(
                    "Please confirm deletion."
                )

            else:

                deleted = delete_expense(
                    user_id,
                    selected_id
                )

                if deleted:

                    st.success(
                        "Expense deleted successfully!"
                    )

                    st.rerun()

                else:

                    st.error(
                        "Expense not found."
                    )


# ==========================================
# PAGE 4: BUDGET SETTINGS
# ==========================================

elif menu == "Budget Settings":

    st.title("⚙️ Monthly Budget Settings")

    col1, col2 = st.columns(2)

    with col1:

        selected_year = st.number_input(
            "Year",
            min_value=2000,
            max_value=2100,
            value=today.year
        )

    with col2:

        selected_month = st.selectbox(
            "Month",
            list(range(1, 13)),
            index=today.month - 1,
            format_func=lambda x:
                date(2000, x, 1).strftime("%B")
        )

    current_budget = get_monthly_budget(
        user_id,
        selected_year,
        selected_month
    )

    st.info(
        "Current Budget: "
        f"{format_currency(current_budget)}"
    )

    with st.form("budget_form"):

        budget = st.number_input(
            "Monthly Budget (₹)",
            min_value=0.0,
            value=current_budget / 100,
            step=500.0,
            format="%.2f"
        )

        submitted = st.form_submit_button(
            "Save Budget"
        )

    if submitted:

        save_monthly_budget(
            user_id,
            selected_year,
            selected_month,
            rupees_to_paise(budget)
        )

        st.success(
            "Monthly budget updated!"
        )

        st.rerun()