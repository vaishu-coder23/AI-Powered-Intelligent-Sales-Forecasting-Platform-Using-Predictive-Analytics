import os
import requests
import streamlit as st

API_BASE = os.getenv("SALESGENIE_API", "http://127.0.0.1:8000")
st.set_page_config(page_title="SalesGenie AI", page_icon="🎯", layout="wide")
st.title("🎯 SalesGenie AI")
st.caption("Lead Management · Lead Intelligence · AI Outreach · Lead Scoring")

@st.cache_data(ttl=3)
def get_leads(search="", status=""):
    params = {}
    if search.strip(): params["search"] = search.strip()
    if status and status != "All": params["status"] = status
    response = requests.get(f"{API_BASE}/leads", params=params, timeout=8)
    response.raise_for_status()
    return response.json()

def api_error(error):
    st.error(f"Could not reach the backend API at {API_BASE}. Start it in a separate terminal first. Details: {error}")

try:
    health = requests.get(f"{API_BASE}/health", timeout=2)
    health.raise_for_status()
except Exception as exc:
    st.warning("Backend API is not running yet. Start it using the instructions in README.md.")
    st.code("python -m uvicorn app.main:app --reload")
    st.stop()

pages = ["Lead Management", "Lead Intelligence", "AI Outreach", "Lead Scoring", "Conversations & CRM"]
page = st.sidebar.radio("Choose module", pages)
st.sidebar.success("Backend connected")
st.sidebar.caption("Modules 1–5: Milestones 1, 2, and 3.")

if page == "Lead Management":
    st.header("1. Lead Management")
    with st.expander("➕ Add a new lead", expanded=False):
        with st.form("create_lead"):
            c1, c2, c3 = st.columns(3)
            company = c1.text_input("Company name *")
            industry = c2.selectbox("Industry", ["Technology", "Healthcare", "Finance", "Retail", "Manufacturing", "Education", "Other"])
            contact = c3.text_input("Contact name", "")
            title = c1.text_input("Contact title")
            email = c2.text_input("Email")
            phone = c3.text_input("Phone")
            size = c1.number_input("Company size (employees)", min_value=0, value=0)
            engagement = c2.slider("Engagement score", 0, 100, 0)
            status = c3.selectbox("Lead status", ["New", "Contacted", "Qualified", "Proposal", "Negotiation", "Won", "Lost"])
            visits = c1.number_input("Website visits", min_value=0, value=0)
            opens = c2.number_input("Email opens", min_value=0, value=0)
            clicks = c3.number_input("Email clicks", min_value=0, value=0)
            budget = c1.checkbox("Budget confirmed")
            need = c2.checkbox("Business need identified")
            decision = c3.checkbox("Decision-maker identified")
            notes = st.text_area("Notes / known business needs")
            submitted = st.form_submit_button("Save lead", type="primary")
            if submitted:
                if not company.strip():
                    st.error("Company name is required.")
                else:
                    payload = {"company_name": company.strip(), "industry": industry, "contact_name": contact.strip() or "there", "contact_title": title, "email": email or None, "phone": phone or None, "company_size": int(size), "engagement_score": engagement, "lead_status": status, "website_visits": int(visits), "email_opens": int(opens), "email_clicks": int(clicks), "budget_confirmed": budget, "need_identified": need, "decision_maker": decision, "notes": notes}
                    try:
                        r = requests.post(f"{API_BASE}/leads", json=payload, timeout=8); r.raise_for_status()
                        st.cache_data.clear(); st.success(f"Lead saved (ID {r.json()['id']}). Refresh the list below.")
                    except Exception as exc: api_error(exc)
    col1, col2, col3 = st.columns([2, 1, 1])
    search = col1.text_input("Search by company, contact, email, or industry")
    filter_status = col2.selectbox("Status filter", ["All", "New", "Contacted", "Qualified", "Proposal", "Negotiation", "Won", "Lost"])
    if col3.button("Refresh leads"): st.cache_data.clear()
    try:
        leads = get_leads(search, filter_status)
        st.write(f"**{len(leads)} lead(s)**")
        if leads:
            st.dataframe([{ "ID": x["id"], "Company": x["company_name"], "Industry": x["industry"], "Contact": x["contact_name"], "Email": x["email"], "Status": x["lead_status"], "Engagement": x["engagement_score"] } for x in leads], use_container_width=True, hide_index=True)
            ids = [x["id"] for x in leads]
            chosen_id = st.selectbox("Select lead to update or delete", ids, format_func=lambda i: f"#{i} — {next((x['company_name'] for x in leads if x['id']==i), '')}")
            chosen = next(x for x in leads if x["id"] == chosen_id)
            with st.expander("Edit selected lead"):
                with st.form("edit_lead"):
                    new_status = st.selectbox("Status", ["New", "Contacted", "Qualified", "Proposal", "Negotiation", "Won", "Lost"], index=["New", "Contacted", "Qualified", "Proposal", "Negotiation", "Won", "Lost"].index(chosen["lead_status"]) if chosen["lead_status"] in ["New", "Contacted", "Qualified", "Proposal", "Negotiation", "Won", "Lost"] else 0)
                    new_engagement = st.slider("Engagement score", 0, 100, int(chosen["engagement_score"]))
                    new_notes = st.text_area("Notes", chosen["notes"])
                    save_edit = st.form_submit_button("Update lead")
                    if save_edit:
                        try:
                            r = requests.patch(f"{API_BASE}/leads/{chosen_id}", json={"lead_status": new_status, "engagement_score": new_engagement, "notes": new_notes}, timeout=8); r.raise_for_status()
                            st.cache_data.clear(); st.success("Lead updated. Click Refresh leads.")
                        except Exception as exc: api_error(exc)
            if st.button("Delete selected lead", type="secondary"):
                try:
                    r = requests.delete(f"{API_BASE}/leads/{chosen_id}", timeout=8); r.raise_for_status()
                    st.cache_data.clear(); st.success("Lead deleted. Refresh the list.")
                except Exception as exc: api_error(exc)
        else: st.info("No leads found. Add a lead above or import sample data through the API.")
    except Exception as exc: api_error(exc)

elif page == "Lead Intelligence":
    st.header("2. Lead Intelligence")
    st.write("Review potential business needs and opportunities inferred from lead information.")
    try:
        leads = get_leads()
        if not leads: st.info("Add a lead in Lead Management first.")
        else:
            lead_id = st.selectbox("Choose lead", [x["id"] for x in leads], format_func=lambda i: f"{next(x['company_name'] for x in leads if x['id']==i)} (ID {i})", key="intel_id")
            if st.button("Analyze company", type="primary"):
                r = requests.get(f"{API_BASE}/leads/{lead_id}/intelligence", timeout=10); r.raise_for_status(); result = r.json()
                a = result["company_analysis"]; s = result["lead_scoring"]
                st.subheader(a["company_name"])
                st.write(a["company_summary"])
                st.metric("Qualification score", f"{s['lead_score']}/100", s["qualification_tier"] + " priority")
                st.markdown("**Potential needs**"); st.write(a["potential_needs"])
                st.markdown("**Potential opportunities**")
                for item in a["opportunities"]: st.write("• " + item)
                st.caption(a["source_note"])
    except Exception as exc: api_error(exc)


elif page == "AI Outreach":
    st.header("3. AI Outreach")
    st.write("Create, edit, refresh and review personalised email drafts.")

    try:
        leads = get_leads()

        if not leads:
            st.info("Add a lead in Lead Management first.")

        else:
            lead_id = st.selectbox(
                "Choose prospect",
                [x["id"] for x in leads],
                format_func=lambda i: (
                    f"{next(x['company_name'] for x in leads if x['id'] == i)} (ID {i})"
                ),
                key="outreach_id"
            )

                        # Lead Score and Outreach Strategy Cards
            try:
                score_response = requests.get(
                    f"{API_BASE}/leads/{lead_id}/score",
                    timeout=10
                )
                score_response.raise_for_status()
                score_data = score_response.json()

                st.subheader("Lead Score & Outreach Strategy")

                score_col, strategy_col = st.columns(2)

                with score_col:
                    st.markdown("### Lead Score")
                    st.metric(
                        "Qualification Score",
                        f"{score_data['lead_score']}/100"
                    )
                    st.progress(
                        score_data["lead_score"] / 100
                    )
                    st.write(
                        "**Tier:**",
                        score_data["qualification_tier"]
                    )

                with strategy_col:
                    st.markdown("### Outreach Strategy")

                    tier = score_data["qualification_tier"]

                    st.write("**Next Best Action**")
                    st.info(score_data["recommendation"])

                    if tier == "High":
                        follow_up = "Within 1–2 business days"
                        channel = "Personalised email + phone call"
                        content = "Focus on customer needs and propose a discovery meeting."

                    elif tier == "Medium":
                        follow_up = "Within 3–5 business days"
                        channel = "Email"
                        content = "Share a relevant case study and ask one qualifying question."

                    else:
                        follow_up = "After 5–7 business days"
                        channel = "Low-pressure email"
                        content = "Gather missing information and share helpful introductory information."

                    st.write("**Follow-up Timing**")
                    st.write(follow_up)

                    st.write("**Recommended Channel**")
                    st.write(channel)

                    st.write("**Content Strategy**")
                    st.write(content)

                with st.expander("View Scoring Factors"):
                    if score_data["factors"]:
                        st.dataframe(
                            score_data["factors"],
                            use_container_width=True
                        )
                    else:
                        st.info("No scoring factors available.")

            except Exception as exc:
                st.warning(
                    f"Unable to load lead score and strategy: {exc}"
                )
                
            tone = st.selectbox(
                "Tone",
                ["professional", "friendly", "concise"],
                key="outreach_tone"
            )

            goal = st.text_input(
                "Email goal",
                "schedule a 15-minute discovery call",
                key="outreach_goal"
            )

            if "email_subject" not in st.session_state:
                st.session_state.email_subject = ""

            if "email_body" not in st.session_state:
                st.session_state.email_body = ""

            col1, col2 = st.columns(2)

            with col1:
                generate = st.button(
                    "Generate Email",
                    type="primary",
                    use_container_width=True
                )

            with col2:
                refresh = st.button(
                    "Refresh / Regenerate",
                    use_container_width=True
                )

            if generate or refresh:
                try:
                    r = requests.post(
                        f"{API_BASE}/leads/{lead_id}/outreach",
                        json={"tone": tone, "goal": goal},
                        timeout=10
                    )
                    r.raise_for_status()

                    draft = r.json()

                    st.session_state.email_subject = draft["subject"]
                    st.session_state.email_body = draft["body"]

                    st.success("Email draft generated successfully!")

                except Exception as exc:
                    api_error(exc)

            if st.session_state.email_subject:
                st.subheader("Edit Your Email Draft")

                st.text_input(
                    "Subject",
                    key="email_subject"
                )

                st.text_area(
                    "Email body",
                    key="email_body",
                    height=280
                )

                st.caption("You can edit the subject and email body above.")

                st.subheader("Email Actions")

                combined_email = (
                    "Subject: " + st.session_state.email_subject
                    + "\n\n"
                    + st.session_state.email_body
                )

                st.write("Copy your final email using the copy icon below:")
                st.code(combined_email, language="text")

                if st.button("Send Email", type="primary"):
                    st.warning(
                        "Email sending is not connected yet. "
                        "Backend email-service integration is required."
                    )

    except Exception as exc:
        api_error(exc)


elif page == "Lead Scoring":
    st.header("4. Lead Scoring")
    st.write("Review a transparent 0–100 qualification score and its contributing factors.")
    try:
        leads = get_leads()
        if not leads: st.info("Add a lead in Lead Management first.")
        else:
            lead_id = st.selectbox("Choose lead", [x["id"] for x in leads], format_func=lambda i: f"{next(x['company_name'] for x in leads if x['id']==i)} (ID {i})", key="score_id")
            if st.button("Calculate lead score", type="primary"):
                r = requests.get(f"{API_BASE}/leads/{lead_id}/score", timeout=10); r.raise_for_status(); result = r.json()
                st.metric("Lead qualification score", f"{result['lead_score']}/100", result["qualification_tier"] + " priority")
                st.progress(result["lead_score"] / 100)
                st.markdown("**Scoring factors**")
                if result["factors"]: st.dataframe(result["factors"], use_container_width=True, hide_index=True)
                else: st.info("No positive scoring factors were identified yet.")
                st.markdown("**Recommended next action**")
                st.write(result["recommendation"])
                st.warning(result["scoring_method"] + " " + result["probability_note"])
    except Exception as exc: api_error(exc)

elif page == "Conversations & CRM":
    st.header("5. Conversation Intelligence & CRM Integration")
    st.write("Extract structured meeting insights, synchronize leads with Salesforce/HubSpot, and monitor pipeline activity.")

    try:
        leads = get_leads()
        if not leads:
            st.info("Add a lead in Lead Management first.")
        else:
            lead_id = st.selectbox("Choose lead", [x["id"] for x in leads], format_func=lambda i: f"{next(x['company_name'] for x in leads if x['id']==i)} (ID {i})", key="convo_lead_id")
            chosen_lead = next(x for x in leads if x["id"] == lead_id)

            tab_convo, tab_crm, tab_feed = st.tabs([
                "🎙️ Call & Meeting Summaries",
                "🔄 CRM Sync (Salesforce & HubSpot)",
                "🕒 Recent Activity Feed"
            ])

            with tab_convo:
                st.subheader("Meeting Summarization & Action Extraction")
                samples = requests.get(f"{API_BASE}/conversations/samples", timeout=5).json()

                c_sample, c_type = st.columns([2, 1])
                sample_titles = ["-- Select a pre-loaded sample transcript --"] + [s["title"] for s in samples]
                with c_sample:
                    sel_sample = st.selectbox("Quick-load sample call transcript", sample_titles, index=1 if samples else 0)
                with c_type:
                    m_type = st.selectbox("Interaction type", ["Discovery Call", "Product Demo", "Technical Deep-Dive", "Negotiation", "Follow-Up"])

                title_val = sel_sample if sel_sample != "-- Select a pre-loaded sample transcript --" else f"Meeting with {chosen_lead['company_name']}"
                meeting_title = st.text_input("Meeting title", value=title_val)

                default_body = ""
                if sel_sample != "-- Select a pre-loaded sample transcript --":
                    matched = next((s for s in samples if s["title"] == sel_sample), None)
                    if matched:
                        default_body = matched["transcript"]

                transcript_text = st.text_area("Call transcript / raw meeting notes", value=default_body, height=220)

                if st.button("Generate Meeting Summary & Action Items", type="primary"):
                    if not transcript_text.strip():
                        st.error("Please provide transcript text.")
                    else:
                        with st.spinner("Analyzing conversation…"):
                            payload = {
                                "lead_id": lead_id,
                                "title": meeting_title.strip() or f"Call with {chosen_lead['company_name']}",
                                "interaction_type": m_type,
                                "raw_transcript": transcript_text.strip()
                            }
                            res = requests.post(f"{API_BASE}/conversations/summarize", json=payload, timeout=10).json()
                            st.success("Meeting summarized and recorded.")

                            st.markdown("### Executive Summary")
                            st.info(res["executive_summary"])

                            m1, m2 = st.columns(2)
                            m1.metric("Customer Sentiment", res["sentiment"])
                            m2.metric("Interaction Type", res["interaction_type"])

                            c1, c2 = st.columns(2)
                            with c1:
                                st.markdown("#### Key Discussion Points")
                                for p in res["key_discussion_points"]:
                                    st.write(f"• {p}")
                            with c2:
                                st.markdown("#### Action Items & Next Steps")
                                for a in res["action_items"]:
                                    st.markdown(f"**[{a.get('priority', 'Medium')}]** {a['task']}")
                                    st.caption(f"Owner: {a.get('owner', 'Sales Rep')} · Due: {a.get('due', 'TBD')}")

            with tab_crm:
                st.subheader("Salesforce & HubSpot Field Mapping & Sync")
                crm_provider = st.radio("Target CRM", ["salesforce", "hubspot"], format_func=lambda x: "Salesforce" if x=="salesforce" else "HubSpot", horizontal=True)

                col_map, col_prev = st.columns(2)
                with col_map:
                    st.markdown("#### Field Mapping")
                    map_info = requests.get(f"{API_BASE}/crm/mappings/{crm_provider}", timeout=5).json()
                    st.write(f"**Target CRM Object:** `{map_info['target_object']}`")
                    st.dataframe(map_info["fields"], use_container_width=True, hide_index=True)
                    st.caption(f"Excluded: {', '.join(map_info.get('not_synced', []))}")

                with col_prev:
                    st.markdown("#### Payload Preview")
                    preview_info = requests.get(f"{API_BASE}/crm/preview/{crm_provider}/{lead_id}", timeout=5).json()
                    st.write(f"**Operation:** `{preview_info['operation']}`")
                    st.json(preview_info["payload"])

                st.divider()
                st.markdown("#### Execute Synchronization")
                dry_run_opt = st.checkbox("Dry-Run Validation (verify without external write)", value=True)
                if st.button("Sync Lead to CRM", type="primary"):
                    with st.spinner("Processing sync…"):
                        sync_res = requests.post(
                            f"{API_BASE}/crm/sync/{crm_provider}/{lead_id}",
                            json={"dry_run": dry_run_opt, "confirm_live": not dry_run_opt},
                            timeout=8
                        ).json()
                        st.success(f"Status: {sync_res['status'].upper()} — {sync_res['message']}")
                        if sync_res.get("remote_id"):
                            st.write(f"Remote Record ID: `{sync_res['remote_id']}`")

                st.markdown("#### CRM Sync Audit Logs")
                logs_res = requests.get(f"{API_BASE}/crm/logs", timeout=5).json()
                if logs_res:
                    st.dataframe([{"Time": l["created_at"], "Lead #": l["lead_id"], "Provider": l["provider"].title(), "Status": l["status"].upper(), "Remote ID": l.get("remote_id") or "N/A", "Message": l["message"]} for l in logs_res], use_container_width=True, hide_index=True)
                else:
                    st.info("No sync operations logged yet.")

            with tab_feed:
                st.subheader("Cross-Module Pipeline Activity Feed")
                activities = requests.get(f"{API_BASE}/conversations/recent", timeout=5).json()
                if activities:
                    st.write(f"Showing **{len(activities)}** recent events:")
                    for act in activities:
                        icon = "🎙️" if act["activity_type"] == "meeting_summary" else "🔄"
                        st.markdown(f"**{icon} {act['title']}** · `{act['company_name']}` · *{act['status']}*")
                        st.write(act["description"])
                        st.caption(f"Time: {act['created_at']}")
                        st.divider()
                else:
                    st.info("No activity recorded yet.")
    except Exception as exc:
        api_error(exc)
