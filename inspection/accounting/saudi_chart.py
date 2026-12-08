"""Saudi chart of accounts for an inspection services company.

ERPNext ships no Saudi chart, so this is a numbered IFRS/SOCPA-style one with VAT 15%,
Zakat, GOSI and end-of-service accounts. Have the company's accountant review it.

Rows: (number, English name, Arabic name, account type). The number gives the tree:
each account sits under the account whose number is its longest prefix.
"""

ROOT_TYPES = {"1": "Asset", "2": "Liability", "3": "Equity", "4": "Income", "5": "Expense"}

ACCOUNTS = [
	("1", "Assets", "الأصول", None),
	("11", "Current Assets", "الأصول المتداولة", None),
	("111", "Cash on Hand", "النقدية", "Cash"),
	("1111", "Main Cash", "الصندوق الرئيسي", "Cash"),
	("1112", "Petty Cash", "العهدة النقدية", "Cash"),
	("112", "Banks", "البنوك", "Bank"),
	("1121", "Bank Account SAR", "الحساب البنكي بالريال", "Bank"),
	("113", "Receivables", "المدينون", None),
	("1131", "Trade Receivables", "العملاء", "Receivable"),
	("1132", "Retention Receivable", "محتجزات لدى العملاء", "Receivable"),
	("1133", "Employee Advances", "سلف الموظفين", "Payable"),
	("114", "Prepayments and Deposits", "المصروفات المقدمة والتأمينات", None),
	("1141", "Prepaid Rent", "إيجار مدفوع مقدماً", None),
	("1142", "Prepaid Insurance", "تأمين مدفوع مقدماً", None),
	("1143", "Prepaid Government Fees", "رسوم حكومية مدفوعة مقدماً", None),
	("1144", "Security Deposits", "تأمينات مستردة", None),
	("1145", "Advances to Suppliers", "دفعات مقدمة للموردين", None),
	("115", "Tax Assets", "أصول ضريبية", None),
	("1151", "VAT Input 15%", "ضريبة القيمة المضافة - المدخلات 15%", "Tax"),
	("116", "Inventory", "المخزون", "Stock"),
	("1161", "Consumables Inventory", "مخزون المستهلكات", "Stock"),
	("117", "Opening Balances", "الأرصدة الافتتاحية", None),
	("1171", "Temporary Opening", "حساب افتتاحي مؤقت", "Temporary"),
	("12", "Non-current Assets", "الأصول غير المتداولة", None),
	("121", "Property and Equipment", "الممتلكات والمعدات", None),
	("1211", "Inspection and Test Equipment", "معدات الفحص والاختبار", "Fixed Asset"),
	("1212", "Vehicles", "السيارات", "Fixed Asset"),
	("1213", "Computers", "أجهزة الحاسب", "Fixed Asset"),
	("1214", "Furniture and Fixtures", "الأثاث والتجهيزات", "Fixed Asset"),
	("1215", "Office Equipment", "المعدات المكتبية", "Fixed Asset"),
	("1219", "Capital Work in Progress", "مشروعات تحت التنفيذ", "Capital Work in Progress"),
	("122", "Accumulated Depreciation", "مجمع الإهلاك", "Accumulated Depreciation"),
	("1221", "Accumulated Depreciation - Equipment", "مجمع إهلاك المعدات", "Accumulated Depreciation"),
	("123", "Intangible Assets", "الأصول غير الملموسة", None),
	("1231", "Software and Licences", "البرامج والتراخيص", None),
	("2", "Liabilities", "الالتزامات", None),
	("21", "Current Liabilities", "الالتزامات المتداولة", None),
	("211", "Payables", "الدائنون", None),
	("2111", "Trade Payables", "الموردون", "Payable"),
	("2112", "Subcontractor Payables", "مقاولو الباطن", "Payable"),
	("212", "Accruals", "المستحقات", None),
	("2121", "Salaries Payable", "رواتب مستحقة", None),
	("2122", "Accrued Expenses", "مصروفات مستحقة", None),
	("2123", "GOSI Payable", "التأمينات الاجتماعية المستحقة", None),
	("2124", "Leave Provision", "مخصص الإجازات", None),
	("2125", "Air Ticket Provision", "مخصص تذاكر السفر", None),
	("213", "Taxes and Zakat", "الضرائب والزكاة", None),
	("2131", "VAT Output 15%", "ضريبة القيمة المضافة - المخرجات 15%", "Tax"),
	("2132", "Withholding Tax Payable", "ضريبة الاستقطاع المستحقة", "Tax"),
	("2133", "Zakat Payable", "الزكاة المستحقة", None),
	("2134", "Income Tax Payable", "ضريبة الدخل المستحقة", None),
	("214", "Other Current Liabilities", "التزامات متداولة أخرى", None),
	("2141", "Advances from Customers", "دفعات مقدمة من العملاء", None),
	("2142", "Stock Received But Not Billed", "مخزون مستلم غير مفوتر", "Stock Received But Not Billed"),
	("2143", "Asset Received But Not Billed", "أصول مستلمة غير مفوترة", "Asset Received But Not Billed"),
	("2144", "Service Received But Not Billed", "خدمات مستلمة غير مفوترة", "Service Received But Not Billed"),
	("22", "Non-current Liabilities", "الالتزامات غير المتداولة", None),
	("2201", "End of Service Benefits Provision", "مخصص مكافأة نهاية الخدمة", None),
	("2202", "Long-term Loans", "قروض طويلة الأجل", None),
	("3", "Equity", "حقوق الملكية", None),
	("3101", "Share Capital", "رأس المال", "Equity"),
	("3201", "Statutory Reserve", "الاحتياطي النظامي", "Equity"),
	("3301", "Retained Earnings", "الأرباح المبقاة", "Equity"),
	("3401", "Owner Current Account", "جاري الشركاء", "Equity"),
	("4", "Income", "الإيرادات", None),
	("41", "Operating Revenue", "إيرادات النشاط", None),
	("4101", "Inspection Services Revenue", "إيرادات خدمات الفحص", "Income Account"),
	("4102", "Certification Revenue", "إيرادات الشهادات", "Income Account"),
	("4103", "Training Revenue", "إيرادات التدريب", "Income Account"),
	("4104", "Subcontracted Services Revenue", "إيرادات خدمات مقاولي الباطن", "Income Account"),
	("42", "Other Income", "إيرادات أخرى", None),
	("4201", "Miscellaneous Income", "إيرادات متنوعة", None),
	("4202", "Gain or Loss on Asset Disposal", "أرباح وخسائر استبعاد الأصول", None),
	("4203", "Exchange Gain or Loss", "فروق العملة", None),
	("5", "Expenses", "المصروفات", None),
	("51", "Cost of Services", "تكلفة الخدمات", None),
	("5101", "Direct Service Costs", "التكاليف المباشرة للخدمات", "Cost of Goods Sold"),
	("5102", "Inspector Salaries and Allowances", "رواتب وبدلات المفتشين", None),
	("5103", "Subcontractor Costs", "تكاليف مقاولي الباطن", None),
	("5104", "Calibration and Equipment Maintenance", "معايرة وصيانة المعدات", None),
	("5105", "Travel and Site Expenses", "مصاريف السفر والمواقع", None),
	("5106", "Consumables", "المستهلكات", None),
	("5107", "Accreditation Fees", "رسوم الاعتماد", None),
	("52", "General and Administrative", "المصروفات العمومية والإدارية", None),
	("5201", "Salaries", "الرواتب", None),
	("5202", "Housing Allowance", "بدل السكن", None),
	("5203", "Transport Allowance", "بدل النقل", None),
	("5204", "GOSI Expense", "مصروف التأمينات الاجتماعية", None),
	("5205", "End of Service Expense", "مصروف نهاية الخدمة", None),
	("5206", "Government Fees and Work Permits", "الرسوم الحكومية ورخص العمل", None),
	("5207", "Medical Insurance", "التأمين الطبي", None),
	("5208", "Rent", "الإيجار", None),
	("5209", "Utilities", "الكهرباء والمياه", None),
	("5210", "Telephone and Internet", "الاتصالات والإنترنت", None),
	("5211", "Office Supplies", "الأدوات المكتبية", None),
	("5212", "Professional Fees", "أتعاب مهنية", None),
	("5213", "Marketing", "التسويق", None),
	("5214", "Training Expense", "مصروف التدريب", None),
	("5215", "Bank Charges", "عمولات بنكية", None),
	("5216", "Depreciation", "مصروف الإهلاك", "Depreciation"),
	("5217", "Miscellaneous Expenses", "مصروفات متنوعة", None),
	# HRMS looks this one up by name and would otherwise create an unnumbered copy.
	("5218", "Expense Claims", "مطالبات المصروفات", "Expense Account"),
	("53", "Other Expenses", "مصروفات أخرى", None),
	("5301", "Zakat Expense", "مصروف الزكاة", None),
	("5302", "Income Tax Expense", "مصروف ضريبة الدخل", "Tax"),
	("5303", "Round Off", "فروق التقريب", "Round Off"),
	("5304", "Write Off", "ديون معدومة", None),
	("5305", "Stock Adjustment", "تسويات المخزون", "Stock Adjustment"),
]

# Company default-account field -> account number
COMPANY_DEFAULTS = {
	"default_cash_account": "1111",
	"default_bank_account": "1121",
	"default_receivable_account": "1131",
	"default_payable_account": "2111",
	"default_income_account": "4101",
	"default_expense_account": "5101",
	"round_off_account": "5303",
	"write_off_account": "5304",
	"exchange_gain_loss_account": "4203",
	"disposal_account": "4202",
	"accumulated_depreciation_account": "1221",
	"depreciation_expense_account": "5216",
	"capital_work_in_progress_account": "1219",
	"asset_received_but_not_billed": "2143",
	"stock_received_but_not_billed": "2142",
	"stock_adjustment_account": "5305",
	"default_inventory_account": "1161",
	# HRMS
	"default_employee_advance_account": "1133",
	"default_payroll_payable_account": "2121",
}

# HRMS expense claim type -> account number; any other type goes to the fallback.
EXPENSE_CLAIM_ACCOUNTS = {"Travel": "5105", "Food": "5105", "Medical": "5207", "Calls": "5210"}
EXPENSE_CLAIM_FALLBACK = "5217"


def build_tree(currency="SAR"):
	"""The nested dict ERPNext's create_charts() expects."""
	tree, nodes = {}, {}
	numbers = {row[0] for row in ACCOUNTS}
	for number, name, _name_ar, account_type in ACCOUNTS:
		node = {"account_number": number, "account_currency": currency}
		if account_type:
			node["account_type"] = account_type
		parent = next((number[:i] for i in range(len(number) - 1, 0, -1) if number[:i] in numbers), None)
		if parent:
			nodes[parent][name] = node
		else:
			node["root_type"] = ROOT_TYPES[number]
			tree[name] = node
		nodes[number] = node
	return tree
