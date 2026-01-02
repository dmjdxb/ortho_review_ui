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
from pubmed import PubMedSearcher
from filters import EligibilityFilter
from components.candidate_card import render_candidate_card
from components.approval_form import render_approval_form
from components.rejection_form import render_rejection_form


# Page configuration
st.set_page_config(
    page_title="Ortho Evidence Review",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded",
)


def init_session_state():
    """Initialize session state variables."""
    if "page" not in st.session_state:
        st.session_state.page = "home"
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
    if "ingestion_log" not in st.session_state:
        st.session_state.ingestion_log = []
    if "ingestion_running" not in st.session_state:
        st.session_state.ingestion_running = False


def render_sidebar():
    """Render the navigation sidebar."""
    with st.sidebar:
        st.title("🏥 Navigation")
        st.divider()

        # Navigation buttons
        if st.button("🏠 Home", use_container_width=True):
            st.session_state.page = "home"
            st.rerun()

        if st.button("📥 Ingest Papers", use_container_width=True):
            st.session_state.page = "ingest"
            st.rerun()

        if st.button("📋 Review Queue", use_container_width=True):
            st.session_state.page = "review_queue"
            st.rerun()

        st.divider()

        # Session stats
        st.markdown("### Session Stats")
        col1, col2 = st.columns(2)
        with col1:
            st.metric("Approved", st.session_state.session_stats["approved"])
        with col2:
            st.metric("Rejected", st.session_state.session_stats["rejected"])

        st.divider()

        # Service status
        client = ReviewAPIClient()
        is_healthy = client.health_check()
        if is_healthy:
            st.success("● Service Connected")
        else:
            st.error("● Service Disconnected")


def render_home():
    """Render the home/dashboard page."""
    st.title("🏥 Ortho Evidence Review")
    st.markdown("**Human-in-the-loop claim review interface**")

    st.divider()

    # Quick stats
    client = ReviewAPIClient()
    pending_count = 0

    try:
        queue_data = client.get_pending_queue(limit=100)
        pending_count = queue_data.get("total", len(queue_data.get("candidates", [])))
    except Exception:
        pass

    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown("""
        <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                    padding: 20px; border-radius: 10px; text-align: center;">
            <h1 style="color: white; margin: 0;">{}</h1>
            <p style="color: white; margin: 5px 0 0 0;">Pending Review</p>
        </div>
        """.format(pending_count), unsafe_allow_html=True)

    with col2:
        st.markdown("""
        <div style="background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%);
                    padding: 20px; border-radius: 10px; text-align: center;">
            <h1 style="color: white; margin: 0;">{}</h1>
            <p style="color: white; margin: 5px 0 0 0;">Approved (Session)</p>
        </div>
        """.format(st.session_state.session_stats["approved"]), unsafe_allow_html=True)

    with col3:
        st.markdown("""
        <div style="background: linear-gradient(135deg, #eb3349 0%, #f45c43 100%);
                    padding: 20px; border-radius: 10px; text-align: center;">
            <h1 style="color: white; margin: 0;">{}</h1>
            <p style="color: white; margin: 5px 0 0 0;">Rejected (Session)</p>
        </div>
        """.format(st.session_state.session_stats["rejected"]), unsafe_allow_html=True)

    st.divider()

    # Workflow explanation
    st.markdown("### Workflow")
    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown("""
        #### 1️⃣ Ingest Papers
        - Search PubMed for relevant papers
        - Filter out protocol/methods papers
        - Extract claim candidates
        """)
        if st.button("Go to Ingest →", key="goto_ingest"):
            st.session_state.page = "ingest"
            st.rerun()

    with col2:
        st.markdown("""
        #### 2️⃣ Review Claims
        - View extracted candidates
        - Approve or reject each claim
        - Assign condition and claim type
        """)
        if st.button("Go to Review →", key="goto_review"):
            st.session_state.page = "review_queue"
            st.rerun()

    with col3:
        st.markdown("""
        #### 3️⃣ Build Knowledge
        - Approved claims go to evidence service
        - Build structured knowledge graph
        - Power clinical decision support
        """)

    st.divider()

    # Reviewer configuration
    st.markdown("### Reviewer Configuration")
    reviewer_id = st.text_input(
        "Reviewer ID",
        value=st.session_state.reviewer_id,
        help="Your identifier for the audit trail",
    )
    st.session_state.reviewer_id = reviewer_id


def render_ingest_page():
    """Render the paper ingestion page."""
    st.title("📥 Ingest Papers")
    st.markdown("Search PubMed, filter protocols, and extract claim candidates.")

    st.divider()

    # Search configuration
    st.markdown("### Search Configuration")

    col1, col2 = st.columns([2, 1])

    with col1:
        query = st.text_input(
            "PubMed Search Query",
            value="knee osteoarthritis randomized controlled trial",
            placeholder="e.g., knee osteoarthritis randomized controlled trial",
            help="Standard PubMed query syntax",
        )

    with col2:
        batch_size = st.number_input(
            "Batch Size",
            min_value=1,
            max_value=50,
            value=5,
            help="Number of papers to fetch",
        )

    col1, col2, col3 = st.columns(3)

    with col1:
        year_min = st.number_input(
            "Year From",
            min_value=2000,
            max_value=2030,
            value=2020,
        )

    with col2:
        year_max = st.number_input(
            "Year To",
            min_value=2000,
            max_value=2030,
            value=2026,
        )

    with col3:
        min_terms = st.number_input(
            "Min MSK Terms",
            min_value=1,
            max_value=5,
            value=1,
            help="Minimum detected MSK terms for candidates",
        )

    random_offset = st.checkbox(
        "Randomize within results",
        value=True,
        help="Randomize starting position in search results",
    )

    st.divider()

    # Run ingestion button
    if st.button("🚀 Run Ingestion", type="primary", use_container_width=True):
        run_ingestion(query, batch_size, year_min, year_max, min_terms, random_offset)

    # Display ingestion log
    if st.session_state.ingestion_log:
        st.divider()
        st.markdown("### Ingestion Log")

        for entry in st.session_state.ingestion_log:
            if entry["type"] == "info":
                st.info(entry["message"])
            elif entry["type"] == "success":
                st.success(entry["message"])
            elif entry["type"] == "warning":
                st.warning(entry["message"])
            elif entry["type"] == "error":
                st.error(entry["message"])

        if st.button("Clear Log"):
            st.session_state.ingestion_log = []
            st.rerun()


def run_ingestion(query, batch_size, year_min, year_max, min_terms, random_offset):
    """Run the ingestion pipeline."""
    st.session_state.ingestion_log = []
    log = st.session_state.ingestion_log

    searcher = PubMedSearcher()
    eligibility_filter = EligibilityFilter()
    client = ReviewAPIClient()

    # Progress tracking
    progress_bar = st.progress(0)
    status_text = st.empty()

    # Step 1: Search PubMed
    log.append({"type": "info", "message": f"🔍 Searching PubMed: {query}"})
    status_text.text("Searching PubMed...")

    try:
        pmids = searcher.search(
            query=query,
            max_results=batch_size,
            year_min=year_min,
            year_max=year_max,
            random_offset=random_offset,
        )
        log.append({"type": "success", "message": f"Found {len(pmids)} papers"})
    except Exception as e:
        log.append({"type": "error", "message": f"PubMed search failed: {e}"})
        st.rerun()
        return

    if not pmids:
        log.append({"type": "warning", "message": "No papers found matching query"})
        st.rerun()
        return

    # Step 2: Process each paper
    papers_ingested = 0
    protocols_skipped = 0
    candidates_extracted = 0

    for i, pmid in enumerate(pmids):
        progress = (i + 1) / len(pmids)
        progress_bar.progress(progress)
        status_text.text(f"Processing paper {i + 1} of {len(pmids)}...")

        # Fetch metadata
        log.append({"type": "info", "message": f"📄 [{i+1}/{len(pmids)}] PMID: {pmid}"})

        metadata = searcher.fetch_paper_metadata(pmid)
        if not metadata:
            log.append({"type": "warning", "message": f"  ↳ Could not fetch metadata"})
            continue

        log.append({"type": "info", "message": f"  ↳ Title: {metadata.title[:60]}..."})

        # Check for protocol
        is_protocol, matched_pattern = eligibility_filter.is_protocol_paper(
            metadata.title, metadata.abstract
        )

        if is_protocol:
            log.append({
                "type": "warning",
                "message": f"  ↳ SKIPPED: Protocol paper (matched: {matched_pattern})"
            })
            protocols_skipped += 1
            continue

        # Ingest via API
        try:
            source = client.fetch_by_pmid(pmid)
            source_id = source.get("id")
            log.append({"type": "success", "message": f"  ↳ Ingested: {source_id}"})
            papers_ingested += 1
        except APIError as e:
            log.append({"type": "error", "message": f"  ↳ Ingestion failed: {e}"})
            continue
        except Exception as e:
            log.append({"type": "error", "message": f"  ↳ Ingestion failed: {e}"})
            continue

        # Extract candidates
        try:
            result = client.extract_candidates(source_id, min_terms=min_terms)
            count = len(result.get("candidates", []))
            log.append({"type": "success", "message": f"  ↳ Extracted {count} candidates"})
            candidates_extracted += count
        except Exception as e:
            log.append({"type": "error", "message": f"  ↳ Extraction failed: {e}"})

    progress_bar.progress(1.0)
    status_text.text("Complete!")

    # Summary
    log.append({"type": "info", "message": "─" * 40})
    log.append({"type": "success", "message": f"✅ INGESTION COMPLETE"})
    log.append({"type": "info", "message": f"Papers ingested: {papers_ingested}"})
    log.append({"type": "info", "message": f"Protocols skipped: {protocols_skipped}"})
    log.append({"type": "info", "message": f"Candidates extracted: {candidates_extracted}"})

    st.rerun()


def render_review_queue():
    """Render the review queue page."""
    client = ReviewAPIClient()

    st.title("📋 Review Queue")

    # Refresh queue
    try:
        queue_data = client.get_pending_queue(limit=100)
        candidates = queue_data.get("candidates", [])
        total = queue_data.get("total", len(candidates))
        st.session_state.candidates = candidates
    except Exception as e:
        st.error(f"Failed to fetch queue: {e}")
        return

    st.markdown(f"**{total} candidates pending review**")

    st.divider()

    if not candidates:
        st.info("No pending candidates. Run ingestion to add papers.")
        if st.button("Go to Ingest"):
            st.session_state.page = "ingest"
            st.rerun()
        return

    # Reviewer ID check
    if not st.session_state.reviewer_id:
        st.warning("Please set your Reviewer ID on the Home page first.")
        return

    # Start review button
    if st.button("🚀 Start Reviewing", type="primary", use_container_width=True):
        st.session_state.current_index = 0
        st.session_state.page = "review"
        st.rerun()

    st.divider()

    # Preview list of candidates
    st.markdown("### Preview (first 10)")
    for i, c in enumerate(candidates[:10]):
        cid = c.get("candidate_id") or c.get("id")
        st.markdown(f"**{i+1}.** `{cid[:8]}...`")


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
        if st.button("← Back to Queue"):
            st.session_state.page = "review_queue"
            st.rerun()
        return

    # Header with progress
    col1, col2 = st.columns([3, 1])
    with col1:
        st.markdown(f"### Candidate {current_index + 1} of {len(candidates)}")
    with col2:
        if st.button("← Back to Queue"):
            st.session_state.page = "review_queue"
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


def main():
    """Main application entry point."""
    init_session_state()
    render_sidebar()

    # Route to appropriate page
    if st.session_state.page == "home":
        render_home()
    elif st.session_state.page == "ingest":
        render_ingest_page()
    elif st.session_state.page == "review_queue":
        render_review_queue()
    elif st.session_state.page == "review":
        render_review_page()


if __name__ == "__main__":
    main()
