"""User: keep the signature image on a transparent background so it prints cleanly."""

import io

import frappe
from PIL import Image

WHITE_LEVEL = 225  # pixels lighter than this on every channel count as paper


def clear_signature_background(doc, method=None):
	if not doc.signature_image or not doc.has_value_changed("signature_image"):
		return
	if doc.signature_image.endswith("-transparent.png"):
		return
	file = frappe.get_doc("File", {"file_url": doc.signature_image})
	try:
		png = make_transparent(file.get_content())
	except Exception:
		return  # not an image Pillow can read: leave it as uploaded

	saved = frappe.get_doc({
		"doctype": "File",
		"file_name": f"{frappe.scrub(doc.name)}-signature-transparent.png",
		"content": png,
		"attached_to_doctype": "User",
		"attached_to_name": doc.name,
		"attached_to_field": "signature_image",
		"is_private": file.is_private,
	}).insert(ignore_permissions=True)
	doc.signature_image = saved.file_url


def make_transparent(content):
	"""Return PNG bytes with the paper-white background clear and the empty margins trimmed."""
	img = Image.open(io.BytesIO(content)).convert("RGBA")
	img.putdata([
		(r, g, b, 0) if min(r, g, b) > WHITE_LEVEL else (r, g, b, a)
		for r, g, b, a in img.getdata()
	])
	if box := img.getbbox():
		img = img.crop(box)
	out = io.BytesIO()
	img.save(out, "PNG")
	return out.getvalue()


def set_home_workspace(doc, method=None):
	"""Staff with an inspection role land on the Inspection workspace (its dashboard), unless they chose a page."""
	if doc.user_type != "System User" or doc.default_workspace or doc.name in ("Administrator", "Guest"):
		return
	from inspection.dashboard_page import set_home_workspace as apply

	apply(doc.name)
