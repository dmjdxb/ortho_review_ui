"""
Approval Form Component.

GOVERNANCE:
- Collect explicit human input
- Validate singular condition_id
- NO auto-fill or suggestions
"""

from typing import Optional, Tuple

import streamlit as st

from config import CLAIM_TYPES


def validate_condition_id(condition_id: str) -> Tuple[bool, str]:
    """
    Validate that condition_id is singular.

    GOVERNANCE:
    - No commas, semicolons, slashes, or pipes
    - Must be non-empty
    """
    if not condition_id or not condition_id.strip():
        return False, "Condition ID is required"

    forbidden_chars = [",", ";", "/", "|"]
    for char in forbidden_chars:
        if char in condition_id:
            return False, f"Condition must be singular (no '{char}' allowed)"

    return True, ""


def render_approval_form(
    candidate_id: str,
    reviewer_id: str,
) -> Optional[dict]:
    """
    Render approval form and return data if submitted.

    GOVERNANCE:
    - All fields require explicit human input
    - NO auto-approval
    - NO suggested values for condition
    """
    st.markdown("### Approve Claim")

    with st.form(key=f"approval_form_{candidate_id}"):
        # Condition ID input
        st.markdown("**Condition ID** (singular, no commas)")
        condition_id = st.text_input(
            "Condition ID",
            placeholder="e.g., knee_osteoarthritis",
            label_visibility="collapsed",
        )

        # Claim type selection
        st.markdown("**Claim Type**")
        claim_type = st.radio(
            "Select claim type",
            options=CLAIM_TYPES,
            index=0,
            label_visibility="collapsed",
        )

        # Optional reason
        st.markdown("**Reason** (optional)")
        reason = st.text_area(
            "Reason for approval",
            placeholder="Optional notes about this approval...",
            label_visibility="collapsed",
            height=80,
        )

        # Submit buttons
        col1, col2 = st.columns(2)
        with col1:
            submitted = st.form_submit_button(
                "Submit Approval",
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
            # Validate condition_id
            is_valid, error_msg = validate_condition_id(condition_id)

            if not is_valid:
                st.error(error_msg)
                return None

            return {
                "action": "approve",
                "candidate_id": candidate_id,
                "condition_id": condition_id.strip(),
                "claim_type": claim_type,
                "reviewer_id": reviewer_id,
                "reason": reason.strip() if reason else None,
            }

    return None
