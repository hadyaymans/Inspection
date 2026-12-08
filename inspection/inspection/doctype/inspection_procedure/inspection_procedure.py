from frappe.model.document import Document

from inspection import masters


class InspectionProcedure(Document):
	def autoname(self):
		masters.set_version(self, "procedure_code")
		self.name = masters.version_name(self, "procedure_code")

	def validate(self):
		masters.set_version(self, "procedure_code")

	def on_submit(self):
		masters.make_current(self, "procedure_code")

	def on_cancel(self):
		masters.drop_current(self)
