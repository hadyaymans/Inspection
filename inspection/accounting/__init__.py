"""Saudi accounting setup: SAR, chart of accounts and VAT 15%.

    bench --site <site> execute inspection.accounting.setup_saudi_accounting --kwargs "{'company': '...'}"

It replaces the company's chart of accounts and tax templates, so it is never run
automatically and refuses to run once the company has transactions.
"""

import frappe
from erpnext.accounts.doctype.account.chart_of_accounts.chart_of_accounts import create_charts
from erpnext.accounts.doctype.chart_of_accounts_importer.chart_of_accounts_importer import (
	unset_existing_data,
)
from frappe import _

from inspection.accounting.saudi_chart import (
	ACCOUNTS,
	COMPANY_DEFAULTS,
	EXPENSE_CLAIM_ACCOUNTS,
	EXPENSE_CLAIM_FALLBACK,
	build_tree,
)

CURRENCY = "SAR"
VAT_TITLE = "KSA VAT 15%"


def setup_saudi_accounting(company):
	frappe.only_for(("System Manager", "Accounts Manager"))
	doc = frappe.get_doc("Company", company)
	if doc.check_if_transactions_exist() or frappe.db.exists("GL Entry", {"company": company}):
		frappe.throw(_("{0} already has transactions. Its currency and chart cannot be replaced.").format(company))

	frappe.db.set_value("Currency", CURRENCY, "enabled", 1)
	claim_types = frappe.get_all("Expense Claim Account", {"company": company}, pluck="parent")
	_remove_old_setup(company)
	_set_company(company)
	_create_chart(company)
	_map_expense_claim_types(company, claim_types)
	_create_vat_templates(company)
	_set_site_currency()
	frappe.clear_cache()
	return {"company": company, "currency": CURRENCY, "accounts": frappe.db.count("Account", {"company": company})}


def _remove_old_setup(company):
	for name in frappe.get_all("Item Tax Template", {"company": company}, pluck="name"):
		frappe.delete_doc("Item Tax Template", name)
	frappe.db.delete("Expense Claim Account", {"company": company})
	vat_template = frappe.db.get_single_value("Inspection Settings", "vat_template")
	if frappe.db.get_value("Sales Taxes and Charges Template", vat_template, "company") == company:
		frappe.db.set_single_value("Inspection Settings", "vat_template", None)
	unset_existing_data(company)


def _set_company(company):
	doc = frappe.get_doc("Company", company)
	doc.country = "Saudi Arabia"
	doc.default_currency = CURRENCY
	# Keep ERPNext from adding its own default chart and taxes while there are no accounts.
	frappe.local.flags.ignore_chart_of_accounts = True
	try:
		doc.check_country_change = lambda: None
		doc.save()
	finally:
		frappe.local.flags.ignore_chart_of_accounts = False


def _create_chart(company):
	frappe.local.flags.ignore_root_company_validation = True
	create_charts(company, custom_chart=build_tree(CURRENCY))

	accounts = dict(
		frappe.get_all("Account", {"company": company}, ["account_number", "name"], as_list=True)
	)
	if frappe.db.has_column("Account", "account_name_ar"):
		for number, _name, name_ar, _type in ACCOUNTS:
			frappe.db.set_value("Account", accounts[number], "account_name_ar", name_ar, update_modified=False)

	doc = frappe.get_doc("Company", company)
	doc.update({field: accounts[number] for field, number in COMPANY_DEFAULTS.items()})
	doc.save()


def _map_expense_claim_types(company, claim_types):
	for claim_type in claim_types:
		number = EXPENSE_CLAIM_ACCOUNTS.get(claim_type, EXPENSE_CLAIM_FALLBACK)
		doc = frappe.get_doc("Expense Claim Type", claim_type)
		# HRMS may already have added a row for the company while it was being saved.
		row = next((r for r in doc.accounts if r.company == company), None) or doc.append(
			"accounts", {"company": company}
		)
		row.default_account = frappe.db.get_value("Account", {"company": company, "account_number": number})
		doc.save()


def _create_vat_templates(company):
	templates = {}
	for doctype, number, extra in (
		("Sales Taxes and Charges Template", "2131", {}),
		("Purchase Taxes and Charges Template", "1151", {"category": "Total", "add_deduct_tax": "Add"}),
	):
		account = frappe.db.get_value("Account", {"company": company, "account_number": number})
		templates[doctype] = frappe.get_doc(
			{
				"doctype": doctype,
				"title": VAT_TITLE,
				"company": company,
				"is_default": 1,
				"taxes": [
					{
						"charge_type": "On Net Total",
						"account_head": account,
						"rate": 15,
						"description": "VAT 15% / ضريبة القيمة المضافة",
						**extra,
					}
				],
			}
		).insert().name

	frappe.db.set_single_value("Inspection Settings", "vat_template", templates["Sales Taxes and Charges Template"])


def _set_site_currency():
	defaults = frappe.get_single("Global Defaults")
	defaults.default_currency = CURRENCY
	defaults.save()
	frappe.db.set_single_value("System Settings", "currency", CURRENCY)
	frappe.db.set_default("currency", CURRENCY)
	for name in frappe.get_all("Price List", {"currency": ("!=", CURRENCY)}, pluck="name"):
		if not frappe.db.exists("Item Price", {"price_list": name}):
			frappe.db.set_value("Price List", name, "currency", CURRENCY)
