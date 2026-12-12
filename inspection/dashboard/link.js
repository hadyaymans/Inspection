// Opens the Inspection Dashboard workspace in the same tab (a URL shortcut would open a new tab).
const link = root_element.querySelector(".idash-link");
link.querySelector(".idash-link-title").textContent = __("Dashboard");
link.querySelector(".idash-link-sub").textContent = __("Your numbers, charts and the work waiting for you");
link.addEventListener("click", (e) => {
	e.preventDefault();
	frappe.set_route("Workspaces", "Inspection Dashboard");
});
