"""FinPulse Context MCP Server (Model Context Protocol JSON-RPC 2.0 over stdio).

Exposes 4 audited Gold Lakehouse tools with mandatory filing citations so AI assistants
(Antigravity, Claude Desktop, Cursor) query verified multi-market financial data with 0%
hallucination. Run via: `uv run finpulse-mcp`.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from lakehouse.serving_schema import DashboardPayloadContract

DEFAULT_PAYLOAD_PATH = (
    Path(__file__).resolve().parent.parent / "dashboard" / "data" / "finpulse_payload.json"
)
MCP_PROTOCOL_VERSION = "2024-11-05"

TOOL_DEFINITIONS: list[dict[str, Any]] = [
    {
        "name": "get_company_financials",
        "description": (
            "Return audited multi-year annual or quarterly financial metrics, growth rates, "
            "ratios, health score, and filing citations for a US or VN30 ticker."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "ticker": {
                    "type": "string",
                    "description": "Stock ticker (e.g. AAPL, MSFT, FPT, VCB)",
                },
                "period_type": {
                    "type": "string",
                    "enum": ["ANNUAL", "QUARTERLY"],
                    "default": "ANNUAL",
                },
                "limit": {"type": "integer", "minimum": 1, "maximum": 12, "default": 5},
            },
            "required": ["ticker"],
        },
    },
    {
        "name": "compare_peers",
        "description": (
            "Compare 2 to 6 US and/or VN30 companies apples-to-apples using USD-normalized "
            "scale, margins, ROE, leverage, Financial Health Score, and restatement counts."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "tickers": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 2,
                    "maxItems": 6,
                    "description": "Tickers to compare (e.g. ['FPT', 'MSFT'] or ['VCB', 'JPM'])",
                }
            },
            "required": ["tickers"],
        },
    },
    {
        "name": "audit_restatements",
        "description": (
            "Audit bitemporal accounting restatements (As-Reported vs As-Restated) with both "
            "initial and revised filing dates, accession numbers, delta %, and severity."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "ticker": {"type": "string", "description": "Optional ticker filter"},
                "severity": {
                    "type": "string",
                    "enum": ["", "MINOR", "MODERATE", "MATERIAL"],
                    "default": "",
                },
                "limit": {"type": "integer", "minimum": 1, "maximum": 50, "default": 15},
            },
        },
    },
    {
        "name": "screen_financial_health",
        "description": (
            "Screen US and VN30 companies by audited Financial Health Score, ROE, and leverage."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "market": {"type": "string", "enum": ["ALL", "US", "VN"], "default": "ALL"},
                "min_health_score": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": 100,
                    "default": 70,
                },
                "min_roe_pct": {"type": "number"},
                "max_debt_to_equity": {"type": "number"},
            },
        },
    },
]


class FinPulseContextService:
    """Grounded query engine serving audited Gold Marts with deterministic filing citations."""

    def __init__(self, payload: DashboardPayloadContract) -> None:
        self.payload = payload
        self._peer_by_ticker = {p.ticker.upper(): p for p in payload.peer_comparison}

    @classmethod
    def from_payload_file(cls, path: Path = DEFAULT_PAYLOAD_PATH) -> FinPulseContextService:
        if not path.exists():
            raise FileNotFoundError(
                f"Gold payload not found at {path}. Run `uv run finpulse-build` first."
            )
        contract = DashboardPayloadContract.model_validate_json(path.read_text(encoding="utf-8"))
        return cls(contract)

    def get_company_financials(
        self,
        ticker: str,
        period_type: str = "ANNUAL",
        limit: int = 5,
    ) -> dict[str, Any]:
        tkr = ticker.strip().upper()
        peer = self._peer_by_ticker.get(tkr)
        if not peer:
            return {
                "error": f"Ticker '{tkr}' not found.",
                "available_tickers": sorted(self._peer_by_ticker.keys()),
            }

        series_map = (
            self.payload.annual_series_by_ticker
            if period_type.upper() == "ANNUAL"
            else self.payload.quarterly_series_by_ticker
        )
        history = [p.model_dump() for p in series_map.get(tkr, [])[-max(1, min(limit, 12)) :]]
        brief = self.payload.briefs_by_ticker.get(tkr)

        return {
            "ticker": peer.ticker,
            "company_name": peer.company_name,
            "market": peer.market,
            "accounting_standard": peer.accounting_standard,
            "currency": peer.currency,
            "fx_usd_vnd": self.payload.meta.fx_usd_vnd,
            "latest_snapshot": peer.model_dump(),
            "brief": brief.model_dump() if brief else None,
            "history": history,
            "citation": {
                "accession_number": peer.latest_accession_number,
                "filed_date": peer.latest_filed_date,
                "period_end": peer.latest_period_end,
                "accounting_standard": peer.accounting_standard,
                "data_contract_verified": True,
            },
        }

    def compare_peers(self, tickers: list[str]) -> dict[str, Any]:
        cleaned = [t.strip().upper() for t in tickers if t.strip()]
        found: list[dict[str, Any]] = []
        missing: list[str] = []
        for tkr in cleaned[:6]:
            peer = self._peer_by_ticker.get(tkr)
            if peer:
                found.append(
                    {
                        "ticker": peer.ticker,
                        "company_name": peer.company_name,
                        "market": peer.market,
                        "entity_type": peer.entity_type,
                        "accounting_standard": peer.accounting_standard,
                        "latest_fiscal_year": peer.latest_fiscal_year,
                        "revenue_usd_m": peer.revenue_usd_m,
                        "net_income_usd_m": peer.net_income_usd_m,
                        "free_cash_flow_usd_m": peer.free_cash_flow_usd_m,
                        "revenue_yoy_growth_pct": peer.revenue_yoy_growth_pct,
                        "gross_margin_pct": peer.gross_margin_pct,
                        "net_margin_pct": peer.net_margin_pct,
                        "roe_pct": peer.roe_pct,
                        "debt_to_equity": peer.debt_to_equity,
                        "financial_health_score": peer.financial_health_score,
                        "health_grade": peer.health_grade,
                        "total_restatements": peer.total_restatements,
                        "citation": (
                            f"{peer.latest_accession_number} (filed {peer.latest_filed_date})"
                        ),
                    }
                )
            else:
                missing.append(tkr)

        return {
            "fx_usd_vnd": self.payload.meta.fx_usd_vnd,
            "compared_count": len(found),
            "missing_tickers": missing,
            "peers": found,
        }

    def audit_restatements(
        self,
        ticker: str = "",
        severity: str = "",
        limit: int = 15,
    ) -> dict[str, Any]:
        tkr = ticker.strip().upper()
        sev = severity.strip().upper()
        rows = [
            r.model_dump()
            for r in self.payload.restatements
            if (not tkr or r.ticker.upper() == tkr) and (not sev or r.severity == sev)
        ]
        capped = rows[: max(1, min(limit, 50))]
        return {
            "total_matching_restatements": len(rows),
            "returned_count": len(capped),
            "filters": {"ticker": tkr or "ALL", "severity": sev or "ALL"},
            "restatements": capped,
        }

    def screen_financial_health(
        self,
        market: str = "ALL",
        min_health_score: int = 70,
        min_roe_pct: float | None = None,
        max_debt_to_equity: float | None = None,
    ) -> dict[str, Any]:
        mkt = market.strip().upper()
        matches: list[dict[str, Any]] = []
        for p in self.payload.peer_comparison:
            if mkt in {"US", "VN"} and p.market != mkt:
                continue
            if p.financial_health_score < min_health_score:
                continue
            if min_roe_pct is not None and (p.roe_pct is None or p.roe_pct < min_roe_pct):
                continue
            if max_debt_to_equity is not None and (
                p.debt_to_equity is None or p.debt_to_equity > max_debt_to_equity
            ):
                continue
            matches.append(
                {
                    "ticker": p.ticker,
                    "company_name": p.company_name,
                    "market": p.market,
                    "sector": p.sector,
                    "financial_health_score": p.financial_health_score,
                    "health_grade": p.health_grade,
                    "revenue_yoy_growth_pct": p.revenue_yoy_growth_pct,
                    "roe_pct": p.roe_pct,
                    "debt_to_equity": p.debt_to_equity,
                    "citation": f"{p.latest_accession_number} (filed {p.latest_filed_date})",
                }
            )
        matches.sort(
            key=lambda r: (r["financial_health_score"], r["roe_pct"] or -999.0),
            reverse=True,
        )
        return {
            "market": mkt,
            "matched_count": len(matches),
            "companies": matches,
        }

    def dispatch_tool(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        if name == "get_company_financials":
            return self.get_company_financials(
                ticker=str(arguments.get("ticker", "")),
                period_type=str(arguments.get("period_type", "ANNUAL")),
                limit=int(arguments.get("limit", 5)),
            )
        if name == "compare_peers":
            raw_tickers = arguments.get("tickers", [])
            tickers = [str(x) for x in raw_tickers] if isinstance(raw_tickers, list) else []
            return self.compare_peers(tickers=tickers)
        if name == "audit_restatements":
            return self.audit_restatements(
                ticker=str(arguments.get("ticker", "")),
                severity=str(arguments.get("severity", "")),
                limit=int(arguments.get("limit", 15)),
            )
        if name == "screen_financial_health":
            min_roe = arguments.get("min_roe_pct")
            max_dte = arguments.get("max_debt_to_equity")
            return self.screen_financial_health(
                market=str(arguments.get("market", "ALL")),
                min_health_score=int(arguments.get("min_health_score", 70)),
                min_roe_pct=float(min_roe) if min_roe is not None else None,
                max_debt_to_equity=float(max_dte) if max_dte is not None else None,
            )
        raise ValueError(f"Unknown MCP tool: {name}")


def handle_jsonrpc_message(
    service: FinPulseContextService,
    message: dict[str, Any],
) -> dict[str, Any] | None:
    """Process one MCP JSON-RPC 2.0 request and return the response envelope (or None for notif)."""
    req_id = message.get("id")
    method = str(message.get("method", ""))
    params = message.get("params") or {}

    if method == "notifications/initialized":
        return None

    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": MCP_PROTOCOL_VERSION,
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "finpulse-context-mcp", "version": "0.1.0"},
            },
        }

    if method == "tools/list":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {"tools": TOOL_DEFINITIONS},
        }

    if method == "tools/call":
        tool_name = str(params.get("name", ""))
        tool_args = params.get("arguments") or {}
        try:
            data = service.dispatch_tool(tool_name, tool_args)
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [
                        {"type": "text", "text": json.dumps(data, ensure_ascii=False, indent=2)}
                    ],
                    "isError": False,
                },
            }
        except Exception as exc:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": f"Tool execution error: {exc}"}],
                    "isError": True,
                },
            }

    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }


def main() -> None:
    """Run MCP JSON-RPC 2.0 server over stdin/stdout."""
    service = FinPulseContextService.from_payload_file()
    for line in sys.stdin:
        stripped = line.strip()
        if not stripped:
            continue
        try:
            msg = json.loads(stripped)
        except json.JSONDecodeError:
            err = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32700, "message": "Parse error"},
            }
            sys.stdout.write(json.dumps(err) + "\n")
            sys.stdout.flush()
            continue

        resp = handle_jsonrpc_message(service, msg)
        if resp is not None:
            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
