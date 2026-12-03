from datetime import date
from decimal import Decimal
from types import SimpleNamespace

from apps.finance.models.transaction import Transaction
from apps.finance.tests.base import BaseFinanceTestCase
from apps.finance.utils import finance_grafics, finance_metrics


class ExpensesAccrualTests(BaseFinanceTestCase):
    """Despesas entram nos indicadores pela data da compra, pagas ou nao."""

    def setUp(self):
        super().setUp()
        self.request = SimpleNamespace(user=self.user)

    def _create_expense(
        self, value, transaction_date, due_date=None, is_paid=False, category=None
    ):
        return Transaction.objects.create(
            user=self.user,
            account=self.checking_account,
            category=category or self.expense_category,
            transaction_value=Decimal(value),
            type="D",
            transaction_date=transaction_date,
            due_date=due_date or transaction_date,
            is_paid=is_paid,
        )

    def test_unpaid_expense_counts_in_purchase_month(self):
        self._create_expense(
            "250.00", date(2026, 8, 5), due_date=date(2026, 9, 10)
        )

        balance = finance_metrics.get_finance_balance(self.request, 8, 2026)
        self.assertEqual(balance["expenses"], Decimal("250.00"))

        # O mes do vencimento nao deve receber a despesa novamente.
        next_month = finance_metrics.get_finance_balance(self.request, 9, 2026)
        self.assertEqual(next_month["expenses"], 0)

    def test_unpaid_income_still_not_counted(self):
        Transaction.objects.create(
            user=self.user,
            account=self.checking_account,
            category=self.income_category,
            transaction_value=Decimal("1000.00"),
            type="C",
            transaction_date=date(2026, 8, 5),
            due_date=date(2026, 8, 5),
            is_paid=False,
        )

        balance = finance_metrics.get_finance_balance(self.request, 8, 2026)
        self.assertEqual(balance["incomes"], 0)

    def test_503020_counts_unpaid_expenses(self):
        essential = self._create_category(
            "Moradia", category_type="despesa", metod_503020="50"
        )
        superfluous = self._create_category(
            "Lazer", category_type="despesa", metod_503020="30"
        )
        Transaction.objects.create(
            user=self.user,
            account=self.checking_account,
            category=self.income_category,
            transaction_value=Decimal("1000.00"),
            type="C",
            transaction_date=date(2026, 8, 5),
            due_date=date(2026, 8, 5),
            is_paid=True,
        )
        self._create_expense(
            "500.00", date(2026, 8, 5), category=essential
        )
        self._create_expense(
            "100.00", date(2026, 8, 20), category=superfluous
        )

        method = finance_metrics.get_finance_method(self.request, 8, 2026)
        self.assertEqual(method["total_incomes"], 1000.0)
        self.assertEqual(method["expenses_essentials"], 500.0)
        self.assertEqual(method["expenses_superfluous"], 100.0)

    def test_essential_average_counts_unpaid_expenses(self):
        essential = self._create_category(
            "Moradia", category_type="despesa", essential=True
        )
        today = date.today()
        prev_month = today.month - 1 or 12
        prev_year = today.year if today.month > 1 else today.year - 1
        self._create_expense(
            "600.00",
            date(prev_year, prev_month, 10),
            category=essential,
        )

        indicators = finance_metrics.get_finance_indicators(self.user)
        self.assertEqual(
            indicators["avg_essential_expenses"], Decimal("100.00")
        )

    def test_expense_charts_count_unpaid_expenses(self):
        self._create_expense("250.00", date(2026, 8, 5))

        (
            labels_essential,
            data_essential,
            _colors_essential,
            labels_non_essential,
            data_non_essential,
            _colors_non_essential,
        ) = finance_grafics.get_finance_expense_month(
            self.request, 8, 2026
        )
        self.assertEqual(labels_non_essential, ["Alimentação"])
        self.assertEqual(data_non_essential, [250])
        self.assertEqual(labels_essential, [])
        self.assertEqual(data_essential, [])

        _labels, expenses, _incomes = (
            finance_grafics.get_finance_incomes_expense_year(
                self.request, 2026
            )
        )
        self.assertEqual(expenses[7], 250)
