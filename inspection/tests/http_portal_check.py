"""End-to-end check of the client portal through the real web server, as a browser would do it.

Not a unit test (it needs `bench serve` running and the data of doc_builder.live_cycle). Run:

    ../env/bin/python ../apps/inspection/inspection/tests/http_portal_check.py http://127.0.0.1:8005 inspection.erpnext.cloud

Every check prints PASS or FAIL; the exit code is the number of failures.
"""

import re
import sys

import requests

PASSWORD = "Demo@2026!"
CLIENT_A = "procurement@alnoor-cement.example"
CLIENT_B = "maintenance@gulfcoast-steel.example"


def main(base, host):
	failures = 0

	def check(label, ok, detail=""):
		nonlocal failures
		failures += not ok
		print(f"{'PASS' if ok else 'FAIL'}  {label}{(' — ' + detail) if detail else ''}")

	def session(user):
		s = requests.Session()
		s.headers["Host"] = host
		r = s.post(f"{base}/api/method/login", data={"usr": user, "pwd": PASSWORD})
		check(f"{user} signs in", r.ok, r.json().get("message", "") if r.ok else r.text[:120])
		return s

	anon = requests.Session()
	anon.headers["Host"] = host
	r = anon.get(f"{base}/client", allow_redirects=False)
	check("a visitor is sent to the login page", r.status_code in (301, 302, 303) and "login" in r.headers.get("Location", ""),
		  f"{r.status_code} {r.headers.get('Location', '')}")

	a, b = session(CLIENT_A), session(CLIENT_B)
	page = a.get(f"{base}/client").text
	mine = sorted(set(re.findall(r"(?:CERT|RPT)-\d{4}-\d{5}", page)))
	check("Al Noor sees its certificates on /client", "Al Noor Cement Company" in page and len(mine) >= 3, ", ".join(mine))
	theirs = sorted(set(re.findall(r"(?:CERT|RPT)-\d{4}-\d{5}", b.get(f"{base}/client").text)))
	check("Gulf Coast sees only its own", bool(theirs) and not set(theirs) & set(mine), ", ".join(theirs))
	check("the 1-month certificate is flagged (amber: within 60 days)", 'class="amber"' in page or 'class="red"' in page)

	r = a.get(f"{base}/api/method/inspection.portal.download_certificate", params={"name": mine[0]})
	check("download one certificate as PDF", r.ok and r.content[:4] == b"%PDF", f"{len(r.content):,} bytes")
	r = a.get(f"{base}/api/method/inspection.portal.download_certificates", params={"names": ",".join(mine)})
	check("download the selected certificates as one PDF", r.ok and r.content[:4] == b"%PDF", f"{len(r.content):,} bytes")
	r = a.get(f"{base}/api/method/inspection.portal.export_certificates")
	check("download the list as Excel", r.ok and r.content[:2] == b"PK", f"{len(r.content):,} bytes")
	r = a.get(f"{base}/api/method/inspection.portal.download_certificate", params={"name": theirs[0]})
	check("another client's certificate is refused", r.status_code == 403, f"HTTP {r.status_code}")
	r = a.get(f"{base}/api/resource/Inspection Certificate/{theirs[0]}")
	check("…also through the desk REST API", r.status_code in (403, 404), f"HTTP {r.status_code}")
	r = a.get(f"{base}/app/inspection-certificate", allow_redirects=False)
	check("a client cannot open the desk", r.status_code != 200 or "inspection-certificate" not in r.url, f"HTTP {r.status_code}")

	for tab in ("equipment", "requests", "reports", "documents", "new"):
		r = a.get(f"{base}/client", params={"tab": tab})
		check(f"tab {tab} opens", r.ok and "Al Noor" in r.text, f"HTTP {r.status_code}")
	r = a.get(f"{base}/api/method/inspection.portal.export_report", params={"kind": "followup"})
	check("project follow-up as Excel", r.ok and r.content[:2] == b"PK")
	docs = re.findall(r"download_document\?name=(DOC-\d+)", a.get(f"{base}/client", params={"tab": "documents"}).text)
	r = a.get(f"{base}/api/method/inspection.portal.download_document", params={"name": docs[0]}) if docs else None
	check("download from the documents library", bool(r is not None and r.ok and r.content[:4] == b"%PDF"), ", ".join(docs))

	new_tab = a.get(f"{base}/client", params={"tab": "new"}).text
	token = re.search(r'"X-Frappe-CSRF-Token": "([^"]+)"', new_tab)
	equipment = re.search(r'<option value="(CEQ-\d+)">EOT-01', new_tab)
	r = a.post(f"{base}/api/method/inspection.portal.submit_request",
			   data={"kind": "New Inspection", "items": f'[{{"client_equipment": "{equipment.group(1)}"}}]',
					 "notes": "Sent by the HTTP check"},
			   headers={"X-Frappe-CSRF-Token": token.group(1), "Accept": "application/json"})
	request = r.json().get("message") if r.ok else None
	check("send a request from the portal form", bool(request), request or r.text[:200])
	r = a.post(f"{base}/api/method/inspection.portal.submit_request",
			   data={"kind": "New Inspection", "items": '[{"equipment_type": "EOT"}]'}, headers={"Accept": "application/json"})
	check("…and without the CSRF token it is refused", r.status_code in (400, 403), f"HTTP {r.status_code}")
	check("the request appears under Requests", bool(request) and request in a.get(f"{base}/client", params={"tab": "requests"}).text)

	cert = mine[0]
	r = anon.get(f"{base}/verify-certificate", params={"certificate": cert, "serial": "wrong"})
	check("verify: wrong serial matches nothing", "No certificate matches" in r.text)
	row = next(tr for tr in page.split("<tr") if f"<b>{cert}</b>" in tr)
	serial = re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)[4].strip()  # checkbox, document, status, equipment, serial
	r = anon.get(f"{base}/verify-certificate", params={"certificate": cert, "serial": serial})
	check("verify: number + serial shows the status", cert in r.text and "Valid Until" in r.text and "Al Noor" not in r.text,
		  serial)
	return failures


if __name__ == "__main__":
	sys.exit(main(*(sys.argv[1:3] if len(sys.argv) > 2 else ("http://127.0.0.1:8005", "inspection.erpnext.cloud"))))
