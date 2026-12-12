"""A document published to clients on the portal: for one client, or for all when Customer is empty.

The file is kept private: the portal serves it only after checking who is asking.
"""

import frappe
from frappe.model.document import Document


class ClientDocument(Document):
	def validate(self):
		if self.file and self.file.startswith("/files/"):
			name = frappe.db.get_value("File", {"file_url": self.file}, "name")
			if name:
				file = frappe.get_doc("File", name)
				file.is_private = 1
				file.save(ignore_permissions=True)
				self.file = file.file_url


def visible_to(customer):
	"""Published documents a client may see: their own and those shared with every client."""
	return frappe.get_all(
		"Client Document",
		filters={"published": 1},
		or_filters=[["customer", "=", customer], ["customer", "is", "not set"]],
		fields=["name", "title", "category", "document_date", "valid_until", "description", "file", "customer"],
		order_by="category asc, document_date desc",
	)
