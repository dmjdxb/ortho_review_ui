"""
API Client for Ortho Evidence Ingestion Service.

GOVERNANCE:
- Stateless HTTP client
- No caching
- No interpretation of responses
"""

from typing import Any, Optional

import requests

from config import get_settings


class APIError(Exception):
    """Error from ingestion service."""

    pass


class ReviewAPIClient:
    """
    HTTP client for ingestion service.

    GOVERNANCE:
    - Pass-through only
    - No data modification
    - No caching
    """

    def __init__(self, base_url: Optional[str] = None):
        settings = get_settings()
        self.base_url = base_url or settings.ingestion_service_url
        self.timeout = 30.0

    def health_check(self) -> bool:
        """Check if ingestion service is healthy."""
        try:
            response = requests.get(
                f"{self.base_url}/health",
                timeout=10.0,
            )
            return response.status_code == 200
        except requests.RequestException:
            return False

    def fetch_by_pmid(self, pmid: str) -> dict[str, Any]:
        """
        Fetch a source document by PMID.

        POST /v1/sources/fetch/pmid
        """
        response = requests.post(
            f"{self.base_url}/v1/sources/fetch/pmid",
            json={"pmid": pmid},
            timeout=60.0,  # Longer timeout for fetching
        )
        if response.status_code == 404:
            raise APIError(f"Source with PMID {pmid} not found")
        response.raise_for_status()
        return response.json()

    def extract_candidates(
        self, source_id: str, min_terms: int = 1
    ) -> dict[str, Any]:
        """
        Extract claim candidates from a source.

        POST /v1/candidates/extract
        """
        response = requests.post(
            f"{self.base_url}/v1/candidates/extract",
            json={"source_id": source_id, "min_terms": min_terms},
            timeout=60.0,
        )
        response.raise_for_status()
        return response.json()

    def get_pending_queue(self, limit: int = 50) -> dict[str, Any]:
        """
        Get pending candidates for review.

        GET /v1/candidates/queue
        """
        response = requests.get(
            f"{self.base_url}/v1/candidates/queue",
            params={"limit": limit},
            timeout=self.timeout,
        )
        response.raise_for_status()
        return response.json()

    def get_candidate(self, candidate_id: str) -> dict[str, Any]:
        """
        Get a single candidate by ID.

        GET /v1/candidates/{candidate_id}
        """
        response = requests.get(
            f"{self.base_url}/v1/candidates/{candidate_id}",
            timeout=self.timeout,
        )
        if response.status_code == 404:
            raise APIError(f"Candidate {candidate_id} not found")
        response.raise_for_status()
        return response.json()

    def get_source(self, source_id: str) -> dict[str, Any]:
        """
        Get a source document by ID.

        GET /v1/sources/{source_id}
        """
        response = requests.get(
            f"{self.base_url}/v1/sources/{source_id}",
            timeout=self.timeout,
        )
        if response.status_code == 404:
            raise APIError(f"Source {source_id} not found")
        response.raise_for_status()
        return response.json()

    def approve(
        self,
        candidate_id: str,
        condition_id: str,
        claim_type: str,
        reviewer_id: str,
        reason: Optional[str] = None,
    ) -> dict[str, Any]:
        """
        Approve a claim candidate.

        POST /v1/review/{candidate_id}/approve

        GOVERNANCE:
        - Requires explicit human reviewer_id
        - Requires singular condition_id
        """
        payload = {
            "condition_id": condition_id,
            "claim_type": claim_type,
            "reviewer_id": reviewer_id,
        }
        if reason:
            payload["reason"] = reason

        response = requests.post(
            f"{self.base_url}/v1/review/{candidate_id}/approve",
            json=payload,
            timeout=self.timeout,
        )

        if response.status_code == 422:
            data = response.json()
            raise APIError(f"Governance violation: {data.get('detail')}")
        if response.status_code == 400:
            data = response.json()
            raise APIError(f"Bad request: {data.get('detail')}")

        response.raise_for_status()
        return response.json()

    def reject(
        self,
        candidate_id: str,
        reviewer_id: str,
        reason: str,
    ) -> dict[str, Any]:
        """
        Reject a claim candidate.

        POST /v1/review/{candidate_id}/reject

        GOVERNANCE:
        - Requires explicit human reviewer_id
        - Requires mandatory reason (min 10 chars)
        """
        payload = {
            "reviewer_id": reviewer_id,
            "reason": reason,
        }

        response = requests.post(
            f"{self.base_url}/v1/review/{candidate_id}/reject",
            json=payload,
            timeout=self.timeout,
        )

        if response.status_code == 422:
            data = response.json()
            raise APIError(f"Governance violation: {data.get('detail')}")
        if response.status_code == 400:
            data = response.json()
            raise APIError(f"Bad request: {data.get('detail')}")

        response.raise_for_status()
        return response.json()
