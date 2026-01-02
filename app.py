"""
Ortho Evidence Review UI — Streamlit Application.

GOVERNANCE:
- This UI is a GLASS WINDOW, not an evaluator
- NO inference. NO scoring. NO auto-approval. NO AI decisions.
- Display verbatim text. Collect explicit human decisions.
"""

import streamlit as st

from api_client import ReviewAPIClient, APIError
from config import get_settings
from components.candidate_card import render_candidate_card
from components.approval_form import render_approval_form
from components.rejection_form import render_rejection_form


# Page configuration
st.set_page_config(
    page_title="Ortho Evidence Review",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="collapsed",
)


def init_session_state():
    """Initialize session state variables."""
    if "page" not in st.session_state:
        st.session_state.page = "dashboard"
    if "reviewer_id" not in st.session_state:
        settings = get_settings()
        st.session_state.reviewer_id = settings.default_reviewer
    if "candidates" not in st.session_state:
        st.session_state.candidates = []
    if "current_index" not in st.session_state:
        st.session_state.current_index = 0
    if "current_candidate" not in st.session_state:
        st.session_state.current_candidate = None
    if "current_source" not in st.session_state:
        st.session_state.current_source = None
    if "session_stats" not in st.session_state:
        st.session_state.session_stats = {"approved": 0, "rejected": 0, "skipped": 0}
    if "show_approval_form" not in st.session_state:
        st.session_state.show_approval_form = False
    if "show_rejection_form" not in st.session_state:
        st.session_state.show_rejection_form = False


def render_dashboard():
    """Render the dashboard/home page."""
    settings = get_settings()
    client = ReviewAPIClient()

    # Header
    st.title("🏥 Ortho Evidence Review")
    st.markdown("Human-in-the-loop claim review interface")

    st.divider()

    # Check service health
    is_healthy = client.health_check()

    # Stats cards
    col1, col2, col3 = st.columns(3)

    # Fetch pending count
    pending_count = 0
    if is_healthy:
        try:
            queue_data = client.get_pending_queue(limit=100)
            pending_count = queue_data.get("total", len(queue_data.get("candidates", [])))
            st.session_state.candidates = queue_data.get("candidates", [])
        except Exception as e:
            st.error(f"Failed to fetch queue: {e}")

    with col1:
        st.metric(
            label="PENDING",
            value=pending_count,
            help="Candidates awaiting review",
        )

    with col2:
        st.metric(
            label="APPROVED (Session)",
            value=st.session_state.session_stats["approved"],
            help="Approved in this session",
        )

    with col3:
        st.metric(
            label="REJECTED (Session)",
            value=st.session_state.session_stats["rejected"],
            help="Rejected in this session",
        )

    st.divider()

    # Reviewer ID input
    st.markdown("### Reviewer Configuration")
    reviewer_id = st.text_input(
        "Reviewer ID",
        value=st.session_state.reviewer_id,
        placeholder="Enter your reviewer ID",
        help="Your identifier for audit trail",
    )
    st.session_state.reviewer_id = reviewer_id

    # Start review button
    st.markdown("")
    if pending_count > 0:
        if st.button(
            "🚀 Start Review",
            type="primary",
            use_container_width=True,
            disabled=not reviewer_id,
        ):
            if not reviewer_id:
                st.error("Please enter a Reviewer ID")
            else:
                st.session_state.current_index = 0
                st.session_state.page = "review"
                st.rerun()
    else:
        st.info("No pending candidates to review.")

    st.divider()

    # Service status
    st.markdown("### Service Status")
    if is_healthy:
        st.success(f"● Connected to {settings.ingestion_service_url}")
    else:
        st.error(f"● Disconnected from {settings.ingestion_service_url}")


def render_review_page():
    """Render the review page (one candidate at a time)."""
    client = ReviewAPIClient()

    candidates = st.session_state.candidates
    current_index = st.session_state.current_index

    # Check if we have candidates
    if not candidates or current_index >= len(candidates):
        st.success("🎉 All candidates reviewed!")
        st.markdown(f"""
        **Session Summary:**
        - Approved: {st.session_state.session_stats['approved']}
        - Rejected: {st.session_state.session_stats['rejected']}
        - Skipped: {st.session_state.session_stats['skipped']}
        """)
        if st.button("← Back to Dashboard"):
            st.session_state.page = "dashboard"
            st.rerun()
        return

    # Header with progress
    col1, col2 = st.columns([3, 1])
    with col1:
        st.markdown(f"### Candidate {current_index + 1} of {len(candidates)}")
    with col2:
        if st.button("← Back to Dashboard"):
            st.session_state.page = "dashboard"
            st.rerun()

    # Progress bar
    progress = (current_index) / len(candidates)
    st.progress(progress)

    st.divider()

    # Get candidate details
    candidate_info = candidates[current_index]
    candidate_id = candidate_info.get("candidate_id") or candidate_info.get("id")

    # Fetch full candidate and source
    try:
        candidate = client.get_candidate(candidate_id)
        source_id = candidate.get("source_id")
        source = client.get_source(source_id) if source_id else {}
    except APIError as e:
        st.error(f"Error loading candidate: {e}")
        return

    # Store current candidate/source
    st.session_state.current_candidate = candidate
    st.session_state.current_source = source

    # Display candidate card
    render_candidate_card(candidate, source)

    st.divider()

    # Action buttons (only show if no form is active)
    if not st.session_state.show_approval_form and not st.session_state.show_rejection_form:
        col1, col2, col3 = st.columns(3)

        with col1:
            if st.button("✅ Approve", type="primary", use_container_width=True):
                st.session_state.show_approval_form = True
                st.session_state.show_rejection_form = False
                st.rerun()

        with col2:
            if st.button("❌ Reject", use_container_width=True):
                st.session_state.show_rejection_form = True
                st.session_state.show_approval_form = False
                st.rerun()

        with col3:
            if st.button("⏭️ Skip", use_container_width=True):
                st.session_state.session_stats["skipped"] += 1
                st.session_state.current_index += 1
                st.rerun()

    # Approval form
    if st.session_state.show_approval_form:
        st.divider()
        result = render_approval_form(
            candidate_id=candidate_id,
            reviewer_id=st.session_state.reviewer_id,
        )

        if result:
            if result.get("action") == "cancel":
                st.session_state.show_approval_form = False
                st.rerun()
            elif result.get("action") == "approve":
                # Submit approval to API
                try:
                    client.approve(
                        candidate_id=result["candidate_id"],
                        condition_id=result["condition_id"],
                        claim_type=result["claim_type"],
                        reviewer_id=result["reviewer_id"],
                        reason=result.get("reason"),
                    )
                    st.success("✅ Claim approved successfully!")
                    st.session_state.session_stats["approved"] += 1
                    st.session_state.current_index += 1
                    st.session_state.show_approval_form = False
                    st.rerun()
                except APIError as e:
                    st.error(f"Approval failed: {e}")

    # Rejection form
    if st.session_state.show_rejection_form:
        st.divider()
        result = render_rejection_form(
            candidate_id=candidate_id,
            reviewer_id=st.session_state.reviewer_id,
        )

        if result:
            if result.get("action") == "cancel":
                st.session_state.show_rejection_form = False
                st.rerun()
            elif result.get("action") == "reject":
                # Submit rejection to API
                try:
                    client.reject(
                        candidate_id=result["candidate_id"],
                        reviewer_id=result["reviewer_id"],
                        reason=result["reason"],
                    )
                    st.success("❌ Claim rejected successfully!")
                    st.session_state.session_stats["rejected"] += 1
                    st.session_state.current_index += 1
                    st.session_state.show_rejection_form = False
                    st.rerun()
                except APIError as e:
                    st.error(f"Rejection failed: {e}")

    # Session stats in sidebar
    with st.sidebar:
        st.markdown("### Session Stats")
        st.metric("Approved", st.session_state.session_stats["approved"])
        st.metric("Rejected", st.session_state.session_stats["rejected"])
        st.metric("Skipped", st.session_state.session_stats["skipped"])


def main():
    """Main application entry point."""
    init_session_state()

    # Route to appropriate page
    if st.session_state.page == "dashboard":
        render_dashboard()
    elif st.session_state.page == "review":
        render_review_page()


if __name__ == "__main__":
    main()
