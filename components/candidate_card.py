"""
Candidate Card Component.

GOVERNANCE:
- Display VERBATIM text only
- NO modification of claim text
- NO interpretation or summarization
"""

from typing import Any

import streamlit as st


def render_candidate_card(candidate: dict[str, Any], source: dict[str, Any]) -> None:
    """
    Display candidate information verbatim.

    GOVERNANCE:
    - Text is displayed exactly as stored
    - NO paraphrasing or summarization
    - NO scoring or ranking indicators
    """
    # Paper metadata
    col1, col2 = st.columns([1, 3])

    with col1:
        st.markdown("**PMID**")
        st.markdown("**Title**")
        st.markdown("**Journal**")
        st.markdown("**Year**")

    with col2:
        st.markdown(f"`{source.get('pmid', 'N/A')}`")
        st.markdown(source.get("title", "N/A"))
        st.markdown(source.get("journal", "N/A"))
        st.markdown(str(source.get("publication_year", "N/A")))

    st.divider()

    # Section info
    section = candidate.get("section_name", "Unknown")
    st.markdown(f"**Section:** {section}")

    # Verbatim claim text - displayed in quote block
    st.markdown("### Claim Text")
    sentence = candidate.get("sentence_text", "")

    # Display in a styled container
    st.markdown(
        f"""
        <div style="
            background-color: #f8f9fa;
            border-left: 4px solid #0066CC;
            padding: 16px 20px;
            margin: 10px 0;
            font-size: 1.1em;
            line-height: 1.6;
            color: #1a1a1a;
        ">
            {sentence}
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.divider()

    # Detected terms as chips
    terms = candidate.get("detected_terms", [])
    if terms:
        st.markdown("**Detected Terms:**")
        term_html = " ".join(
            [
                f'<span style="background-color: #e3f2fd; color: #1565c0; '
                f'padding: 4px 12px; border-radius: 16px; margin-right: 8px; '
                f'font-size: 0.9em;">{term}</span>'
                for term in terms
            ]
        )
        st.markdown(term_html, unsafe_allow_html=True)
    else:
        st.markdown("**Detected Terms:** None")
