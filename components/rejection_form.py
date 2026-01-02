"""
Rejection Form Component.

GOVERNANCE:
- Collect explicit human input
- Require minimum 10 character reason
- NO auto-rejection
"""

from typing import Optional

import streamlit as st


MIN_REASON_LENGTH = 10


def render_rejection_form(
    candidate_id: str,
    reviewer_id: str,
) -> Optional[dict]:
    """
    Render rejection form and return data if submitted.

    GOVERNANCE:
    - Reason is MANDATORY (min 10 characters)
    - NO auto-rejection
    """
    st.markdown("### Reject Claim")

    with st.form(key=f"rejection_form_{candidate_id}"):
        # Reason input (mandatory)
        st.markdown(f"**Reason** (required, min {MIN_REASON_LENGTH} characters)")
        reason = st.text_area(
            "Reason for rejection",
            placeholder="e.g., Not a clinical claim - describes study methodology",
            label_visibility="collapsed",
            height=120,
        )

        # Character count feedback
        char_count = len(reason) if reason else 0
        if char_count >= MIN_REASON_LENGTH:
            st.success(f"Character count: {char_count}/{MIN_REASON_LENGTH} ✓")
        else:
            st.warning(f"Character count: {char_count}/{MIN_REASON_LENGTH}")

        # Submit buttons
        col1, col2 = st.columns(2)
        with col1:
            submitted = st.form_submit_button(
                "Submit Rejection",
                type="primary",
                use_container_width=True,
            )
        with col2:
            cancelled = st.form_submit_button(
                "Cancel",
                use_container_width=True,
            )

        if cancelled:
            return {"action": "cancel"}

        if submitted:
            # Validate reason length
            if char_count < MIN_REASON_LENGTH:
                st.error(
                    f"Reason must be at least {MIN_REASON_LENGTH} characters. "
                    f"Currently: {char_count}"
                )
                return None

            return {
                "action": "reject",
                "candidate_id": candidate_id,
                "reviewer_id": reviewer_id,
                "reason": reason.strip(),
            }

    return None
