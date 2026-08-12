"""
Company / ticker extraction from free-text news.

Strategy (cheap, deterministic, no network calls):
1. Cashtag regex (`$AAPL`) — high precision, common in financial text.
2. Gazetteer match — a curated company-name → ticker map for the tracked
   universe (extendable at runtime via `register_company`), matched against
   word boundaries in the text.
3. Optional spaCy NER pass (`en_core_web_sm`) to pull `ORG` entities and
   fuzzy-match them against the gazetteer, if spaCy + the model are
   installed. This is best-effort: if unavailable, steps 1–2 alone still
   satisfy the "extract companies and tickers" requirement for the tracked
   universe.
"""
import re

from app.core.logging import get_logger

logger = get_logger(__name__)

CASHTAG_RE = re.compile(r"\$([A-Z]{1,5})\b")

# Seed gazetteer covering common large-caps; extend via register_company() or
# by loading a larger reference dataset (e.g. NASDAQ listed-company file) at
# startup for full-universe coverage.
DEFAULT_GAZETTEER: dict[str, str] = {
    "apple": "AAPL",
    "apple inc": "AAPL",
    "microsoft": "MSFT",
    "microsoft corp": "MSFT",
    "alphabet": "GOOGL",
    "google": "GOOGL",
    "amazon": "AMZN",
    "amazon.com": "AMZN",
    "tesla": "TSLA",
    "nvidia": "NVDA",
    "meta platforms": "META",
    "meta": "META",
    "facebook": "META",
    "netflix": "NFLX",
    "berkshire hathaway": "BRK.B",
    "jpmorgan": "JPM",
    "jpmorgan chase": "JPM",
    "johnson & johnson": "JNJ",
    "visa": "V",
    "walmart": "WMT",
    "exxon mobil": "XOM",
    "exxonmobil": "XOM",
    "intel": "INTC",
    "amd": "AMD",
    "advanced micro devices": "AMD",
    "coca-cola": "KO",
    "pfizer": "PFE",
    "disney": "DIS",
    "salesforce": "CRM",
    "oracle": "ORCL",
    "adobe": "ADBE",
    "paypal": "PYPL",
    "boeing": "BA",
    "goldman sachs": "GS",
}


class TickerExtractor:
    def __init__(self, gazetteer: dict[str, str] | None = None):
        self.gazetteer = {k.lower(): v.upper() for k, v in (gazetteer or DEFAULT_GAZETTEER).items()}
        self._spacy_nlp = None
        self._spacy_load_attempted = False

    def register_company(self, name: str, ticker: str) -> None:
        self.gazetteer[name.lower()] = ticker.upper()

    def _lazy_load_spacy(self):
        if self._spacy_load_attempted:
            return
        self._spacy_load_attempted = True
        try:
            import spacy

            self._spacy_nlp = spacy.load("en_core_web_sm")
            logger.info("Loaded spaCy en_core_web_sm for company NER")
        except Exception as exc:  # noqa: BLE001
            logger.info("spaCy NER unavailable, using gazetteer + cashtag extraction only: %s", exc)
            self._spacy_nlp = None

    def extract(self, text: str) -> tuple[list[str], list[str]]:
        """Returns (tickers, company_names) found in `text`, deduplicated."""
        if not text:
            return [], []

        tickers: set[str] = set(CASHTAG_RE.findall(text))
        companies: set[str] = set()

        lowered = text.lower()
        for name, ticker in self.gazetteer.items():
            if re.search(rf"\b{re.escape(name)}\b", lowered):
                tickers.add(ticker)
                companies.add(name.title())

        self._lazy_load_spacy()
        if self._spacy_nlp is not None:
            doc = self._spacy_nlp(text[:5000])  # cap length for latency
            for ent in doc.ents:
                if ent.label_ == "ORG":
                    key = ent.text.lower().strip()
                    if key in self.gazetteer:
                        tickers.add(self.gazetteer[key])
                        companies.add(ent.text)

        return sorted(tickers), sorted(companies)
