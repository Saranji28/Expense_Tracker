import pandas as pd


# ==========================================
# PREPARE DATAFRAME
# ==========================================

def prepare_dataframe(expenses):

    columns = [
        "id",
        "date",
        "category",
        "amount_paise",
        "description"
    ]

    df = pd.DataFrame(
        expenses,
        columns=columns
    )

    if not df.empty:

        df["date"] = pd.to_datetime(
            df["date"]
        )

        df["amount"] = (
            df["amount_paise"] / 100
        )

    return df


# ==========================================
# FILTER MONTHLY EXPENSES
# ==========================================

def get_monthly_expenses(df, year, month):

    if df.empty:
        return df.copy()

    return df[
        (df["date"].dt.year == year) &
        (df["date"].dt.month == month)
    ].copy()


# ==========================================
# TOTAL EXPENSES
# ==========================================

def get_total_expenses_paise(df):

    if df.empty:
        return 0

    return int(
        df["amount_paise"].sum()
    )


# ==========================================
# CATEGORY SUMMARY
# ==========================================

def get_category_summary(df):

    if df.empty:

        return pd.DataFrame(
            columns=["category", "amount"]
        )

    result = (
        df.groupby(
            "category",
            as_index=False
        )["amount_paise"]
        .sum()
    )

    result["amount"] = (
        result["amount_paise"] / 100
    )

    return result


# ==========================================
# DAILY SUMMARY
# ==========================================

def get_daily_summary(df):

    if df.empty:

        return pd.DataFrame(
            columns=["date", "amount"]
        )

    result = (
        df.groupby(
            "date",
            as_index=False
        )["amount_paise"]
        .sum()
        .sort_values("date")
    )

    result["amount"] = (
        result["amount_paise"] / 100
    )

    return result