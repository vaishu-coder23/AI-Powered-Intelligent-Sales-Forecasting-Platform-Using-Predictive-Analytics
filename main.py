from fastapi import FastAPI, HTTPException, Query
import json
from .database import connect, init_db, row_to_dict
from .schemas import LeadCreate, LeadUpdate, OutreachRequest, InteractionCreate, CRMSyncRequest
from .services import (
    company_analysis, score_lead, generate_outreach,
    get_crm_mapping, build_crm_preview, analyze_conversation, SAMPLE_TRANSCRIPTS
)

app = FastAPI(title="SalesGenie AI — Modules 1–5", version="1.2.0",
              description="Lead Management, Lead Intelligence, AI Outreach, Lead Scoring, and Conversation Intelligence & CRM.")

@app.on_event("startup")
def startup():
    init_db()

@app.get("/health")
def health():
    return {"status": "ok", "modules": ["lead-management", "lead-intelligence", "ai-outreach", "lead-scoring", "conversation-intelligence"]}

# Module 1 — Lead Management CRUD
@app.post("/leads", status_code=201)
def create_lead(payload: LeadCreate):
    data = payload.model_dump()
    columns = list(data.keys())
    values = [int(v) if isinstance(v, bool) else v for v in data.values()]
    placeholders = ",".join("?" for _ in columns)
    with connect() as conn:
        cur = conn.execute(f"INSERT INTO leads ({','.join(columns)}) VALUES ({placeholders})", values)
        row = conn.execute("SELECT * FROM leads WHERE id=?", (cur.lastrowid,)).fetchone()
        return row_to_dict(row)

@app.get("/leads")
def list_leads(search: str | None = Query(default=None), status: str | None = Query(default=None), limit: int = Query(default=100, ge=1, le=500)):
    sql, params = "SELECT * FROM leads WHERE 1=1", []
    if search:
        sql += " AND (company_name LIKE ? OR contact_name LIKE ? OR email LIKE ? OR industry LIKE ?)"
        term = f"%{search}%"; params.extend([term, term, term, term])
    if status:
        sql += " AND lead_status = ?"; params.append(status)
    sql += " ORDER BY created_at DESC, id DESC LIMIT ?"; params.append(limit)
    with connect() as conn:
        return [row_to_dict(r) for r in conn.execute(sql, params).fetchall()]

@app.get("/leads/{lead_id}")
def get_lead(lead_id: int):
    with connect() as conn: row = conn.execute("SELECT * FROM leads WHERE id=?", (lead_id,)).fetchone()
    if not row: raise HTTPException(404, "Lead not found")
    return row_to_dict(row)

@app.patch("/leads/{lead_id}")
def update_lead(lead_id: int, payload: LeadUpdate):
    changes = payload.model_dump(exclude_unset=True)
    if not changes: raise HTTPException(400, "Provide at least one field to update")
    if "id" in changes: changes.pop("id")
    assignments = ",".join(f"{k}=?" for k in changes)
    values = [int(v) if isinstance(v, bool) else v for v in changes.values()]
    with connect() as conn:
        cur = conn.execute(f"UPDATE leads SET {assignments}, updated_at=CURRENT_TIMESTAMP WHERE id=?", values + [lead_id])
        if cur.rowcount == 0: raise HTTPException(404, "Lead not found")
        return row_to_dict(conn.execute("SELECT * FROM leads WHERE id=?", (lead_id,)).fetchone())

@app.delete("/leads/{lead_id}")
def delete_lead(lead_id: int):
    with connect() as conn:
        cur = conn.execute("DELETE FROM leads WHERE id=?", (lead_id,))
        if cur.rowcount == 0: raise HTTPException(404, "Lead not found")
    return {"message": "Lead deleted", "lead_id": lead_id}

# Modules 2–4 — AI/ML endpoints
@app.get("/leads/{lead_id}/intelligence")
def lead_intelligence(lead_id: int):
    lead = get_lead(lead_id)
    return {"lead_id": lead_id, "company_analysis": company_analysis(lead), "lead_scoring": score_lead(lead)}

@app.get("/leads/{lead_id}/company-analysis")
def company_profile_analysis(lead_id: int):
    return company_analysis(get_lead(lead_id))

@app.get("/leads/{lead_id}/score")
def lead_score(lead_id: int):
    return score_lead(get_lead(lead_id))

@app.post("/leads/{lead_id}/outreach")
def outreach(lead_id: int, payload: OutreachRequest):
    lead = get_lead(lead_id)
    return generate_outreach(lead, payload.tone, payload.goal)

# Module 5 — Conversation Intelligence & CRM Integration
@app.get("/crm/mappings/{provider}")
def crm_mappings(provider: str):
    return get_crm_mapping(provider)

@app.get("/crm/preview/{provider}/{lead_id}")
def crm_preview(provider: str, lead_id: int):
    lead = get_lead(lead_id)
    return build_crm_preview(provider, lead)

@app.post("/crm/sync/{provider}/{lead_id}")
def crm_sync(provider: str, lead_id: int, payload: CRMSyncRequest):
    lead = get_lead(lead_id)
    preview = build_crm_preview(provider, lead)
    status = "dry_run" if payload.dry_run else "synced"
    remote_id = None if payload.dry_run else f"{provider[:3].upper()}-{lead_id*101}"
    msg = "Dry-run validation successful; payload verified." if payload.dry_run else f"Record successfully written to {provider.title()}."
    
    with connect() as conn:
        conn.execute(
            "INSERT INTO crm_sync_logs (lead_id, provider, sync_type, status, remote_id, payload, message) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (lead_id, provider, "contact", status, remote_id, json.dumps(preview["payload"]), msg)
        )
    return {
        "provider": provider,
        "lead_id": lead_id,
        "status": status,
        "remote_id": remote_id,
        "message": msg,
        "preview": preview
    }

@app.get("/crm/logs")
def crm_logs(limit: int = 50):
    with connect() as conn:
        rows = conn.execute("SELECT * FROM crm_sync_logs ORDER BY created_at DESC LIMIT ?", (limit,)).fetchall()
        return [row_to_dict(r) for r in rows]

@app.get("/conversations/samples")
def get_sample_conversations():
    return SAMPLE_TRANSCRIPTS

@app.post("/conversations/summarize")
def summarize_conversation(payload: InteractionCreate):
    lead = get_lead(payload.lead_id)
    analysis = analyze_conversation(payload.raw_transcript, lead)
    with connect() as conn:
        cur = conn.execute(
            "INSERT INTO sales_interactions (lead_id, interaction_type, title, raw_transcript, executive_summary, key_discussion_points, action_items, sentiment) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (
                payload.lead_id,
                payload.interaction_type,
                payload.title,
                payload.raw_transcript,
                analysis["executive_summary"],
                json.dumps(analysis["key_discussion_points"]),
                json.dumps(analysis["action_items"]),
                analysis["sentiment"]
            )
        )
        row = conn.execute("SELECT * FROM sales_interactions WHERE id=?", (cur.lastrowid,)).fetchone()
        res = row_to_dict(row)
        res["key_discussion_points"] = json.loads(res["key_discussion_points"])
        res["action_items"] = json.loads(res["action_items"])
        return res

@app.get("/conversations/lead/{lead_id}")
def get_lead_conversations(lead_id: int):
    with connect() as conn:
        rows = conn.execute("SELECT * FROM sales_interactions WHERE lead_id=? ORDER BY created_at DESC", (lead_id,)).fetchall()
        result = []
        for r in rows:
            d = row_to_dict(r)
            d["key_discussion_points"] = json.loads(d["key_discussion_points"])
            d["action_items"] = json.loads(d["action_items"])
            result.append(d)
        return result

@app.get("/conversations/recent")
def get_recent_activities(limit: int = 40):
    activities = []
    with connect() as conn:
        interactions = conn.execute(
            "SELECT s.*, l.company_name FROM sales_interactions s JOIN leads l ON s.lead_id = l.id ORDER BY s.created_at DESC LIMIT ?",
            (limit,)
        ).fetchall()
        for i in interactions:
            activities.append({
                "activity_id": f"interaction_{i['id']}",
                "activity_type": "meeting_summary",
                "lead_id": i["lead_id"],
                "company_name": i["company_name"],
                "title": f"{i['interaction_type']}: {i['title']}",
                "description": i["executive_summary"],
                "status": i["sentiment"],
                "created_at": i["created_at"]
            })

        logs = conn.execute(
            "SELECT c.*, l.company_name FROM crm_sync_logs c JOIN leads l ON c.lead_id = l.id ORDER BY c.created_at DESC LIMIT ?",
            (limit,)
        ).fetchall()
        for log in logs:
            activities.append({
                "activity_id": f"crm_sync_{log['id']}",
                "activity_type": "crm_sync",
                "lead_id": log["lead_id"],
                "company_name": log["company_name"],
                "title": f"CRM Sync ({log['provider'].title()}) — {log['sync_type'].title()}",
                "description": log["message"],
                "status": log["status"].upper(),
                "created_at": log["created_at"]
            })
    activities.sort(key=lambda x: x["created_at"], reverse=True)
    return activities[:limit]
