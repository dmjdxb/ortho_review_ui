"""
PubMed Search Module.

GOVERNANCE:
- Use E-utilities API only
- NO topic invention
- Queries must be broad/neutral
- Return raw PMIDs, no filtering here
"""

import random
from dataclasses import dataclass
from typing import Optional

import requests


@dataclass
class PubMedPaper:
    """Basic paper metadata from PubMed."""

    pmid: str
    title: str
    abstract: str
    journal: Optional[str] = None
    year: Optional[int] = None


class PubMedSearcher:
    """
    Search PubMed for papers using E-utilities.

    GOVERNANCE:
    - Returns raw search results only
    - NO semantic filtering
    - NO topic invention
    """

    def __init__(self, api_key: Optional[str] = None):
        self.base_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
        self.api_key = api_key

    def search(
        self,
        query: str,
        max_results: int = 10,
        year_min: int = 2020,
        year_max: int = 2026,
        random_offset: bool = True,
    ) -> list[str]:
        """
        Search PubMed and return PMIDs.

        Args:
            query: Search query
            max_results: Maximum number of PMIDs to return
            year_min: Minimum publication year
            year_max: Maximum publication year
            random_offset: If True, randomize starting position

        Returns:
            List of PMIDs (strings)
        """
        # Build date filter
        date_filter = f"{year_min}:{year_max}[pdat]"
        full_query = f"({query}) AND {date_filter}"

        # First, get total count
        search_url = f"{self.base_url}/esearch.fcgi"
        params = {
            "db": "pubmed",
            "term": full_query,
            "retmode": "json",
            "retmax": 0,
        }
        if self.api_key:
            params["api_key"] = self.api_key

        response = requests.get(search_url, params=params, timeout=30.0)
        response.raise_for_status()
        data = response.json()

        total_count = int(data.get("esearchresult", {}).get("count", 0))

        if total_count == 0:
            return []

        # Calculate offset
        offset = 0
        if random_offset and total_count > max_results:
            max_offset = min(total_count - max_results, 500)
            offset = random.randint(0, max_offset)

        # Fetch PMIDs
        params["retmax"] = max_results
        params["retstart"] = offset

        response = requests.get(search_url, params=params, timeout=30.0)
        response.raise_for_status()
        data = response.json()

        pmids = data.get("esearchresult", {}).get("idlist", [])
        return pmids

    def fetch_paper_metadata(self, pmid: str) -> Optional[PubMedPaper]:
        """
        Fetch paper metadata (title, abstract) for eligibility filtering.
        """
        fetch_url = f"{self.base_url}/efetch.fcgi"
        params = {
            "db": "pubmed",
            "id": pmid,
            "rettype": "xml",
            "retmode": "xml",
        }
        if self.api_key:
            params["api_key"] = self.api_key

        try:
            response = requests.get(fetch_url, params=params, timeout=30.0)
            response.raise_for_status()
        except requests.RequestException:
            return None

        return self._parse_pubmed_xml(response.text, pmid)

    def _parse_pubmed_xml(self, xml_content: str, pmid: str) -> Optional[PubMedPaper]:
        """Parse PubMed XML to extract title and abstract."""
        import xml.etree.ElementTree as ET

        try:
            root = ET.fromstring(xml_content)
        except ET.ParseError:
            return None

        article = root.find(".//PubmedArticle")
        if article is None:
            return None

        # Extract title
        title_elem = article.find(".//ArticleTitle")
        title = title_elem.text if title_elem is not None and title_elem.text else ""

        # Extract abstract
        abstract_parts = []
        for abstract_text in article.findall(".//Abstract/AbstractText"):
            label = abstract_text.get("Label", "")
            text = abstract_text.text or ""
            if label:
                abstract_parts.append(f"{label}: {text}")
            else:
                abstract_parts.append(text)
        abstract = "\n\n".join(abstract_parts)

        # Extract journal
        journal_elem = article.find(".//Journal/Title")
        journal = (
            journal_elem.text if journal_elem is not None and journal_elem.text else None
        )

        # Extract year
        year_elem = article.find(".//PubDate/Year")
        year = None
        if year_elem is not None and year_elem.text:
            try:
                year = int(year_elem.text)
            except ValueError:
                pass

        if not title:
            return None

        return PubMedPaper(
            pmid=pmid,
            title=title,
            abstract=abstract,
            journal=journal,
            year=year,
        )
