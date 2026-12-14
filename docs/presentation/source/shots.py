"""Read-only screenshots of the test site. Signs in the way `bench browse --user` does; clicks no actions."""
import os
import sys
from urllib.parse import quote

import frappe
from frappe.auth import CookieManager, LoginManager
from playwright.sync_api import sync_playwright

SITE = "inspection.erpnext.cloud"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "shots")
BASE = f"http://{SITE}:8005"
os.makedirs(OUT, exist_ok=True)
frappe.init(site=SITE, sites_path=".")
frappe.connect()

N = "@nds-inspection.example"
U = {
    "tm": "khaled.mansour" + N, "gm": "mahmoud.saleh" + N, "qm": "dina.farouk" + N, "sales": "omar.haddad" + N,
    "insp": "karim.adel" + N, "insp2": "yousef.nabil" + N, "senior": "rania.fawzi" + N, "hr": "salma.hussein" + N,
    "acc": "hala.mostafa" + N, "buy": "tamer.adel" + N, "client": "procurement@alnoor-cement.example",
    "admin": "Administrator", "guest": None,
}


def key(cert):
    return frappe.db.get_value("Inspection Certificate", cert, "verification_key")


def form(dt, name):
    return f"/desk/{dt}/{quote(name)}"


def pdoc(cert):
    return f"/printview?doctype=Inspection%20Certificate&name={cert}&format=Inspection%20Certificate&no_letterhead=1"


SHOTS = [
    ("workspace", "tm", "/desk/inspection"), ("dashboard", "gm", "/desk/inspection-dashboard"),
    ("ir_list", "sales", "/desk/inspection-request"), ("ir_invoiced", "tm", form("inspection-request", "IR-2026-00001")),
    ("ir_scheduled", "tm", form("inspection-request", "IR-2026-00009")),
    ("ir_new", "sales", "/desk/inspection-request/new-inspection-request-1"),
    ("today", "insp", "/desk/inspector-today"), ("approvals", "tm", "/desk/inspection-approvals"),
    ("job", "tm", form("inspection-work-order", "JO-2026-00001")),
    ("record", "tm", form("inspection-record", "INR-2026-00002")),
    ("cert", "tm", form("inspection-certificate", "CERT-2026-00001")),
    ("cert_print", "tm", pdoc("CERT-2026-00001")), ("rpt_print", "tm", pdoc("RPT-2026-00001")),
    ("verify", "guest", f"/verify-certificate?key={key('CERT-2026-00001')}"),
    ("portal", "client", "/client"), ("portal_equipment", "client", "/client?tab=equipment"),
    ("portal_reports", "client", "/client?tab=reports"), ("portal_new", "client", "/client?tab=new"),
    ("portal_docs", "client", "/client?tab=documents"), ("portal_requests", "client", "/client?tab=requests"),
    ("customer", "admin", form("customer", "Al Noor Cement Company")),
    ("equipment", "tm", form("client-equipment", "CEQ-00002")),
    ("eqtype", "tm", form("equipment-type", "EOT")), ("standard", "tm", form("reference-standard", "BS-7121")),
    ("method", "tm", form("inspection-method", "VPL")),
    ("template", "tm", form("inspection-checklist-template", "CL-EOT-v1")),
    ("procedure_list", "tm", "/desk/inspection-procedure"),
    ("authorization", "gm", form("inspector-authorization", "IAUTH-2026-00004")),
    ("qualification", "tm", form("inspector-qualification", "IQ-2026-00002")),
    ("competency_matrix", "admin", "/desk/query-report/Competency%20Matrix"),
    ("qualified", "admin", "/desk/query-report/Qualified%20Inspectors"),
    ("asset_expired", "admin", form("asset", "ACC-ASS-2026-00003")),
    ("calibration", "tm", form("calibration-record", "CAL-2026-00001")),
    ("servicelog", "tm", "/desk/equipment-service-log"),
    ("supplier_eval", "qm", "/desk/supplier-evaluation"), ("supplier", "admin", form("supplier", "Al Waha General Trading")),
    ("purchase_request", "admin", form("material-request", "MAT-MR-2026-00001")),
    ("capability", "gm", form("capability-review", "CAP-2026-00001")),
    ("training_request", "hr", form("training-request", "TRQ-2026-00001")),
    ("quality_new", "qm", "/desk/quality-document/new-quality-document-1"),
    ("record_types", "qm", "/desk/record-type"), ("complaint_new", "qm", "/desk/complaint/new-complaint-1"),
    ("capa_new", "qm", "/desk/corrective-action/new-corrective-action-1"),
    ("audit_new", "qm", "/desk/internal-audit-plan/new-internal-audit-plan-1"),
    ("risk_new", "qm", "/desk/risk/new-risk-1"),
    ("mr_new", "qm", "/desk/management-review/new-management-review-1"),
    ("coi_new", "qm", "/desk/inspector-conflict-of-interest/new-inspector-conflict-of-interest-1"),
    ("iso_clause", "qm", "/desk/iso-clause"),
    ("plan", "gm", form("operational-plan", "OP-2026-004")), ("daily", "gm", form("daily-activity", "DA-2026-12-13-0017")),
    ("plan_perf", "gm", "/desk/query-report/Plan%20Performance"),
    ("sales_target", "gm", "/desk/query-report/Sales%20Target%20vs%20Actual"),
    ("sales_analysis", "acc", "/desk/query-report/Inspection%20Sales%20Analysis"),
    ("invoice", "acc", form("sales-invoice", "ACC-SINV-2026-00001")),
    ("settings", "admin", "/desk/inspection-settings"), ("workflow", "admin", form("workflow", "Inspection Record Approval")),
    ("delegation", "gm", "/desk/approval-delegation"),
]

only = sys.argv[1:]
shots = [s for s in SHOTS if not only or s[0] in only]
sids = {}
for who in {s[1] for s in shots if U[s[1]]}:
    frappe.utils.set_request(path="/")
    frappe.local.cookie_manager = CookieManager()
    frappe.local.login_manager = LoginManager()
    frappe.local.login_manager.login_as(U[who])
    sids[who] = frappe.session.sid
    frappe.db.commit()

with sync_playwright() as p:
    browser = p.chromium.launch(args=[f"--host-resolver-rules=MAP {SITE} 127.0.0.1"])
    contexts = {}
    for name, who, path in shots:
        if who not in contexts:
            ctx = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1)
            if U[who]:
                ctx.add_cookies([{"name": "sid", "value": sids[who], "domain": SITE, "path": "/"}])
            contexts[who] = ctx
        page = contexts[who].new_page()
        try:
            page.goto(BASE + path, wait_until="load", timeout=45000)
            try:
                page.wait_for_load_state("networkidle", timeout=8000)
            except Exception:
                pass
            page.wait_for_timeout(9000 if "sales_analysis" == name else 2500)
            for _ in range(2):  # close login prompts without answering them
                if page.locator(".modal.show").count():
                    page.keyboard.press("Escape")
                    page.wait_for_timeout(600)
            page.screenshot(path=f"{OUT}/{name}.png")
            print("ok", name, page.url.replace(BASE, "")[:90])
        except Exception as e:
            print("FAIL", name, str(e).splitlines()[0])
        page.close()
    browser.close()
