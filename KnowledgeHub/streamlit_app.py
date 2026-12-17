from decimal import Decimal
import uuid
import os
import re
import requests
import streamlit as st

DEFAULT_API_URL = os.getenv("KNOWLEDGEHUB_API_URL", "http://localhost:8000")

st.set_page_config(
    page_title="KnowledgeHub — Claim Assistant",
    layout="wide",
)


def api_get(base_url: str, path: str):
    resp = requests.get(f"{base_url}{path}", timeout=60)
    resp.raise_for_status()
    return resp.json()


def api_post(base_url: str, path: str, payload: dict):
    resp = requests.post(f"{base_url}{path}", json=payload, timeout=120)
    resp.raise_for_status()
    return resp.json()


def get_error_detail(exc: Exception) -> str:
    if isinstance(exc, requests.HTTPError) and exc.response is not None:
        try:
            return exc.response.json().get("detail", str(exc))
        except Exception:
            return str(exc)
    return str(exc)


with st.sidebar:
    st.title("Claim Assistant")
    api_url = st.text_input("FastAPI URL", value=DEFAULT_API_URL).rstrip("/")

    if "auth_user" not in st.session_state:
        st.session_state.auth_user = None

    if st.session_state.auth_user:
        st.divider()
        st.write(f"Signed in as **{st.session_state.auth_user['username']}** ({st.session_state.auth_user['role']})")
        if st.button("Logout"):
            st.session_state.auth_user = None
            st.session_state.active_session_id = None
            st.rerun()

        if st.session_state.auth_user["role"] != "admin":
            st.divider()
            user_nav = st.radio(
                "Navigation",
                ["💬 Ask Assistant", "📝 Submit Claim Request", "📊 My Claim Status"],
                index=0,
            )
            st.divider()
            st.subheader("Conversations")
            uname = st.session_state.auth_user["username"]
            if "user_sessions" not in st.session_state:
                st.session_state.user_sessions = {}
            sessions_map = st.session_state.user_sessions.setdefault(uname, {})

            if st.button("➕ New Chat", use_container_width=True):
                st.session_state.active_session_id = None
                st.rerun()

            for sid, sdata in list(sessions_map.items()):
                if st.button(sdata["title"], key=f"sess_{sid}", use_container_width=True):
                    st.session_state.active_session_id = sid
                    st.rerun()

if not st.session_state.auth_user:
    st.title("KnowledgeHub — Login / Sign Up")
    auth_tab1, auth_tab2, auth_tab3 = st.tabs(["🔐 User Login", "🧑‍⚖️ Admin Login", "📝 Sign Up"])

    with auth_tab1:
        with st.form("login_form"):
            l_user = st.text_input("Username")
            l_pass = st.text_input("Password", type="password")
            if st.form_submit_button("Login", type="primary"):
                try:
                    user_data = api_post(api_url, "/auth/login", {"username": l_user, "password": l_pass})
                    st.session_state.auth_user = user_data
                    st.rerun()
                except Exception as e:
                    st.error(get_error_detail(e))

    with auth_tab2:
        st.caption("Default admin credentials: `admin` / `admin123`")
        with st.form("admin_login_form"):
            a_user = st.text_input("Admin Username", value="admin")
            a_pass = st.text_input("Admin Password", type="password")
            if st.form_submit_button("Login as Admin", type="primary"):
                try:
                    user_data = api_post(api_url, "/auth/login", {"username": a_user, "password": a_pass})
                    if user_data.get("role") != "admin":
                        st.error("This account does not have admin privileges.")
                    else:
                        st.session_state.auth_user = user_data
                        st.rerun()
                except Exception as e:
                    st.error(get_error_detail(e))

    with auth_tab3:
        with st.form("signup_form"):
            s_user = st.text_input("Choose Username")
            s_pass = st.text_input("Choose Password", type="password")
            s_role = st.selectbox("Role", ["user", "admin"])
            s_claim_id = st.text_input("Claim ID (for users)", value="CLM-001")
            if st.form_submit_button("Sign Up", type="primary"):
                try:
                    user_data = api_post(
                        api_url,
                        "/auth/signup",
                        {"username": s_user, "password": s_pass, "role": s_role, "claim_id": s_claim_id.strip() or None},
                    )
                    st.success(f"Account created for {user_data['username']}! You can now log in.")
                except Exception as e:
                    st.error(get_error_detail(e))
    st.stop()

role = "Admin" if st.session_state.auth_user["role"] == "admin" else "User"

# ===========================================================================
# USER PORTAL
# ===========================================================================
if role == "User":
    st.title("KnowledgeHub — User Claim Assistant")
    uname = st.session_state.auth_user["username"]
    sessions_map = st.session_state.user_sessions.setdefault(uname, {})
    active_sid = st.session_state.get("active_session_id")

    # 1. Ask Assistant (st.chat_input at top-level stays fixed at bottom)
    if user_nav == "💬 Ask Assistant":
        user_claim_id = st.session_state.auth_user.get("claim_id")
        st.subheader("Ask about your policy, coverage, SOPs, or claims")
        if user_claim_id:
            st.caption(f"Registered Claim ID: **{user_claim_id}**")

        current_msgs = sessions_map[active_sid]["messages"] if active_sid and active_sid in sessions_map else []
        for msg in current_msgs:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])

        user_q = st.chat_input(
            "e.g., What does my motor policy cover?",
            disabled=bool(sessions_map.get(active_sid, {}).get("pending")),
        )
        if user_q:
            if not active_sid or active_sid not in sessions_map:
                active_sid = uuid.uuid4().hex
                sessions_map[active_sid] = {"title": user_q[:30], "messages": []}
                st.session_state.active_session_id = active_sid

            sessions_map[active_sid]["messages"].append({"role": "user", "content": user_q})
            with st.chat_message("user"):
                st.markdown(user_q)

            with st.chat_message("assistant"):
                mentioned_claims = [c.upper() for c in re.findall(r"CLM-\d+", user_q, re.IGNORECASE)]
                mentioned_policies = [p.upper() for p in re.findall(r"(?:POLICY|POL)-\d+", user_q, re.IGNORECASE)]

                user_policy_no = None
                if user_claim_id and mentioned_policies:
                    try:
                        user_policy_no = api_get(api_url, f"/claims/{user_claim_id}").get("policy_number", "").upper()
                    except Exception:
                        user_policy_no = None

                unauthorized_claim = user_claim_id and any(c != user_claim_id.upper() for c in mentioned_claims)
                unauthorized_policy = user_policy_no and any(p != user_policy_no for p in mentioned_policies)

                if unauthorized_claim or unauthorized_policy:
                    reply = "You are not allowed to view other claims or policies. Please ask only about your registered Claim ID and Policy."
                    st.warning(reply)
                    sessions_map[active_sid]["messages"].append({"role": "assistant", "content": reply})
                else:
                    sessions_map[active_sid]["pending"] = {
                        "message": (
                            f"[Claim ID: {user_claim_id}. Use get_claim_details and lookup_policy_coverage if policy details or expiry are needed.] {user_q}"
                            if user_claim_id else user_q
                        ),
                        "session_id": active_sid,
                        "run_id": uuid.uuid4().hex,
                    }

        chat = sessions_map.get(active_sid, {})
        if chat.get("pending"):
            if chat.get("failure"):
                st.error(chat["failure"])
            if not chat.get("failure") or st.button("Resume from checkpoint"):
                with st.spinner("Checking your policy & claim details..."):
                    try:
                        res = api_post(api_url, "/claims/agent", chat["pending"])
                        chat["messages"].append({"role": "assistant", "content": res["reply"]})
                        del chat["pending"]
                        chat.pop("failure", None)
                    except Exception as e:
                        chat["failure"] = get_error_detail(e) or "Request failed"
                st.rerun()

    # 2. Submit Claim Request -> Supervisor Delegation -> Queued for Admin Approval
    elif user_nav == "📝 Submit Claim Request":
        st.subheader("Submit a Claim Request for Supervisor Assessment")
        user_claim_id = st.session_state.auth_user.get("claim_id") or "CLM-001"
        claim_id = st.selectbox("Claim ID", [user_claim_id])
        claim_req = st.text_area(
            "Describe your claim request",
            value=f"Check policy coverage and required accident photograph evidence for a bumper collision on {user_claim_id}.",
            height=100,
        )
        pending = st.session_state.setdefault("pending_submissions", {})
        request_key = (uname, claim_id, claim_req)
        label = "Resume from checkpoint" if request_key in pending else "Submit Claim Request"
        if st.button(label, type="primary"):
            mentioned_ids = [c.upper() for c in re.findall(r"CLM-\d+", claim_req, re.IGNORECASE)]
            if any(cid != user_claim_id.upper() for cid in mentioned_ids):
                st.error(f"Invalid Claim ID in description: You can only submit requests for your registered Claim ID ({user_claim_id}).")
            else:
                with st.spinner("Supervisor is delegating tasks to specialists..."):
                    try:
                        res = api_post(
                            api_url,
                            "/claims/submit-request",
                            {
                                "claim_id": claim_id,
                                "request": claim_req,
                                "run_id": pending.setdefault(request_key, uuid.uuid4().hex),
                            },
                        )
                        pending.pop(request_key, None)
                        st.success(f"Submitted for Admin Approval! Review ID: **{res['review_id']}**")
                        st.info(f"Supervisor delegated to: **{res['selected_worker']}**")
                        st.markdown("### Assessment Output")
                        st.markdown(res.get("assessment", ""))
                    except Exception as e:
                        st.error(get_error_detail(e))

    # 3. User Dashboard (Reflects Admin Approval/Rejection for this user's claim_id)
    elif user_nav == "📊 My Claim Status":
        st.subheader("My Claim Reimbursement Status")
        if st.button("Refresh Status"):
            st.rerun()

        try:
            reviews = api_get(api_url, "/reviews/pending").get("reviews", [])
            user_claim_id = st.session_state.auth_user.get("claim_id")
            if user_claim_id:
                reviews = [r for r in reviews if r.get("claim_id") == user_claim_id]
            if not reviews:
                st.info("No claim requests submitted yet.")
            for rev in reviews:
                status = rev["status"].upper()
                badge = "⏳" if status == "PENDING" else ("✅" if status == "APPROVED" else "❌")
                with st.expander(f"{badge} {rev['claim_id']} | {rev['review_id']} | Status: {status}", expanded=True):
                    st.markdown(rev["summary"])
                    if rev.get("reviewer_notes"):
                        st.info(f"Admin Notes: {rev['reviewer_notes']}")
                    if status == "APPROVED":
                        st.success("Reimbursement Approved by Admin.")
                    elif status == "REJECTED":
                        st.error("Reimbursement Rejected by Admin.")
                    else:
                        st.warning("Awaiting Admin Approval.")
        except Exception as e:
            st.error(f"Could not load claim status: {e}")

# ===========================================================================
# ADMIN PORTAL
# ===========================================================================
else:
    st.title("Claims dashboard")
    admin = st.session_state.auth_user["username"]
    try:
        reviews = api_get(api_url, "/reviews/pending").get("reviews", [])
        mine = [r for r in reviews if r.get("reviewed_by") == admin]
        approved = [r for r in mine if r["status"] == "approved"]
        rejected = sum(r["status"] == "rejected" for r in mine)
        total = sum(Decimal(str(r["approved_amount"])) for r in approved)
        pending_count = sum(r["status"] == "pending" for r in reviews)

        metrics = [
            ("Requests received", str(len(reviews)), "#3984dd"),
            ("Approved by me", str(len(approved)), "#16966c"),
            ("Rejected by me", str(rejected), "#d95561"),
            ("Total approved by me", f"₹{total:,.2f}", "#8962d6"),
        ]
        cards = "".join(
            f'<div style="--accent:{color}"><dt>{label}</dt>'
            f'<dd style="--fit:{158 / len(value):.2f}cqi">{value}</dd></div>'
            for label, value, color in metrics
        )
        st.html("""
            <style>
            .claims-summary { container-type: inline-size; width: 100%; }
            .claims-summary dl {
                display: grid;
                grid-template-columns: repeat(3, minmax(0, 1fr)) minmax(0, 1.35fr);
                gap: 14px;
                margin: 0;
            }
            .claims-summary dl > div {
                container-type: inline-size;
                display: flex;
                flex-direction: column;
                justify-content: space-between;
                gap: 16px;
                padding: 18px;
                border: 1px solid color-mix(in srgb, currentColor 15%, transparent);
                border-radius: 14px;
                background: linear-gradient(135deg, color-mix(in srgb, var(--accent) 6%, transparent), transparent);
                box-shadow: 0 3px 9px rgb(15 23 42 / 5%);
            }
            .claims-summary dt, .claims-summary dd {
                margin: 0;
                white-space: normal;
                overflow-wrap: anywhere;
            }
            .claims-summary dt {
                display: flex;
                gap: 10px;
                font-size: .9rem;
                font-weight: 500;
                line-height: 1.4;
            }
            .claims-summary dt::before {
                content: "";
                flex: 0 0 8px;
                height: 8px;
                margin-top: .43em;
                border-radius: 50%;
                background: var(--accent);
                box-shadow: 0 0 0 4px color-mix(in srgb, var(--accent) 12%, transparent);
            }
            .claims-summary dd {
                font-size: clamp(1rem, var(--fit), 2rem);
                font-weight: 650;
                font-variant-numeric: tabular-nums;
                letter-spacing: -.025em;
                line-height: 1.2;
            }
            @container (max-width: 840px) {
                .claims-summary dl { grid-template-columns: repeat(2, minmax(0, 1fr)); }
            }
            @container (max-width: 400px) {
                .claims-summary dl { grid-template-columns: minmax(0, 1fr); }
            }
            </style>
            <div class="claims-summary"><dl>""" + cards + "</dl></div>")
        st.divider()
        heading, refresh = st.columns([3, 1])
        heading.subheader("Claim requests")
        heading.caption(f"{pending_count} awaiting a decision")
        refresh.button("Refresh approval queue", use_container_width=True)

        estimates = {}
        if pending_count:
            try:
                claims = api_get(api_url, "/claims/list/all").get("claims", [])
                estimates = {c["claim_id"]: c.get("estimated_damage_amount") for c in claims}
            except requests.RequestException:
                st.warning("Estimates unavailable. Enter the reimbursement amount manually.")
        if not reviews:
            st.info("No claim requests in the queue.")
        for rev in reviews:
            rid = rev["review_id"]
            status = rev["status"].upper()
            with st.expander(
                f"{rid} | Claim: {rev['claim_id']} | Status: {status}",
                expanded=(status == "PENDING"),
            ):
                st.markdown(rev["summary"])
                if status == "PENDING":
                    estimate = estimates.get(rev["claim_id"])
                    amount = st.number_input(
                        "Reimbursement amount (₹)", min_value=0.0, step=1.0,
                        value=float(estimate) if estimate is not None else None,
                        format="%.2f", key=f"amount_{rid}",
                        help="Check the estimated damage amount and adjust it before approval.",
                    )
                    notes = st.text_input("Admin Notes (optional)", key=f"notes_{rid}")
                    c1, c2 = st.columns(2)
                    approve = c1.button("✅ Approve Reimbursement", key=f"app_{rid}", disabled=not amount)
                    reject = c2.button("❌ Reject Reimbursement", key=f"rej_{rid}")
                    if approve or reject:
                        api_post(api_url, "/reviews/decide", {
                            "review_id": rid,
                            "decision": "approved" if approve else "rejected",
                            "reviewed_by": admin,
                            "approved_amount": f"{amount:.2f}" if approve else None,
                            "reviewer_notes": notes,
                        })
                        st.rerun()
                else:
                    if status == "APPROVED" and rev.get("approved_amount"):
                        st.write(f"Approved reimbursement · ₹{Decimal(str(rev['approved_amount'])):,.2f}")
                    if rev.get("reviewed_by"):
                        st.caption(f"Reviewed by {rev['reviewed_by']}")
                    if rev.get("reviewer_notes"):
                        st.caption(f"Admin Notes: {rev['reviewer_notes']}")
    except Exception as e:
        st.error(f"Could not load or update approval queue: {get_error_detail(e)}")
