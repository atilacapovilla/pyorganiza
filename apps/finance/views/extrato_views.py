from datetime import date, datetime

from django.contrib.auth.decorators import login_required
from django.contrib.staticfiles import finders
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, render
from django.template.loader import render_to_string
from weasyprint import HTML, CSS

from apps.finance.models.account import Account
from apps.finance.models.transaction import Transaction


def _parse_params(request):
    today = date.today()
    start_date_str = request.GET.get("start_date")
    end_date_str = request.GET.get("end_date")
    account_id = request.GET.get("account")
    status = request.GET.get("status", "todos")

    if start_date_str:
        start_date = datetime.strptime(start_date_str, "%Y-%m-%d").date()
    else:
        start_date = date(today.year, today.month, 1)

    if end_date_str:
        end_date = datetime.strptime(end_date_str, "%Y-%m-%d").date()
    else:
        end_date = today

    return start_date, end_date, account_id, status, today


def _get_extrato_data(user, start_date, end_date, account_id, status, today):
    transactions = (
        Transaction.objects.filter(
            user=user,
            transaction_date__range=[start_date, end_date],
        )
        .select_related("account")
        .order_by("transaction_date", "due_date")
    )

    if account_id:
        transactions = transactions.filter(account__id=account_id)

    if status == "pagos":
        transactions = transactions.filter(is_paid=True)
        status_label = "Pagas"
    elif status == "abertos":
        transactions = transactions.filter(is_paid=False)
        status_label = "Em aberto"
    elif status == "vencidos":
        transactions = transactions.filter(is_paid=False, due_date__lt=today)
        status_label = "Vencidas e não pagas"
    else:
        status_label = "Todas"

    def _affects_balance(transaction):
        return (
            transaction.is_paid
            or transaction.account.type not in Account.PAID_ONLY_TYPES
        )

    balance_transactions = [t for t in transactions if _affects_balance(t)]

    total_creditos = sum(
        (
            t.transaction_value
            for t in balance_transactions
            if t.type == "C"
        ),
        0,
    )
    total_debitos = sum(
        (
            t.transaction_value
            for t in balance_transactions
            if t.type == "D"
        ),
        0,
    )

    if account_id:
        account = get_object_or_404(Account, pk=account_id, user=user)
        opening_balance = account.opening_balance
    else:
        opening_balance = sum(
            Account.objects.filter(user=user).values_list("opening_balance", flat=True)
        )

    running_balance = opening_balance
    extrato_rows = []
    for t in transactions:
        if _affects_balance(t):
            if t.type == "C":
                running_balance += t.transaction_value
            else:
                running_balance -= t.transaction_value
            extrato_rows.append({
                "transaction": t,
                "running_balance": running_balance,
            })
        else:
            extrato_rows.append({
                "transaction": t,
                "running_balance": None,
            })

    return {
        "extrato_rows": extrato_rows,
        "total_creditos": total_creditos,
        "total_debitos": total_debitos,
        "saldo_final": opening_balance + total_creditos - total_debitos,
        "status_label": status_label,
    }


@login_required
def extrato(request):
    start_date, end_date, account_id, status, _ = _parse_params(request)
    context = _get_extrato_data(
        request.user, start_date, end_date, account_id, status, date.today()
    )
    context.update({
        "accounts": Account.objects.filter(user=request.user),
        "start_date": start_date,
        "end_date": end_date,
        "selected_account": account_id,
        "selected_status": status,
    })
    return render(request, "extrato/extrato_list.html", context)


@login_required
def extrato_pdf(request):
    start_date, end_date, account_id, status, today = _parse_params(request)
    context = _get_extrato_data(
        request.user, start_date, end_date, account_id, status, today
    )

    if account_id:
        account_obj = get_object_or_404(Account, pk=account_id, user=request.user)
        account_nome = account_obj.name
    else:
        account_nome = "Todas as contas"

    context.update({
        "account_nome": account_nome,
        "data_emissao": today,
    })

    html_string = render_to_string("extrato/extrato_pdf.html", context)
    response = HttpResponse(content_type="application/pdf")
    response["Content-Disposition"] = (
        f'inline; filename="extrato_{start_date.strftime("%Y%m%d")}_a_{end_date.strftime("%Y%m%d")}.pdf"'
    )
    HTML(string=html_string).write_pdf(
        response, stylesheets=[CSS(finders.find("css/extrato_pdf.css"))]
    )
    return response
