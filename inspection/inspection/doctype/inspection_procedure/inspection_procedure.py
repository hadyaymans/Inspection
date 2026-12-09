from frappe.model.document import Document

from inspection import versioning


class InspectionProcedure(Document):
	def autoname(self):
		versioning.set_version(self, "procedure_code")
		self.name = versioning.version_name(self, "procedure_code")

	def validate(self):
		versioning.set_version(self, "procedure_code")

	def on_submit(self):
		versioning.make_current(self, "procedure_code")

	def on_cancel(self):
		versioning.drop_current(self)
