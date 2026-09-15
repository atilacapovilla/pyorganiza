import re
from datetime import date

from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from apps.finance.utils import finance_metrics

MONTH_NAMES = [
    "Janeiro", "Fevereiro", "Março", "Abril",
    "Maio", "Junho", "Julho", "Agosto",
    "Setembro", "Outubro", "Novembro", "Dezembro",
]

MONTHS_LIST = [(i + 1, name) for i, name in enumerate(MONTH_NAMES)]


def _parse_month_year(request):
    today = date.today()
    raw_month = re.sub(r"\D", "", request.GET.get("month", str(today.month)))
    raw_year = re.sub(r"\D", "", request.GET.get("year", str(today.year)))
    month = int(raw_month) if raw_month else today.month
    year = int(raw_year) if raw_year else today.year
    if not 1 <= month <= 12:
        month = today.month
    return month, year, today


def _period_context(month, year, today):
    return {
        "selected_month": month,
        "selected_year": year,
        "selected_month_name": MONTH_NAMES[month - 1],
        "months": MONTHS_LIST,
        "year_range": range(today.year - 5, today.year + 2),
    }


def _change_cell(value, positive_good):
    if value == 0:
        return {"cls": "text-muted", "arrow": "", "text": "0,0%"}
    arrow = "bi-arrow-up" if value > 0 else "bi-arrow-down"
    cls = "text-success" if (value > 0) == positive_good else "text-danger"
    return {"cls": cls, "arrow": arrow, "text": f"{abs(value):.1f}%".replace(".", ",")}


def _build_last_months_rows(last_months):
    rows = []
    for index, item in enumerate(last_months):
        row = {
            "month": item["month"],
            "year": item["year"],
            "label": f"{MONTH_NAMES[item['month'] - 1]}/{item['year']}",
            "incomes": item["incomes"],
            "expenses": item["expenses"],
            "balance": item["balance"],
            "first": index == 0,
        }
        if item["balance"] > 0:
            row["balance_cls"] = "text-success"
        elif item["balance"] < 0:
            row["balance_cls"] = "text-danger"
        else:
            row["balance_cls"] = "text-muted"

        if index > 0:
            row["incomes_change"] = _change_cell(item["incomes_change"], True)
            row["expenses_change"] = _change_cell(item["expenses_change"], False)
            row["balance_change"] = _change_cell(item["balance_change"], True)

        rows.append(row)
    return rows


@login_required
def consulta_fluxo_caixa(request):
    finance_accounts_balance = finance_metrics.get_finance_accounts_balance(request)
    total_balance = finance_accounts_balance["balance_total"]
    finance_pendents = finance_metrics.get_finance_pendents(total_balance, request)

    context = {
        "finance_accounts_balance": finance_accounts_balance,
        "finance_pendents": finance_pendents,
    }
    return render(request, "consultas/fluxo_caixa.html", context)


@login_required
def consulta_ultimos_meses(request):
    month, year, today = _parse_month_year(request)
    finance_last_months = finance_metrics.get_finance_last_months(request, month, year)

    context = _period_context(month, year, today)
    context["rows"] = _build_last_months_rows(finance_last_months)
    return render(request, "consultas/ultimos_meses.html", context)


@login_required
def consulta_metodo_503020(request):
    month, year, today = _parse_month_year(request)

    context = _period_context(month, year, today)
    context["finance_method"] = finance_metrics.get_finance_method(request, month, year)
    return render(request, "consultas/metodo_503020.html", context)


@login_required
def consulta_despesas_essenciais(request):
    context = {
        "finance_indicators": finance_metrics.get_finance_indicators(request.user),
    }
    return render(request, "consultas/despesas_essenciais.html", context)
