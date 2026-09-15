import re
from datetime import date

from django.shortcuts import render
from django.contrib.auth.decorators import login_required

from apps.finance.utils import finance_metrics
from apps.finance.utils import finance_grafics


@login_required
def dashboard(request):
    today = date.today()

    month_str = re.sub(r"\D", "", request.GET.get("month", str(today.month)))
    year_str = re.sub(r"\D", "", request.GET.get("year", str(today.year)))
    month = int(month_str) if month_str else today.month
    year = int(year_str) if year_str else today.year

    (
        labels_essential,
        data_essential,
        colors_essential,
        labels_non_essential,
        data_non_essential,
        colors_non_essential,
    ) = finance_grafics.get_finance_expense_month(request, month, year)

    (
        labels_fixed,
        data_fixed,
        colors_fixed,
        labels_variable,
        data_variable,
        colors_variable,
    ) = finance_grafics.get_finance_expense_spending_type(request, month, year)

    labels_year, data_expenses_year, data_incomes_year = (
        finance_grafics.get_finance_incomes_expense_year(request, year)
    )

    finance_balance = finance_metrics.get_finance_balance(request, month, year)
    balance = finance_balance["balance"]
    if balance > 0:
        finance_balance["tone"] = "success"
    elif balance < 0:
        finance_balance["tone"] = "danger"
    else:
        finance_balance["tone"] = "secondary"

    finance_accounts_balance = finance_metrics.get_finance_accounts_balance(request)

    finance_indicators = finance_metrics.get_finance_indicators(request.user)

    months_list = [
        (1, "Janeiro"), (2, "Fevereiro"), (3, "Março"), (4, "Abril"),
        (5, "Maio"), (6, "Junho"), (7, "Julho"), (8, "Agosto"),
        (9, "Setembro"), (10, "Outubro"), (11, "Novembro"), (12, "Dezembro"),
    ]

    year_range = range(today.year - 5, today.year + 2)

    chart_data = {
        "essential": {
            "labels": labels_essential,
            "data": data_essential,
            "colors": colors_essential,
        },
        "nonEssential": {
            "labels": labels_non_essential,
            "data": data_non_essential,
            "colors": colors_non_essential,
        },
        "fixed": {
            "labels": labels_fixed,
            "data": data_fixed,
            "colors": colors_fixed,
        },
        "variable": {
            "labels": labels_variable,
            "data": data_variable,
            "colors": colors_variable,
        },
        "year": {
            "labels": labels_year,
            "expenses": data_expenses_year,
            "incomes": data_incomes_year,
        },
    }

    context = {
        "finance_balance": finance_balance,
        "finance_accounts_balance": finance_accounts_balance,
        "finance_indicators": finance_indicators,
        "chart_data": chart_data,
        "selected_month": month,
        "selected_year": year,
        "months": months_list,
        "year_range": year_range,
    }

    return render(request, "dashboard/dashboard.html", context)
