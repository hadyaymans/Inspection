"""An incoming calibration certificate, reviewed by the Technical Manager before it is accepted.

Submit = the review is done. Accepted: the equipment takes the new calibration dates. Rejected: nothing
changes on the equipment, so it stays unusable once its old calibration runs out.
"""

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate, now_datetime

from inspection.doctype_triggers.buying.supplier.supplier import is_approved


class CalibrationRecord(Document):
	def validate(self):
		if getdate(self.expiry_date) <= getdate(self.calibration_date):
			frappe.throw(_("Calibration expiry must be after the calibration date."))
		if not is_approved(self.calibration_body):
			frappe.throw(
				_("{0} is not an approved calibration body. Evaluate and approve the supplier first.").format(
					self.calibration_body
				)
			)

	def before_submit(self):
		if not self.review_result:
			frappe.throw(_("Record the review result (Accepted or Rejected) before submitting."))
		if self.review_result == "Accepted":
			missing = [
				label
				for label, ok in (
					(_("the certificate file"), self.certificate_file),
					(_("results within tolerance"), self.results_within_tolerance),
					(_("traceability"), self.traceable),
				)
				if not ok
			]
			if missing:
				frappe.throw(_("A certificate can only be accepted with {0}.").format(", ".join(missing)))
		elif not self.review_notes:
			frappe.throw(_("Write why the certificate is rejected."))
		self.reviewed_by = frappe.session.user
		self.reviewed_on = now_datetime()

	def on_submit(self):
		if self.review_result != "Accepted":
			return
		from inspection.doctype_triggers.assets.asset.asset import set_calibration_status

		asset = frappe.get_doc("Asset", self.asset)
		asset.update(
			{
				"requires_calibration": 1,
				"calibration_body": self.calibration_body,
				"calibration_certificate_no": self.certificate_no,
				"calibration_date": self.calibration_date,
				"calibration_expiry": self.expiry_date,
			}
		)
		set_calibration_status(asset)
		frappe.db.set_value(
			"Asset",
			self.asset,
			{
				k: asset.get(k)
				for k in (
					"requires_calibration",
					"calibration_body",
					"calibration_certificate_no",
					"calibration_date",
					"calibration_expiry",
					"calibration_status",
				)
			},
		)
