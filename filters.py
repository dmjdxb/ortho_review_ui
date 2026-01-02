"""
Eligibility Filter — Protocol/Methods Paper Detection.

GOVERNANCE:
- Pattern matching ONLY
- NO semantic analysis
- NO LLM-based decisions
- Fail closed (if uncertain, skip)
"""

import re
from typing import Optional, Tuple


# Patterns that indicate a protocol/methods paper (NOT a results paper)
PROTOCOL_PATTERNS = [
    r"\bprotocol\b",
    r"\bstudy\s+protocol\b",
    r"\btrial\s+protocol\b",
    r"\bdesign\s+of\s+a\s+trial\b",
    r"\bmethodology\b",
    r"\bwill\s+evaluate\b",
    r"\bis\s+designed\s+to\b",
    r"\bplanned\b",
    r"\bfeasibility\b",
    r"\bpilot\s+protocol\b",
]


class EligibilityFilter:
    """
    Filter out protocol/methods papers using regex patterns.

    GOVERNANCE:
    - Regex matching ONLY
    - NO semantic inference
    - NO LLM analysis
    """

    def __init__(self):
        # Compile patterns for efficiency
        self.compiled_patterns = [
            (pattern, re.compile(pattern, re.IGNORECASE))
            for pattern in PROTOCOL_PATTERNS
        ]

    def is_protocol_paper(
        self, title: str, abstract: str
    ) -> Tuple[bool, Optional[str]]:
        """
        Check if a paper is a protocol/methods paper.

        Args:
            title: Paper title
            abstract: Paper abstract

        Returns:
            (is_protocol, matched_pattern) tuple
            - is_protocol: True if paper should be skipped
            - matched_pattern: The pattern that matched, or None

        GOVERNANCE:
        - Pattern matching only
        - NO semantic analysis
        """
        combined_text = f"{title} {abstract}"

        for pattern_str, compiled_pattern in self.compiled_patterns:
            if compiled_pattern.search(combined_text):
                return True, pattern_str

        return False, None
