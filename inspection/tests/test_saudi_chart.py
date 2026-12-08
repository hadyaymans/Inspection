"""The Saudi chart must be a well-formed tree that covers the company defaults."""

from frappe.tests import UnitTestCase

from inspection.accounting.saudi_chart import ACCOUNTS, COMPANY_DEFAULTS, build_tree


class TestSaudiChart(UnitTestCase):
	def test_numbers_and_names_are_unique(self):
		self.assertEqual(len({a[0] for a in ACCOUNTS}), len(ACCOUNTS))
		self.assertEqual(len({a[1] for a in ACCOUNTS}), len(ACCOUNTS))

	def test_every_default_points_at_a_ledger_account(self):
		numbers = [a[0] for a in ACCOUNTS]
		for field, number in COMPANY_DEFAULTS.items():
			self.assertIn(number, numbers, field)
			self.assertFalse([n for n in numbers if n != number and n.startswith(number)], field)

	def test_tree_has_the_five_roots(self):
		self.assertEqual(list(build_tree()), ["Assets", "Liabilities", "Equity", "Income", "Expenses"])
