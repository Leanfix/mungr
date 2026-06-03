"""
Data sources — the pluggable edge of the skeleton.

This is the point of shipping a skeleton instead of a finished tool: the screener
and the lenses read from a `DataSource`, not from a hard-coded file. You bring
your own connections — SEC EDGAR, a quotes vendor, a transcript feed, an existing
factor library — and wire them in behind one small interface. The rest of the
harness (ranking, flags, bridge, gates) does not change.

A real setup usually merges several sources: a universe from one place,
fundamentals from another, quotes from a third. `MergedSource` shows that shape.
The bundled `LocalJSONSource` reads the synthetic demo file so everything runs
offline.
"""
from __future__ import annotations
import json
import os
from pathlib import Path
from typing import Protocol, runtime_checkable

DEFAULT_PATH = Path(__file__).resolve().parent.parent / "data" / "universe.json"


@runtime_checkable
class DataSource(Protocol):
    """Implement these two methods and the whole harness works on your data."""
    name: str

    def universe(self) -> list[dict]:
        """Return the names to consider, each a dict of fields the screener uses."""
        ...

    def fundamentals(self, ticker: str) -> dict:
        """Return one name's fields (for a single-ticker DD)."""
        ...


class LocalJSONSource:
    """Default. Reads the committed synthetic universe. Swap this out first."""
    name = "local-json"

    def __init__(self, path: Path = DEFAULT_PATH):
        self._companies = json.loads(Path(path).read_text())["companies"]
        self._by_ticker = {c["ticker"]: c for c in self._companies}

    def universe(self) -> list[dict]:
        return list(self._companies)

    def fundamentals(self, ticker: str) -> dict:
        return self._by_ticker[ticker]


class MergedSource:
    """Compose sources: universe from one, fundamentals from another. This is how
    you connect a screener API to a separate filings/quotes feed."""
    name = "merged"

    def __init__(self, universe_source: DataSource, fundamentals_source: DataSource):
        self._u = universe_source
        self._f = fundamentals_source

    def universe(self) -> list[dict]:
        return self._u.universe()

    def fundamentals(self, ticker: str) -> dict:
        return self._f.fundamentals(ticker)


# --------------------------------------------------------------------------- #
# Adapter stubs — the seams where you plug in real connections. Each documents
# the shape and where credentials go; none is implemented (that is your half).
# --------------------------------------------------------------------------- #
class SECCompanyFactsSource:
    """SEC EDGAR companyfacts → fundamentals. Free, no key, needs a user agent.

    Set SEC_USER_AGENT="Your Name you@email" and fetch
    https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json, then map the XBRL
    tags onto the field names the screener expects (revenue, op_income, goodwill…).
    """
    name = "sec-companyfacts"

    def __init__(self):
        self.user_agent = os.environ.get("SEC_USER_AGENT", "")

    def universe(self) -> list[dict]:
        raise NotImplementedError("Map EDGAR submissions to a universe here.")

    def fundamentals(self, ticker: str) -> dict:
        raise NotImplementedError("Fetch + map companyfacts XBRL here.")


class ScreenerAPISource:
    """An external screener or your own factor library → the universe + metrics.

    This is where a paid data feed or an in-house quant pipeline connects. Read
    your key from the environment; return rows in the field shape the screener uses.
    """
    name = "screener-api"

    def __init__(self):
        self.api_key = os.environ.get("SCREENER_API_KEY", "")

    def universe(self) -> list[dict]:
        raise NotImplementedError("Call your screener/factor source here.")

    def fundamentals(self, ticker: str) -> dict:
        raise NotImplementedError("Return one row from your screener here.")


def default_source() -> DataSource:
    return LocalJSONSource()
