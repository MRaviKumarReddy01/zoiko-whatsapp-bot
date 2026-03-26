"""
All Zoiko Mobile tools — schema for Claude + execution engine.
Ported from the JavaScript web chatbot's executeTool() function.
"""

import time

# ══════════════════════════════════════════════════════════════════════════════
#  DATA
# ══════════════════════════════════════════════════════════════════════════════
PLANS = {
    "zoiko flex": {
        "name": "Zoiko Flex", "type": "prepaid", "price": 15,
        "data": "4GB", "hotspot": "1GB", "talk": "1,500 min", "texts": "10,000",
        "countries": "70+", "esim": True, "link": "https://zoikomobile.com/all-plans",
        "perks": ["No credit check", "No hidden fees", "Free Wi-Fi Calling",
                  "Canada & Mexico roaming", "eSIM instant activation"]
    },
    "zoiko core": {
        "name": "Zoiko Core", "type": "both", "price": 25, "price_post": 30,
        "data": "5GB", "hotspot": "Included", "talk": "2,000 min", "texts": "20,000",
        "countries": "100+", "esim": True, "link": "https://zoikomobile.com/all-plans",
        "perks": ["No credit check", "No hidden fees", "Priority support",
                  "Free Wi-Fi Calling", "Canada & Mexico roaming"]
    },
    "zoiko max": {
        "name": "Zoiko Max", "type": "both", "price": 40, "price_post": 45,
        "data": "20GB", "hotspot": "Included", "talk": "Unlimited", "texts": "Unlimited",
        "countries": "150+", "esim": True, "link": "https://zoikomobile.com/all-plans",
        "perks": ["No credit check", "T-Mobile 5G", "Free Wi-Fi Calling",
                  "Canada & Mexico roaming", "Speeds may reduce after 20GB"]
    },
    "zoiko infinity": {
        "name": "Zoiko Infinity", "type": "postpaid", "price": 55,
        "data": "Truly Unlimited (ZERO throttle)", "hotspot": "Included",
        "talk": "Unlimited", "texts": "Unlimited", "countries": "150+",
        "esim": True, "link": "https://zoikomobile.com/all-plans",
        "perks": ["ZERO throttling ever", "VIP priority support", "Device financing",
                  "Free Wi-Fi Calling", "Canada & Mexico roaming"]
    },
    "zoiko supreme unlimited": {
        "name": "Zoiko Supreme Unlimited", "type": "postpaid", "price": 65,
        "data": "35GB priority + truly unlimited", "hotspot": "20GB",
        "talk": "3,000 min", "texts": "35,000", "countries": "200+",
        "esim": True, "link": "https://zoikomobile.com/all-plans",
        "perks": ["35GB priority data", "20GB hotspot", "VIP support",
                  "Device financing", "200+ countries"]
    },
    "byod starter": {
        "name": "BYOD Starter", "type": "prepaid", "price": 15,
        "data": "4GB", "hotspot": "1GB", "talk": "Unlimited", "texts": "Unlimited",
        "countries": "70+", "esim": True, "link": "https://zoikomobile.com/byod-plans/",
        "perks": ["Bring your own phone", "Keep your number free",
                  "Check IMEI at zoikomobile.com/byod-plans/", "Instant activation"]
    },
    "zoiko lite": {
        "name": "Zoiko Lite", "type": "postpaid", "price": 20,
        "data": "Basic", "hotspot": "Included", "talk": "Unlimited", "texts": "Unlimited",
        "countries": "50+", "esim": True, "link": "https://zoikomobile.com/all-plans",
        "perks": ["Light use plan", "No credit check", "International calling",
                  "Great for backup lines"]
    },
    "zoiko business": {
        "name": "Zoiko Business", "type": "postpaid", "price": 35,
        "data": "Unlimited 5G", "hotspot": "Included", "talk": "Unlimited",
        "texts": "Unlimited", "countries": "100+", "esim": True,
        "link": "https://zoikomobile.com/business-deals",
        "perks": ["Unlimited 5G data", "Dedicated business support",
                  "Multi-line management", "Device financing",
                  "No credit check", "Priority network access"]
    }
}

OFFICES = [
    {"city": "Austin",      "state": "TX", "address": "5900 Balcones Drive, #24685", "zip": "78731", "phone": "800-988-8116"},
    {"city": "Washington",  "state": "DC", "address": "1717 N Street NW, Suite 1",   "zip": "20036", "phone": "800-988-8116"},
    {"city": "Sacramento",  "state": "CA", "address": "1401 21st Street, Suite R",   "zip": "95811", "phone": "800-988-8116"},
    {"city": "Springfield", "state": "IL", "address": "2501 Chatham Rd, Suite R",    "zip": "62704", "phone": "847-728-6872"},
    {"city": "Dover",       "state": "DE", "address": "8 The Green, Suite A",        "zip": "19901", "phone": "302-899-7312"},
    {"city": "Orlando",     "state": "FL", "address": "12386 State Road 535, #302",  "zip": "32836", "phone": "800-988-8116"},
]


# ══════════════════════════════════════════════════════════════════════════════
#  TOOLS SCHEMA (sent to Claude)
# ══════════════════════════════════════════════════════════════════════════════
TOOLS_DEFINITION = [
    {
        "name": "get_plan_details",
        "description": "Fetch detailed pricing and features for a specific Zoiko plan. ALWAYS use this — never guess prices or plan names.",
        "input_schema": {
            "type": "object",
            "properties": {
                "plan_name": {"type": "string", "description": "e.g. 'Zoiko Flex', 'Zoiko Core', 'Zoiko Max', 'Zoiko Infinity', 'Zoiko Supreme Unlimited', 'BYOD Starter', 'Zoiko Business'"}
            },
            "required": ["plan_name"]
        }
    },
    {
        "name": "check_device_compatibility",
        "description": "Check if a customer's phone is compatible with Zoiko. Use when they mention a device model or ask about BYOD.",
        "input_schema": {
            "type": "object",
            "properties": {
                "device": {"type": "string", "description": "e.g. 'iPhone 15 Pro', 'Samsung Galaxy S24'"}
            },
            "required": ["device"]
        }
    },
    {
        "name": "calculate_family_savings",
        "description": "Calculate savings on a family plan. Use when customer mentions number of lines or current bill amount.",
        "input_schema": {
            "type": "object",
            "properties": {
                "num_lines":             {"type": "number"},
                "current_monthly_bill":  {"type": "number"},
                "preferred_plan":        {"type": "string"}
            },
            "required": ["num_lines"]
        }
    },
    {
        "name": "find_nearest_office",
        "description": "Find the nearest Zoiko office. Use when customer asks about store locations or in-person support.",
        "input_schema": {
            "type": "object",
            "properties": {
                "location": {"type": "string", "description": "City or state"}
            },
            "required": ["location"]
        }
    },
    {
        "name": "get_active_promotions",
        "description": "Get all current Zoiko deals and promotions. Use when customer asks about deals, discounts, or offers.",
        "input_schema": {
            "type": "object",
            "properties": {}
        }
    },
    {
        "name": "create_callback_request",
        "description": "Create a support callback ticket. Use when customer wants to speak with a live agent. Always collect name, phone number, and issue description first.",
        "input_schema": {
            "type": "object",
            "properties": {
                "name":     {"type": "string"},
                "phone":    {"type": "string"},
                "issue":    {"type": "string"},
                "priority": {"type": "string", "enum": ["normal", "urgent"]}
            },
            "required": ["name", "phone", "issue"]
        }
    },
    {
        "name": "check_coverage",
        "description": "Check network coverage for a specific location.",
        "input_schema": {
            "type": "object",
            "properties": {
                "location": {"type": "string"}
            },
            "required": ["location"]
        }
    },
    {
        "name": "compare_plans",
        "description": "Compare two Zoiko plans side by side.",
        "input_schema": {
            "type": "object",
            "properties": {
                "plan_a": {"type": "string"},
                "plan_b": {"type": "string"}
            },
            "required": ["plan_a", "plan_b"]
        }
    },
    {
        "name": "handle_billing_issue",
        "description": "Handle billing issues: invoice requests, overcharge disputes, payment problems.",
        "input_schema": {
            "type": "object",
            "properties": {
                "issue_type": {
                    "type": "string",
                    "enum": ["invoice", "overcharge", "payment", "general"]
                }
            },
            "required": ["issue_type"]
        }
    },
    {
        "name": "handle_account_management",
        "description": "Handle account actions: email/password changes, cancellations, plan changes.",
        "input_schema": {
            "type": "object",
            "properties": {
                "action_type": {
                    "type": "string",
                    "enum": ["change_email", "change_password", "forgot_password",
                             "cancel", "change_plan", "update_info", "general"]
                }
            },
            "required": ["action_type"]
        }
    }
]


# ══════════════════════════════════════════════════════════════════════════════
#  EXECUTION ENGINE
# ══════════════════════════════════════════════════════════════════════════════
def _find_plan(name: str):
    key = (name or "").lower().strip()
    if key in PLANS:
        return PLANS[key]
    last = key.split()[-1] if key.split() else key
    for k in PLANS:
        if last in k or k.split()[-1] in key:
            return PLANS[k]
    return None


def execute_tool(name: str, inp: dict) -> dict:

    if name == "get_plan_details":
        plan = _find_plan(inp.get("plan_name", ""))
        if not plan:
            return {
                "success": False,
                "error": "Plan not found. Check https://zoikomobile.com/all-plans",
                "available": [p["name"] for p in PLANS.values()],
                "link": "https://zoikomobile.com/all-plans"
            }
        return {"success": True, "plan": plan, "view_online": "https://zoikomobile.com/all-plans"}

    if name == "check_device_compatibility":
        device = (inp.get("device") or "").lower()
        fg = ["iphone 12","iphone 13","iphone 14","iphone 15",
              "s21","s22","s23","s24","pixel 6","pixel 7","pixel 8",
              "oneplus 10","oneplus 11"]
        fe = ["iphone xs","iphone xr","iphone 11","iphone 12",
              "iphone 13","iphone 14","iphone 15",
              "s20","s21","s22","s23","s24",
              "pixel 3a","pixel 4","pixel 5","pixel 6","pixel 7","pixel 8"]
        brands = ["iphone","samsung","galaxy","pixel","oneplus",
                  "motorola","moto","nokia","sony","xiaomi","lg"]
        ok    = any(b in device for b in brands)
        fiveg = any(m in device for m in fg)
        esim  = any(m in device for m in fe)
        return {
            "success": True, "device": inp.get("device"),
            "compatible": ok, "fiveG": fiveg, "esim": esim,
            "network": "T-Mobile 5G + 4G LTE",
            "message": (
                f"{inp.get('device')} works great with Zoiko! "
                f"{'5G supported. ' if fiveg else ''}"
                f"{'eSIM compatible — activate in under 2 minutes!' if esim else ''}"
            ) if ok else "Please make sure your device is unlocked (GSM-compatible).",
            "check_url": "https://zoikomobile.com/byod-plans/",
            "activate_url": "https://zoikomobile.com/how-to-activate-sim/"
        }

    if name == "calculate_family_savings":
        lines = int(inp.get("num_lines") or 2)
        bill  = float(inp.get("current_monthly_bill") or 0)
        base  = 25.0
        disc  = base * 0.80 if lines >= 3 else base
        total = round(disc * lines, 2)
        saved = round(bill - total, 2) if bill > 0 else None
        return {
            "success": True, "lines": lines,
            "zoiko_total": total, "per_line": round(disc, 2),
            "discount_applied": lines >= 3,
            "discount": "20%" if lines >= 3 else "0%",
            "monthly_savings": saved,
            "annual_savings": round(saved * 12) if saved else None,
            "note": (
                f"With {lines} lines you get 20% off — "
                f"${round(base * 0.2 * lines, 2)}/mo savings!"
            ) if lines >= 3 else f"Add {3-lines} more line(s) to unlock the 20% family discount!",
            "signup_url": "https://zoikomobile.com/all-plans",
            "business_url": "https://zoikomobile.com/business-deals"
        }

    if name == "find_nearest_office":
        loc = (inp.get("location") or "").lower()
        found = next(
            (o for o in OFFICES if loc in o["city"].lower() or loc in o["state"].lower()),
            None
        )
        return {
            "success": True,
            "nearest": found or OFFICES[0],
            "all_offices": OFFICES,
            "found_match": found is not None,
            "contact_url": "https://zoikomobile.com/contact-us"
        }

    if name == "get_active_promotions":
        return {
            "success": True,
            "promotions": [
                {"title": "Family Saver",          "desc": "20% OFF with 3+ lines — save up to $25/mo!", "badge": "HOT"},
                {"title": "Free Port-In",           "desc": "Transfer your number from any carrier free.", "badge": "ONGOING"},
                {"title": "Zero Activation Fees",   "desc": "No setup costs on any plan, ever.",           "badge": "ALWAYS"},
                {"title": "First Month 50% Off",    "desc": "New customers get 50% off first month on Core+.", "badge": "LIMITED"},
                {"title": "Free Intl Calling",      "desc": "Call 70–200+ countries free on all plans.",   "badge": "ALL PLANS"},
                {"title": "AutoPay Discount",       "desc": "Save $5/mo extra when you set up AutoPay.",   "badge": "ONGOING"},
            ],
            "view_all": "https://zoikomobile.com/all-plans"
        }

    if name == "create_callback_request":
        ref = f"ZKN-{str(int(time.time()))[-6:]}"
        urgent = inp.get("priority") == "urgent"
        return {
            "success": True,
            "ticket_id": ref,
            "callback_time": "Within 1 hour" if urgent else "Within 24 hours",
            "contact_url": "https://zoikomobile.com/contact-us",
            "customer_service_url": "https://zoikomobile.com/customer-service",
            "message": (
                f"Callback created! Ref: {ref}. "
                f"Our team will call {inp.get('phone')} "
                f"{'within 1 hour' if urgent else 'within 24 hours'}."
            )
        }

    if name == "check_coverage":
        loc = inp.get("location", "your area")
        return {
            "success": True, "location": loc,
            "coverage_5g": True, "coverage_4g": True, "quality": "Excellent",
            "network": "T-Mobile nationwide",
            "note": f"Zoiko has excellent 5G and 4G LTE coverage in {loc} via T-Mobile's network.",
            "coverage_map": "https://zoikomobile.com/coverage"
        }

    if name == "compare_plans":
        a = _find_plan(inp.get("plan_a", ""))
        b = _find_plan(inp.get("plan_b", ""))
        return {
            "success": True,
            "plan_a": a or {"name": inp.get("plan_a"), "error": "not found"},
            "plan_b": b or {"name": inp.get("plan_b"), "error": "not found"},
            "compare_url": "https://zoikomobile.com/all-plans"
        }

    if name == "handle_billing_issue":
        t = inp.get("issue_type", "general")
        steps = {
            "overcharge": [
                "1. Log in at https://zoikomobile.com/login",
                "2. Go to Billing → Transaction History",
                "3. Click 'Dispute this charge' if incorrect",
                "4. Or contact us: https://zoikomobile.com/contact-us"
            ],
            "invoice": [
                "1. Log in at https://zoikomobile.com/login",
                "2. Go to Account → Billing",
                "3. Download your PDF invoice"
            ],
            "payment": [
                "1. Log in at https://zoikomobile.com/login",
                "2. Go to Account → Billing → Payment Methods",
                "3. Update or add a payment method",
                "4. Or call 800-988-8116"
            ]
        }.get(t, [
            "1. Log in at https://zoikomobile.com/login",
            "2. Go to Account → Billing",
            "3. For help: https://zoikomobile.com/contact-us"
        ])
        return {
            "success": True, "issue_type": t,
            "login_url": "https://zoikomobile.com/login",
            "contact_url": "https://zoikomobile.com/contact-us",
            "steps": steps
        }

    if name == "handle_account_management":
        t = inp.get("action_type", "general")
        steps = {
            "change_email": [
                "1. Log in at https://zoikomobile.com/login",
                "2. Go to Account Settings → Personal Information",
                "3. Update your email and save"
            ],
            "forgot_password": [
                "1. Go to https://zoikomobile.com/login",
                "2. Click 'Forgot Password'",
                "3. Enter your email address",
                "4. Check your inbox for the reset link (check spam too!)",
                "5. Follow the link to set a new password"
            ],
            "cancel": [
                "1. Log in at https://zoikomobile.com/login",
                "2. Go to Account → Plan Management",
                "3. Select 'Cancel Plan'",
                "4. Prepaid: cancels at end of billing cycle",
                "5. For help: https://zoikomobile.com/contact-us"
            ]
        }.get(t, [
            "1. Log in at https://zoikomobile.com/login",
            "2. Go to Account Settings",
            "3. Make your changes and save"
        ])
        return {
            "success": True, "action_type": t,
            "login_url": "https://zoikomobile.com/login",
            "contact_url": "https://zoikomobile.com/contact-us",
            "steps": steps
        }

    return {"success": False, "error": f"Unknown tool: {name}"}
