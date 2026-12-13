"""Working-hour arithmetic for the final-report deadline (BR-P2: 48 working hours from job completion)."""

from datetime import datetime, timedelta

import frappe
from frappe.utils import cint, get_datetime, get_time, getdate


def _calendar():
	settings = frappe.get_cached_doc("Inspection Settings")
	holiday_list = settings.holiday_list
	if not holiday_list:
		company = frappe.defaults.get_global_default("company")
		holiday_list = company and frappe.get_cached_value("Company", company, "default_holiday_list")
	holidays = set()
	if holiday_list:
		holidays = {getdate(d) for d in frappe.get_all("Holiday", {"parent": holiday_list}, pluck="holiday_date")}
	start = get_time(settings.work_start_time or "08:00:00")
	end = get_time(settings.work_end_time or "17:00:00")
	if end <= start:
		frappe.throw(frappe._("Inspection Settings: the working day must end after it starts."))
	return holidays, start, end


def add_working_hours(start, hours, calendar=None):
	"""The moment `hours` working hours after `start`, skipping nights and holidays."""
	holidays, day_start, day_end = calendar or _calendar()
	moment = get_datetime(start)
	remaining = timedelta(hours=cint(hours) if float(hours).is_integer() else float(hours))
	for _i in range(3660):  # ten years of days: a holiday list that blocks everything is a setup error
		opens = datetime.combine(moment.date(), day_start)
		closes = datetime.combine(moment.date(), day_end)
		if moment.date() not in holidays and moment < closes:
			moment = max(moment, opens)
			if moment + remaining <= closes:
				return moment + remaining
			remaining -= closes - moment
		moment = datetime.combine(moment.date() + timedelta(days=1), day_start)
	frappe.throw(frappe._("The working calendar has no working days."))


def working_hours_between(start, end, calendar=None):
	"""Hours worked between two moments. Within one day it is the time itself (site work can run late); across
	days it is the working day from the start, full working days between (holidays skipped), and the last
	morning up to the end."""
	start, end = get_datetime(start), get_datetime(end)
	if end <= start:
		return 0.0
	if start.date() == end.date():
		return (end - start).total_seconds() / 3600
	holidays, day_start, day_end = calendar or _calendar()
	total = timedelta()
	day = start.date()
	while day <= end.date():
		if day not in holidays:
			opens = datetime.combine(day, day_start) if day != start.date() else start
			closes = datetime.combine(day, day_end) if day != end.date() else end
			if closes > opens:
				total += closes - opens
		day += timedelta(days=1)
	return total.total_seconds() / 3600
