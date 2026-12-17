"""Home dashboard: each role sees only its own sections, every period works, the numbers follow the data,
and staff land on the Inspection workspace. Everything rolls back after each test."""

import frappe
from frappe.tests import IntegrationTestCase

from inspection.dashboard_page import get_dashboard, install_block
from inspection.tests.test_phase1 import make_user
from inspection.tests.test_phase2 import as_user

USERS = {
	"dash-gm@example.com": ("General Manager", {"todo", "management"}),
	"dash-sales@example.com": ("Sales User", {"todo", "sales"}),
	"dash-tm@example.com": ("Technical Manager", {"todo", "technical"}),
	"dash-inspector@example.com": ("Inspector", {"todo"}),  # no Employee yet: see test_inspector_needs_employee
	"dash-accounts@example.com": ("Accounts User", {"todo", "accounts"}),
	"dash-quality@example.com": ("Quality Manager", {"todo", "quality"}),
	"dash-buyer@example.com": ("Purchase User", {"todo", "purchasing"}),
}


class TestDashboard(IntegrationTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		for email, (role, _) in USERS.items():
			make_user(email, role)

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.rollback()

	def test_sections_by_role(self):
		for email, (role, expected) in USERS.items():
			data = as_user(email, get_dashboard, "month")
			self.assertEqual({s["key"] for s in data["sections"]}, expected, role)

	def test_manager_sees_everything(self):
		"""Administrator has no Employee, so no personal inspector section."""
		data = get_dashboard("month")
		self.assertEqual(
			{s["key"] for s in data["sections"]},
			{"todo", "management", "sales", "technical", "accounts", "quality", "purchasing"},
		)

	def test_inspector_needs_employee(self):
		employee = frappe.get_all("Employee", {"status": "Active"}, pluck="name", limit=1)[0]
		frappe.db.set_value("Employee", employee, "user_id", "dash-inspector@example.com")
		data = as_user("dash-inspector@example.com", get_dashboard, "month")
		self.assertEqual({s["key"] for s in data["sections"]}, {"todo", "inspector"})

	def test_every_period(self):
		for period in ("month", "quarter", "year", "30"):
			data = get_dashboard(period)
			self.assertEqual(data["period"], period)
			for section in data["sections"]:
				for tile in section.get("tiles", []):
					self.assertIn("label", tile)
					self.assertIn("value", tile)

	def test_new_request_is_counted(self):
		def new_requests():
			data = as_user("dash-sales@example.com", get_dashboard, "month")
			sales = next(s for s in data["sections"] if s["key"] == "sales")
			return sales["tiles"][0]["value"]

		before = new_requests()
		customer = frappe.get_all("Customer", limit=1, pluck="name")[0]
		frappe.get_doc({"doctype": "Inspection Request", "customer": customer, "request_source": "Phone"}).insert(
			ignore_permissions=True, ignore_mandatory=True)
		self.assertEqual(new_requests(), before + 1)

	def test_staff_land_on_inspection(self):
		for email in USERS:
			self.assertEqual(frappe.db.get_value("User", email, "default_workspace"), "Inspection")

	def test_page_installed(self):
		install_block()
		self.assertTrue(frappe.db.exists("Page", "inspection-dashboard"))
		self.assertFalse(frappe.db.exists("Workspace", "Inspection Dashboard"))
		# reached from the Inspection workspace (banner) and its sidebar
		inspection = frappe.get_doc("Workspace", "Inspection")
		self.assertIn("Inspection Dashboard Link", [b.custom_block_name for b in inspection.custom_blocks])
		self.assertTrue(frappe.db.exists("Sidebar Item", {"parent": "Inspection", "link_to": "inspection-dashboard"}))

	def test_chart_points_and_pipeline_open_lists(self):
		data = get_dashboard("month")
		self.assertTrue(data["pipeline"])
		self.assertTrue(all(stage["route"] for stage in data["pipeline"]))
		for section in data["sections"]:
			for chart in section.get("charts", []):
				for links, dataset in zip(chart["links"], chart["data"]["datasets"]):
					self.assertEqual(len(links), len(dataset["values"]), chart["title"])

	def test_only_inspection_documents_are_counted(self):
		"""The company's other sales and purchases on the same site stay out of the dashboard."""
		def value(key, label):
			section = next(s for s in get_dashboard("month")["sections"] if s["key"] == key)
			return next(t["value"] for t in section["tiles"] if t["label"] == label)

		def add(doctype, **values):  # stored as is: only the counted fields matter here
			doc = frappe.get_doc({"doctype": doctype, "company": frappe.defaults.get_global_default("company"),
								  "docstatus": 1, **values})
			doc.name = frappe.generate_hash(length=12)
			doc.db_insert()

		unpaid, to_receive = value("accounts", "Unpaid invoices"), value("purchasing", "Orders to receive")
		add("Sales Invoice", customer_name="Dash other client", posting_date=frappe.utils.today(), outstanding_amount=700)
		add("Purchase Order", per_received=0, status="To Receive and Bill", transaction_date=frappe.utils.today())
		self.assertEqual((value("accounts", "Unpaid invoices"), value("purchasing", "Orders to receive")),
						 (unpaid, to_receive))
		request = frappe.get_all("Inspection Request", limit=1, pluck="name")[0]
		add("Sales Invoice", customer_name="Dash client", posting_date=frappe.utils.today(), outstanding_amount=700,
			inspection_request=request)
		add("Purchase Order", per_received=0, status="To Receive and Bill", transaction_date=frappe.utils.today(),
			for_inspection=1)
		self.assertEqual((value("accounts", "Unpaid invoices"), value("purchasing", "Orders to receive")),
						 (unpaid + 700, to_receive + 1))

	def test_supplier_chart_counts_only_evaluated_suppliers(self):
		def donut():
			quality = next(s for s in get_dashboard("month")["sections"] if s["key"] == "quality")
			chart = next(c for c in quality["charts"] if c["title"] == "Suppliers by approval")
			return dict(zip(chart["data"]["labels"], chart["data"]["datasets"][0]["values"]))

		before = donut()
		self.assertNotIn("Pending", before)
		group = frappe.db.get_value("Supplier Group", {"is_group": 0}) or "All Supplier Groups"
		for name, evaluation in (("Dash ordinary supplier", None), ("Dash evaluated supplier", "SE-DASH-1")):
			frappe.get_doc({"doctype": "Supplier", "supplier_name": name, "supplier_group": group}).insert()
			frappe.db.set_value("Supplier", name, {"approval_status": "Approved", "last_evaluation": evaluation})
		self.assertEqual(donut()["Approved"], before["Approved"] + 1)
