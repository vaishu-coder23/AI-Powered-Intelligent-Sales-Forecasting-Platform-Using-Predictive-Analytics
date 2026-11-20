from typing import Any

INDUSTRY_HINTS = {
    "technology": "automation, scalability, integration, and security",
    "healthcare": "workflow efficiency, privacy, and reliable operations",
    "finance": "risk control, compliance, reporting, and efficiency",
    "retail": "customer experience, inventory visibility, and sales growth",
    "manufacturing": "operational efficiency, downtime reduction, and process visibility",
    "education": "student engagement, administrative efficiency, and reporting",
}

def company_analysis(lead: dict[str, Any]) -> dict[str, Any]:
    industry = (lead.get("industry") or "Unknown").strip().lower()
    needs = next((hint for key, hint in INDUSTRY_HINTS.items() if key in industry),
                 "process efficiency, visibility, and measurable business outcomes")
    opportunities = []
    if float(lead.get("engagement_score") or 0) >= 60 or int(lead.get("email_clicks") or 0) > 0:
        opportunities.append("Engagement is promising; follow up with a specific use case.")
    if lead.get("budget_confirmed"):
        opportunities.append("Discuss scope, decision criteria, and implementation timeline.")
    if lead.get("need_identified"):
        opportunities.append("Connect product value directly to the stated business need.")
    if not opportunities:
        opportunities.append("Ask discovery questions about the problem, urgency, budget, and buying process.")
    return {
        "company_name": lead.get("company_name", "Unknown"),
        "industry": lead.get("industry", "Unknown"),
        "company_summary": f"{lead.get('company_name', 'The company')} is recorded as an organisation in the {lead.get('industry', 'Unknown')} industry.",
        "potential_needs": needs,
        "opportunities": opportunities,
        "source_note": "Insights are inferred from user-supplied lead fields; company facts have not been independently verified."
    }

def score_lead(lead: dict[str, Any]) -> dict[str, Any]:
    points, factors = 0, []
    rules = [
        (float(lead.get("engagement_score") or 0) >= 70, 25, "High engagement"),
        (int(lead.get("email_clicks") or 0) > 0, 10, "Clicked an outreach email"),
        (int(lead.get("email_opens") or 0) >= 2, 5, "Opened emails more than once"),
        (int(lead.get("website_visits") or 0) >= 3, 10, "Repeated website visits"),
        (bool(lead.get("budget_confirmed")), 15, "Budget confirmed"),
        (bool(lead.get("need_identified")), 15, "Business need identified"),
        (bool(lead.get("decision_maker")), 10, "Decision-maker identified"),
        (int(lead.get("company_size") or 0) >= 100, 5, "Company size may support a larger engagement"),
        ((lead.get("industry") or "Unknown").lower() not in ("unknown", "", "other"), 5, "Industry information available"),
    ]
    for condition, weight, label in rules:
        if condition:
            points += weight
            factors.append({"factor": label, "points": weight})
    score = min(points, 100)
    tier = "High" if score >= 70 else "Medium" if score >= 40 else "Low"
    recommendations = {
        "High": "Prioritise a personalised follow-up and propose a discovery call.",
        "Medium": "Share a relevant case study and ask one qualifying question.",
        "Low": "Gather missing information and use a low-pressure nurture message.",
    }
    return {"lead_score": score, "qualification_tier": tier, "conversion_probability": None,
            "probability_note": "A real conversion probability requires historical leads with known outcomes and a validated predictive model.",
            "scoring_method": "Explainable rule-based baseline; not a trained machine-learning model.",
            "factors": factors, "recommendation": recommendations[tier]}

def generate_outreach(lead: dict[str, Any], tone: str = "professional", goal: str = "schedule a short discovery call") -> dict[str, str]:
    name = lead.get("contact_name") or "there"
    company = lead.get("company_name") or "your company"
    industry = lead.get("industry") or "your industry"
    openings = {
        "professional": f"I am reaching out to learn more about the current priorities at {company}.",
        "friendly": f"I came across {company} and wanted to introduce myself.",
        "concise": f"I am contacting you about potential ways to support {company}.",
    }
    body = (f"Hi {name},\n\n{openings.get(tone, openings['professional'])} "
            f"For organisations in {industry}, improving process efficiency and achieving measurable outcomes can be important. "
            f"I would be glad to understand your priorities and explore whether we may be able to help.\n\n"
            f"Would you be available to {goal}?\n\nBest regards,\nSales Team")
    return {"subject": f"Exploring priorities at {company}", "body": body,
            "note": "Draft only. Verify details and personalise before sending; this endpoint does not send email."}

# ==============================================================================
# Module 5 — Conversation Intelligence & CRM Integration
# ==============================================================================
SAMPLE_TRANSCRIPTS = [
    {
        "title": "Discovery Call: Cloud Analytics Migration",
        "interaction_type": "Discovery Call",
        "transcript": (
            "Sales Rep: Thanks for meeting today, Alex. Could you walk me through your current challenges with sales reporting?\n"
            "Alex (Lead): Right now our pipeline data is scattered across three CRM instances and Google Sheets. "
            "Our forecasting accuracy is under 60%, and leadership is asking for weekly consolidated reports with real-time deal stage tracking.\n"
            "Sales Rep: Understood. What is the timeline for fixing this?\n"
            "Alex: We need a validated solution before Q1 budgeting closes in six weeks. "
            "We have a confirmed budget of $45,000 for automation and pipeline intelligence, but SOC2 compliance and single sign-on are mandatory.\n"
            "Sales Rep: That fits our standard deployment timeline. I can send over our security audit documentation by tomorrow morning.\n"
            "Alex: Excellent. If that passes review, let's schedule a 30-minute technical architecture deep dive with our CTO on Thursday."
        )
    },
    {
        "title": "Product Demo: AI Outreach & Automated Scoring",
        "interaction_type": "Product Demo",
        "transcript": (
            "Sales Rep: In this section of the demo, notice how SalesGenie computes an explainable 0-100 priority score based on company size and engagement.\n"
            "Sarah (VP Sales): This scoring breakdown is exactly what our BDRs need. Currently reps waste 40% of their day guessing which leads to call.\n"
            "Sales Rep: You can also draft personalised outreach emails tailored to the prospect's industry in professional or concise tones.\n"
            "Sarah: Love the email generator. My only concern is CRM sync—can it push new contacts and update lifecycle stages in our HubSpot instance without manual data entry?\n"
            "Sales Rep: Absolutely. We support bidirectional sync for contacts, activities, and deal stages with automatic deduplication.\n"
            "Sarah: Perfect. Please share a proposal covering 15 user seats and standard onboarding by Friday."
        )
    },
    {
        "title": "Pricing & Implementation Review",
        "interaction_type": "Negotiation",
        "transcript": (
            "Sales Rep: Marcus, thanks for reviewing the initial proposal. How is the team feeling about the terms?\n"
            "Marcus (Procurement): The feature set is a great fit, but the upfront implementation fee is 15% higher than our approved project cap.\n"
            "Sales Rep: If we structure this as an annual agreement with quarterly billing, we can bundle the onboarding support into the platform license.\n"
            "Marcus: That would keep us within policy. Can you update the SOW with revised payment milestones and SLA guarantees by Wednesday?\n"
            "Sales Rep: Yes, I will revise the agreement and loop in legal for redline approval today.\n"
            "Marcus: If legal approves by Friday, we are ready to sign and target kickoff for November 15th."
        )
    }
]

def get_crm_mapping(provider: str) -> dict[str, Any]:
    provider = provider.lower()
    if provider == "salesforce":
        return {
            "provider": "salesforce",
            "target_object": "Lead",
            "fields": [
                {"source": "company_name", "destination": "Company", "required": True},
                {"source": "contact_name", "destination": "FirstName", "required": False},
                {"source": "contact_name", "destination": "LastName", "required": True},
                {"source": "email", "destination": "Email", "required": False},
                {"source": "phone", "destination": "Phone", "required": False},
            ],
            "not_synced": ["lead_status", "engagement_score", "company_size", "notes"]
        }
    elif provider == "hubspot":
        return {
            "provider": "hubspot",
            "target_object": "Contact",
            "fields": [
                {"source": "email", "destination": "email", "required": True},
                {"source": "contact_name", "destination": "firstname", "required": False},
                {"source": "contact_name", "destination": "lastname", "required": False},
                {"source": "company_name", "destination": "company", "required": False},
                {"source": "phone", "destination": "phone", "required": False},
            ],
            "not_synced": ["lead_status", "engagement_score", "company_size", "notes"]
        }
    return {"provider": provider, "target_object": "Unknown", "fields": [], "not_synced": []}

def build_crm_preview(provider: str, lead: dict[str, Any]) -> dict[str, Any]:
    provider = provider.lower()
    contact = lead.get("contact_name") or ""
    parts = contact.strip().split(None, 1)
    first_name = parts[0] if len(parts) > 1 else ""
    last_name = parts[1] if len(parts) > 1 else (parts[0] if parts else "Unknown")

    if provider == "salesforce":
        return {
            "provider": "salesforce",
            "lead_id": lead.get("id"),
            "operation": "create",
            "target_object": "Lead",
            "payload": {
                "Company": lead.get("company_name", "Unknown"),
                "FirstName": first_name,
                "LastName": last_name,
                "Email": lead.get("email"),
                "Phone": lead.get("phone")
            }
        }
    else:
        return {
            "provider": "hubspot",
            "lead_id": lead.get("id"),
            "operation": "upsert_by_email",
            "target_object": "Contact",
            "payload": {
                "company": lead.get("company_name", "Unknown"),
                "firstname": first_name,
                "lastname": last_name,
                "email": lead.get("email"),
                "phone": lead.get("phone")
            }
        }

def analyze_conversation(transcript: str, lead: dict[str, Any]) -> dict[str, Any]:
    text_lower = transcript.lower()
    lead_name = lead.get("contact_name") or "the prospect"
    company = lead.get("company_name") or "the organization"

    pain_points = []
    if any(k in text_lower for k in ["scattered", "manual", "sheet", "accuracy"]):
        pain_points.append("manual reporting overhead and low pipeline visibility")
    if any(k in text_lower for k in ["budget", "pricing", "fee", "cost"]):
        pain_points.append("budget alignment and procurement milestone review")
    if any(k in text_lower for k in ["compliance", "security", "soc2", "sso"]):
        pain_points.append("security compliance and single sign-on requirements")
    if not pain_points:
        pain_points.append("process scalability and pipeline qualification")

    summary = (
        f"Conducted sales discussion with {lead_name} representing {company}. "
        f"Key priorities included {', '.join(pain_points)}. "
        f"Stakeholders indicated strong interest with specific evaluation criteria and timeline requirements."
    )

    key_points = []
    for line in transcript.split("\n"):
        line = line.strip()
        if any(term in line.lower() for term in ["timeline", "budget", "need", "challenge", "concern", "accurate", "sync", "proposal", "soc2", "fee", "agreement"]):
            import re
            cleaned = re.sub(r'^[A-Za-z0-9 _()-]+:\s*', '', line)
            if 25 < len(cleaned) < 220:
                key_points.append(cleaned)
    if len(key_points) < 3:
        key_points = [
            f"Assessed current operational bottlenecks across {company}.",
            "Reviewed qualification criteria, CRM synchronization, and SLA terms.",
            "Agreed on next steps for commercial review and architecture sign-off."
        ]
    else:
        key_points = key_points[:5]

    action_items = []
    if "soc2" in text_lower or "security" in text_lower:
        action_items.append({"task": "Send SOC2 compliance package and technical architecture documentation", "owner": "Sales Engineer", "priority": "High", "due": "Within 24 Hours"})
    if "proposal" in text_lower or "fee" in text_lower or "budget" in text_lower:
        action_items.append({"task": "Deliver revised SOW proposal with quarterly milestones", "owner": "Account Executive", "priority": "High", "due": "Wednesday"})
    if "hubspot" in text_lower or "salesforce" in text_lower or "crm" in text_lower:
        action_items.append({"task": "Verify CRM sync mapping fields for contacts, activities, and pipeline stages", "owner": "Integration Team", "priority": "Medium", "due": "Friday"})
    if not action_items:
        action_items = [
            {"task": f"Send comprehensive follow-up email to {lead_name}", "owner": "Sales Rep", "priority": "High", "due": "Today"},
            {"task": "Schedule 30-minute technical review with stakeholders", "owner": "Sales Engineer", "priority": "Medium", "due": "Next Week"}
        ]

    pos = sum(1 for w in ["excellent", "love", "great", "perfect", "ready", "interested"] if w in text_lower)
    hes = sum(1 for w in ["concern", "higher", "cap", "risk", "delay", "challenge"] if w in text_lower)
    sentiment = "Positive" if pos > hes else ("Hesitant" if hes > pos else "Neutral")

    return {
        "executive_summary": summary,
        "key_discussion_points": key_points,
        "action_items": action_items,
        "sentiment": sentiment
    }
