"""
FinSage — Agent Core with built-in NLU
Implements PLAN → ACT → OBSERVE → REFLECT → RESPOND reasoning loop.
"""
import re
from typing import Dict, List, Optional, Any
from calculator import calculate_sip_returns, calculate_lumpsum_returns, format_indian_currency, format_compact_currency
from fund_tools import (
    search_funds_by_category, get_fund_nav, get_fund_performance,
    get_risk_ometer, get_fund_details, search_fund_by_name, search_all_funds,
    get_all_categories, get_category_display_name, get_fund_chart_data,
    ALL_FUNDS, CATEGORY_ALIASES
)
from market_tools import get_market_index, get_market_context

# ── INTENT PATTERNS ──
# Patterns are matched against the query; intents with higher scores win.
# INTENT_PRIORITY breaks ties — lower number = higher priority.
INTENT_PRIORITY = {
    "recommend_funds": 1,
    "sip_calculator": 2,
    "lumpsum_calculator": 2,
    "market_overview": 3,
    "fund_lookup": 3,
    "risk_check": 4,
    "deploy": 5,
    "set_profile": 9,   # lowest priority — only wins when nothing else matches
    "help": 8,
    "greeting": 10,
}

INTENT_PATTERNS = {
    "recommend_funds": [
        r"recommend", r"suggest", r"best\s+fund", r"top\s+fund", r"which\s+fund",
        r"good\s+fund", r"invest\s+in", r"where\s+(should|can)\s+i\s+invest",
        r"portfolio", r"pick", r"choose",
        # Investment planning patterns
        r"want\s+to\s+invest", r"plan", r"advice", r"advise",
        r"invest.*\d+.*year", r"invest.*year", r"invest.*\d+",
        r"\d+.*invest", r"get\s+me\s+a\s+plan", r"investment\s+plan",
        r"where\s+to\s+put", r"grow\s+my\s+money", r"wealth",
        r"start\s+invest", r"begin\s+invest", r"new\s+invest",
        r"mutual\s+fund",
    ],
    "sip_calculator": [
        r"sip\s+(calc|return|project|how\s+much)", r"calculate\s+sip",
        r"monthly\s+invest", r"sip\s+of\s+", r"sip\s+for\s+",
        r"if\s+i\s+invest.*month", r"systematic\s+investment",
        r"sip",
    ],
    "lumpsum_calculator": [
        r"lumpsum", r"lump\s+sum", r"one\s*time\s+invest", r"bulk\s+invest",
    ],
    "market_overview": [
        r"market", r"nifty", r"sensex", r"how.*market",
        r"bull", r"bear", r"today.*market", r"market.*today",
    ],
    "fund_lookup": [
        r"nav\s+of", r"details\s+(of|about|for)", r"tell\s+me\s+about",
        r"info\s+(on|about)", r"performance\s+of", r"how\s+is\s+\w+\s+fund",
        r"scheme\s+code", r"fund\s+name",
    ],
    "risk_check": [
        r"risk\s*(level|assess|check|ometer|o-meter)", r"volatile", r"risky",
        r"how\s+(safe|risky|volatile)",
    ],
    "deploy": [
        r"deploy", r"push\s+to\s+github", r"github", r"create\s+repo",
    ],
    "set_profile": [
        # Only match explicit profile-setting, not investment queries
        r"^my\s+(risk|budget|horizon|age|income)\s+(is|appetite)",
        r"^set\s+(my\s+)?(risk|budget|profile|horizon)",
        r"^i\s+am\s+\d+\s+year",
        r"^change\s+(my\s+)?(risk|budget|profile)",
        r"^update\s+(my\s+)?(risk|budget|profile)",
    ],
    "help": [
        r"^help$", r"what\s+can\s+you\s+do", r"how\s+to\s+use",
        r"features", r"commands",
    ],
    "greeting": [
        r"^(hi|hello|hey|namaste|good\s+(morning|afternoon|evening))$",
    ],
}

def _extract_amount(text: str) -> Optional[float]:
    """Extract Indian currency amount from text."""
    text = text.replace(",", "").replace("₹", "").replace("rs", "").replace("Rs", "")
    patterns = [
        (r"(\d+(?:\.\d+)?)\s*(?:cr|crore)", 1_00_00_000),
        (r"(\d+(?:\.\d+)?)\s*(?:l|lakh|lac)", 1_00_000),
        (r"(\d+(?:\.\d+)?)\s*(?:k|thousand)", 1_000),
        (r"(\d+(?:\.\d+)?)", 1),
    ]
    for pat, mult in patterns:
        m = re.search(pat, text, re.IGNORECASE)
        if m:
            return float(m.group(1)) * mult
    return None

def _extract_years(text: str) -> Optional[int]:
    m = re.search(r"(\d+)\s*(?:year|yr|y\b)", text, re.IGNORECASE)
    if m: return int(m.group(1))
    long = {"long term": 10, "long": 7, "medium term": 5, "medium": 5, "short term": 2, "short": 2}
    for k, v in long.items():
        if k in text.lower(): return v
    return None

def _extract_rate(text: str) -> Optional[float]:
    m = re.search(r"(\d+(?:\.\d+)?)\s*%", text)
    if m: return float(m.group(1))
    return None

def _extract_category(text: str) -> Optional[str]:
    text_l = text.lower()
    for alias, cat in sorted(CATEGORY_ALIASES.items(), key=lambda x: -len(x[0])):
        if alias in text_l:
            return cat
    return None

def _extract_risk(text: str) -> Optional[str]:
    text_l = text.lower()
    mapping = {
        "very high": "Very High", "high": "High", "moderately high": "Moderately High",
        "moderate": "Moderate", "low to moderate": "Low to Moderate", "low": "Low",
        "aggressive": "Very High", "conservative": "Low to Moderate", "safe": "Low",
        "balanced": "Moderate",
    }
    for k, v in sorted(mapping.items(), key=lambda x: -len(x[0])):
        if k in text_l: return v
    return None


class FinSageAgent:
    """Autonomous financial advisor agent with multi-step reasoning."""

    def __init__(self):
        self.user_profile = {
            "risk_appetite": None,
            "investment_horizon": None,
            "monthly_budget": None,
            "goal": None,
        }
        self.conversation_history = []

    def _classify_intent(self, query: str) -> str:
        q = query.lower().strip()
        scores = {}
        for intent, patterns in INTENT_PATTERNS.items():
            score = sum(1 for p in patterns if re.search(p, q, re.IGNORECASE))
            if score > 0:
                scores[intent] = score

        if not scores:
            # Fallback: if query has an amount + years, treat as investment advice
            if _extract_amount(query) and _extract_years(query):
                return "recommend_funds"
            return "general"

        # Break ties using priority (lower = higher priority)
        max_score = max(scores.values())
        top_intents = [i for i, s in scores.items() if s == max_score]
        if len(top_intents) == 1:
            return top_intents[0]

        # Multiple intents tied — use priority
        return min(top_intents, key=lambda i: INTENT_PRIORITY.get(i, 99))

    def process_query(self, query: str) -> str:
        """Main entry point — implements the agentic reasoning loop."""
        self.conversation_history.append({"role": "user", "content": query})
        intent = self._classify_intent(query)

        handlers = {
            "recommend_funds": self._handle_recommend,
            "sip_calculator": self._handle_sip,
            "lumpsum_calculator": self._handle_lumpsum,
            "market_overview": self._handle_market,
            "fund_lookup": self._handle_fund_lookup,
            "risk_check": self._handle_risk_check,
            "deploy": self._handle_deploy,
            "set_profile": self._handle_set_profile,
            "help": self._handle_help,
            "greeting": self._handle_greeting,
        }

        handler = handlers.get(intent, self._handle_general)
        response = handler(query)
        self.conversation_history.append({"role": "assistant", "content": response})
        return response

    def _handle_greeting(self, query: str) -> str:
        return (
            "🙏 **Namaste! I'm FinSage** — your AI Financial Advisor for Indian markets.\n\n"
            "I can help you with:\n"
            "• 📊 **Fund Recommendations** — \"Recommend large cap funds for ₹10K SIP\"\n"
            "• 💰 **SIP Calculator** — \"Calculate SIP of ₹5000/month for 10 years\"\n"
            "• 📈 **Market Overview** — \"How is the market today?\"\n"
            "• 🔍 **Fund Lookup** — \"Tell me about Mirae Asset Large Cap\"\n"
            "• ⚖️ **Risk Assessment** — \"Is mid cap fund safe for me?\"\n"
            "• 🚀 **Deploy to GitHub** — \"Deploy the bot to GitHub\"\n\n"
            "What would you like to explore today?"
        )

    def _handle_help(self, query: str) -> str:
        return self._handle_greeting(query)

    def _handle_recommend(self, query: str) -> str:
        # PLAN: Extract category, amount, horizon, risk
        category = _extract_category(query)
        amount = _extract_amount(query)
        years = _extract_years(query) or self.user_profile.get("investment_horizon") or 5
        risk = _extract_risk(query) or self.user_profile.get("risk_appetite")
        if amount: self.user_profile["monthly_budget"] = amount
        if years: self.user_profile["investment_horizon"] = years
        if not amount:
            amount = self.user_profile.get("monthly_budget") or 10000

        # ── STEP 1: BUILD ASSET ALLOCATION ──
        # Determine equity/debt split based on horizon + risk
        if years <= 1:
            equity_pct, debt_pct = 0, 100
            alloc_rationale = "Very short horizon — 100% debt/liquid for capital safety."
        elif years <= 2:
            equity_pct, debt_pct = 20, 80
            alloc_rationale = "Short horizon — mostly debt with small equity exposure."
        elif years <= 3:
            equity_pct, debt_pct = 40, 60
            alloc_rationale = "Medium-short horizon — balanced tilt toward debt."
        elif years <= 5:
            equity_pct, debt_pct = 60, 40
            alloc_rationale = "Medium horizon — growth-oriented with debt cushion."
        elif years <= 7:
            equity_pct, debt_pct = 75, 25
            alloc_rationale = "Medium-long horizon — equity-heavy for wealth creation."
        else:
            equity_pct, debt_pct = 85, 15
            alloc_rationale = "Long horizon — aggressive equity allocation for maximum growth."

        # Adjust for risk appetite
        if risk in ["Low", "Low to Moderate"]:
            equity_pct = max(equity_pct - 20, 0)
            debt_pct = 100 - equity_pct
            alloc_rationale += " Adjusted down for conservative risk preference."
        elif risk in ["High", "Very High"]:
            equity_pct = min(equity_pct + 10, 95)
            debt_pct = 100 - equity_pct

        equity_amt = round(amount * equity_pct / 100)
        debt_amt = round(amount * debt_pct / 100)

        # ── STEP 2: PICK CATEGORIES FOR ALLOCATION ──
        equity_categories = []
        if category and category not in ["liquid", "debt"]:
            equity_categories = [category]
        else:
            if years >= 7:
                equity_categories = ["flexi_cap", "mid_cap"]
            elif years >= 5:
                equity_categories = ["large_cap", "flexi_cap"]
            elif years >= 3:
                equity_categories = ["large_cap", "index_fund"]
            else:
                equity_categories = ["large_cap"]

        debt_categories = ["liquid"] if years <= 2 else ["debt"]

        # ── STEP 3: FETCH FUND DATA ──
        plan_sections = []
        all_warnings = []

        # Equity allocation
        if equity_pct > 0 and equity_categories:
            eq_per_cat = equity_amt // len(equity_categories)
            for cat in equity_categories:
                funds = search_funds_by_category(cat, risk_level=risk, max_results=3)
                if not funds:
                    funds = search_funds_by_category(cat, max_results=3)
                fund_details = []
                for f in funds[:3]:
                    nav = get_fund_nav(f["code"])
                    perf3 = get_fund_performance(f["code"], years=3)
                    perf5 = get_fund_performance(f["code"], years=5)
                    fund_details.append({**f, "nav_data": nav, "perf3": perf3, "perf5": perf5})
                    # Risk warnings
                    if risk and risk in ["Low", "Low to Moderate", "Moderate"]:
                        if f["risk"] == "Very High":
                            all_warnings.append(f"⚠️ {f['name']} is '{f['risk']}' risk — above your comfort. Consider index funds.")
                plan_sections.append({
                    "type": "equity",
                    "category": cat,
                    "amount": eq_per_cat,
                    "funds": fund_details,
                })

        # Debt allocation
        if debt_pct > 0:
            for cat in debt_categories:
                funds = search_funds_by_category(cat, max_results=2)
                fund_details = []
                for f in funds[:2]:
                    nav = get_fund_nav(f["code"])
                    perf3 = get_fund_performance(f["code"], years=3)
                    fund_details.append({**f, "nav_data": nav, "perf3": perf3})
                plan_sections.append({
                    "type": "debt",
                    "category": cat,
                    "amount": debt_amt,
                    "funds": fund_details,
                })

        # ── STEP 4: COMPUTE PROJECTIONS ──
        # Estimate blended return
        equity_return = 12.0  # assumed average for equity
        debt_return = 7.0     # assumed average for debt
        blended_rate = (equity_pct * equity_return + debt_pct * debt_return) / 100
        sip_result = calculate_sip_returns(amount, blended_rate, years)

        # ── STEP 5: FORMAT RESPONSE ──
        mode = "SIP" if amount < 100000 else "Lumpsum / SIP"
        amt_str = format_indian_currency(amount)
        risk_str = risk if risk else "Not specified"

        lines = [
            "---",
            "## 📋 YOUR PERSONALIZED FINANCIAL PLAN",
            f"**Investment:** {amt_str}/month | **Horizon:** {years} years | **Mode:** {mode} | **Risk:** {risk_str}",
            "",
            "---",
            "",
            "### 🎯 Step 1: Asset Allocation",
            "",
            f"| Component | Allocation | Monthly Amount |",
            f"|-----------|-----------|---------------|",
            f"| 📈 **Equity** | {equity_pct}% | {format_indian_currency(equity_amt)} |",
            f"| 🛡️ **Debt** | {debt_pct}% | {format_indian_currency(debt_amt)} |",
            f"| **Total** | **100%** | **{amt_str}** |",
            "",
            f"*Rationale: {alloc_rationale}*",
            "",
            "---",
            "",
            "### 🏆 Step 2: Fund Recommendations",
        ]

        pick_num = 1
        for section in plan_sections:
            cat_name = get_category_display_name(section["category"])
            section_type = "📈 Equity" if section["type"] == "equity" else "🛡️ Debt"
            sec_amt = format_indian_currency(section["amount"])
            lines.append(f"\n#### {section_type} → {cat_name} ({sec_amt}/month)")
            lines.append("")

            for f in section["funds"]:
                nav_str = f"₹{f['nav_data']['nav']:.2f}" if f.get("nav_data") else "N/A"
                cagr3 = f"{f['perf3']['cagr']}%" if f.get("perf3") else "N/A"
                cagr5 = f"{f['perf5']['cagr']}%" if f.get("perf5") else "N/A"
                std = f"{f['perf3']['std_dev']}%" if f.get("perf3") else "N/A"
                sharpe = f['perf3']['sharpe_ratio'] if f.get("perf3") else "N/A"

                lines.append(f"**{pick_num}. {f['name']}**")
                lines.append(f"   NAV: {nav_str} | 3Y CAGR: {cagr3} | 5Y CAGR: {cagr5}")
                lines.append(f"   [RISK] **{f['risk']}** | Std Dev: {std} | Sharpe: {sharpe}")
                lines.append("")
                pick_num += 1

        # Projected returns
        lines.extend([
            "---",
            "",
            "### 💰 Step 3: Projected Returns",
            f"*Assuming blended return of {blended_rate:.1f}% p.a. ({equity_pct}% equity @ {equity_return}% + {debt_pct}% debt @ {debt_return}%)*",
            "",
            "| Metric | Value |",
            "|--------|-------|",
            f"| Monthly SIP | {amt_str} |",
            f"| Duration | {years} years |",
            f"| Total Invested | {format_indian_currency(sip_result['total_invested'])} |",
            f"| Est. Returns | {format_indian_currency(sip_result['estimated_returns'])} |",
            f"| **Total Corpus** | **{format_indian_currency(sip_result['total_corpus'])}** |",
            f"| Wealth Multiplier | {sip_result['total_corpus']/sip_result['total_invested']:.1f}x |",
            "",
        ])

        # Year-wise snapshot (show select years)
        lines.append("**Year-wise Snapshot:**")
        lines.append("| Year | Invested | Corpus | Growth |")
        lines.append("|------|----------|--------|--------|")
        for yr in sip_result["yearly_breakdown"]:
            if yr["year"] in [1, 2, 3, 5, years] or years <= 5:
                mult = f"{yr['corpus']/yr['invested']:.1f}x" if yr['invested'] > 0 else "—"
                lines.append(f"| {yr['year']} | {format_compact_currency(yr['invested'])} | {format_compact_currency(yr['corpus'])} | {mult} |")

        # Action plan
        lines.extend([
            "",
            "---",
            "",
            "### ✅ Step 4: Action Plan",
            "",
            "1. **Open a demat + MF account** on Groww, Zerodha Coin, or Kuvera (if not done)",
            f"2. **Set up SIPs** for {amt_str}/month split as per the allocation above",
            "3. **Choose the Direct Growth** plan for each fund (lower expense ratio)",
            f"4. **Review portfolio** every 6 months — rebalance if allocation drifts >5%",
            f"5. **Stay invested** for the full {years}-year horizon for best results",
        ])

        if all_warnings:
            lines.append("\n### ⚠️ Risk Warnings")
            for w in all_warnings[:3]:
                lines.append(f"- {w}")

        # Market context
        ctx = get_market_context()
        if ctx.get("indices"):
            lines.append("\n### 📈 Current Market Context")
            for k, v in ctx["indices"].items():
                sign = "+" if v["change_pct"] >= 0 else ""
                emoji = "🟢" if v["change_pct"] >= 0 else "🔴"
                lines.append(f"{emoji} **{v['name']}:** {v['current_price']:,.2f} ({sign}{v['change_pct']}%)")
            lines.append(f"\n*{ctx['outlook']}*")

        lines.extend([
            "",
            "---",
            "*⚠️ DISCLAIMER: This is AI-generated analysis for educational purposes. Not SEBI-registered investment advice. Past performance does not guarantee future returns.*",
            "---",
        ])
        return "\n".join(lines)

    def _handle_sip(self, query: str) -> str:
        amount = _extract_amount(query) or self.user_profile.get("monthly_budget") or 5000
        years = _extract_years(query) or self.user_profile.get("investment_horizon") or 10
        rate = _extract_rate(query) or 12.0

        result = calculate_sip_returns(amount, rate, years)
        lines = [
            "---",
            "## 💰 SIP RETURN PROJECTION",
            f"**Monthly SIP:** {format_indian_currency(amount)} | **Duration:** {years} years | **Expected Return:** {rate}% p.a.",
            "",
            f"| Metric | Value |",
            f"|--------|-------|",
            f"| Total Invested | {format_indian_currency(result['total_invested'])} |",
            f"| Estimated Returns | {format_indian_currency(result['estimated_returns'])} |",
            f"| **Total Corpus** | **{format_indian_currency(result['total_corpus'])}** |",
            f"| Wealth Multiplier | {result['total_corpus']/result['total_invested']:.1f}x |",
            "",
            "### 📊 Year-wise Growth",
            "| Year | Invested | Corpus | Returns |",
            "|------|----------|--------|---------|",
        ]
        for yr in result["yearly_breakdown"]:
            lines.append(f"| {yr['year']} | {format_compact_currency(yr['invested'])} | {format_compact_currency(yr['corpus'])} | {format_compact_currency(yr['returns'])} |")

        lines.append("\n---")
        lines.append("*⚠️ DISCLAIMER: Projections assume constant returns. Actual returns may vary.*")
        lines.append("---")
        return "\n".join(lines)

    def _handle_lumpsum(self, query: str) -> str:
        amount = _extract_amount(query) or 100000
        years = _extract_years(query) or 5
        rate = _extract_rate(query) or 12.0
        result = calculate_lumpsum_returns(amount, rate, years)
        lines = [
            "---",
            "## 💰 LUMPSUM RETURN PROJECTION",
            f"**Investment:** {format_indian_currency(amount)} | **Duration:** {years} years | **Expected Return:** {rate}% p.a.",
            "",
            f"| Metric | Value |",
            f"|--------|-------|",
            f"| Amount Invested | {format_indian_currency(result['total_invested'])} |",
            f"| Estimated Returns | {format_indian_currency(result['estimated_returns'])} |",
            f"| **Total Corpus** | **{format_indian_currency(result['total_corpus'])}** |",
            "",
            "---",
            "*⚠️ DISCLAIMER: Projections assume constant returns. Actual returns may vary.*",
            "---",
        ]
        return "\n".join(lines)

    def _handle_market(self, query: str) -> str:
        ctx = get_market_context()
        if not ctx.get("indices"):
            return "❌ Market data is currently unavailable. Please check your internet connection."

        lines = ["---", "## 📈 MARKET OVERVIEW", f"*As of {ctx['timestamp']}*", ""]
        lines.append("| Index | Price | Change | Change % |")
        lines.append("|-------|-------|--------|----------|")
        for k, v in ctx["indices"].items():
            sign = "+" if v["change_pct"] >= 0 else ""
            emoji = "🟢" if v["change_pct"] >= 0 else "🔴"
            lines.append(f"| {emoji} {v['name']} | {v['current_price']:,.2f} | {sign}{v['change']:.2f} | {sign}{v['change_pct']}% |")

        lines.append(f"\n**Sentiment:** {ctx['sentiment'].replace('_',' ').title()}")
        lines.append(f"**Outlook:** {ctx['outlook']}")
        lines.append("\n---")
        return "\n".join(lines)

    def _handle_fund_lookup(self, query: str) -> str:
        # Try to find a fund by scheme code
        code_match = re.search(r"\b(\d{5,6})\b", query)
        if code_match:
            code = code_match.group(1)
            details = get_fund_details(code)
            if details:
                return self._format_fund_details(details)
            return f"❌ No data found for scheme code {code}."

        # Build search terms — only strip truly non-informative words
        noise = ["tell", "me", "about", "details", "of", "info", "on", "the",
                 "show", "search", "find", "look", "up", "for", "how", "is",
                 "what", "give", "get", "please", "can", "you"]
        words = query.lower().split()
        clean_words = [w for w in words if w not in noise]
        clean = " ".join(clean_words).strip()

        # If cleaning removed everything, use original
        if not clean or len(clean) < 2:
            clean = query

        # Try multiple search strategies
        results = search_all_funds(clean, max_results=15)

        # Fallback: try original query
        if not results:
            results = search_all_funds(query, max_results=15)

        # Fallback: try each significant word individually
        if not results:
            for w in clean_words:
                if len(w) >= 3 and w not in ["fund", "nav", "performance"]:
                    results = search_all_funds(w, max_results=10)
                    if results:
                        break

        if results:
            # If only one result or very few, show details of the top one
            if len(results) <= 3:
                details = get_fund_details(results[0]["code"])
                if details:
                    extra = ""
                    if len(results) > 1:
                        extra = "\n\n**Other matches:**\n"
                        for r in results[1:]:
                            extra += f"- {r['name']} (Code: `{r['code']}`)\n"
                    return self._format_fund_details(details) + extra

            lines = ["## 🔍 Fund Search Results\n"]
            lines.append(f"Found **{len(results)}** funds matching '{clean}':\n")
            for i, r in enumerate(results[:15], 1):
                risk_str = f" — {r['risk']}" if r.get('risk') and r['risk'] != 'N/A' else ""
                lines.append(f"{i}. **{r['name']}** (Code: `{r['code']}`){risk_str}")
            lines.append("\n💡 *Ask about a specific fund, e.g. \"Tell me about Nippon India Small Cap\"*")
            return "\n".join(lines)

        return "❌ Could not find the fund. Try a fund name like 'HDFC Flexi Cap' or AMC name like 'Nippon'."

    def _format_fund_details(self, d: Dict) -> str:
        lines = [
            "---",
            f"## 🔍 {d.get('scheme_name', 'Unknown Fund')}",
            f"**Scheme Code:** `{d.get('scheme_code')}` | **AMC:** {d.get('amc','N/A')} | **Category:** {get_category_display_name(d.get('category',''))}",
            f"**NAV:** ₹{d.get('nav',0):.2f} (as of {d.get('last_updated','N/A')})",
            f"**[RISK] {d.get('risk_ometer','N/A')}**",
            "",
        ]
        perfs = []
        for p in ["1y","3y","5y"]:
            v = d.get(f"cagr_{p}")
            if v is not None: perfs.append(f"{p.upper()} CAGR: {v}%")
        if perfs: lines.append("**Performance:** " + " | ".join(perfs))
        if d.get("std_dev"): lines.append(f"**Volatility (Std Dev):** {d['std_dev']}%")
        if d.get("sharpe_ratio"): lines.append(f"**Sharpe Ratio:** {d['sharpe_ratio']}")
        lines.append("")
        lines.append("📊 *View this fund in the **Explore Funds** tab for live NAV trend chart*")
        lines.append("\n---")
        return "\n".join(lines)

    def _handle_risk_check(self, query: str) -> str:
        category = _extract_category(query)
        risk = _extract_risk(query)
        if category:
            funds = search_funds_by_category(category)
            if funds:
                lines = [f"## ⚖️ Risk Assessment: {get_category_display_name(category)}\n"]
                for f in funds:
                    lines.append(f"• **{f['name']}** — Risk: **{f['risk']}**")
                if risk:
                    safe = [f for f in funds if f["risk"] == risk or (risk == "Low" and f["risk"] == "Low")]
                    if not safe:
                        lines.append(f"\n⚠️ Most {get_category_display_name(category)} funds are rated higher than '{risk}'. Consider debt or liquid funds for lower risk.")
                return "\n".join(lines)
        return "Please specify a fund category to assess risk (e.g. \"Is mid cap risky?\")."

    def _handle_deploy(self, query: str) -> str:
        from github_deploy import deploy_to_github, gather_source_files
        import os
        project_dir = os.path.dirname(os.path.abspath(__file__))
        files = gather_source_files(project_dir)
        if not files:
            return "❌ No source files found to deploy."
        repo_match = re.search(r"(?:repo|repository|name)[:\s]+(\S+)", query, re.IGNORECASE)
        repo_name = repo_match.group(1) if repo_match else "FinSage-AI"
        result = deploy_to_github(repo_name, files)
        if result["status"] == "success":
            return f"✅ **Deployed successfully!**\n🔗 Repository: {result['repo_url']}\n📁 Files pushed: {len(files)}"
        return f"❌ **Deployment failed:** {result['message']}"

    def _handle_set_profile(self, query: str) -> str:
        # Double-check: if the query looks like an investment request, route to recommend
        invest_words = ["invest", "plan", "advice", "advise", "fund", "grow", "wealth", "return"]
        if any(w in query.lower() for w in invest_words):
            return self._handle_recommend(query)

        risk = _extract_risk(query)
        amount = _extract_amount(query)
        years = _extract_years(query)
        changes = []
        if risk:
            self.user_profile["risk_appetite"] = risk
            changes.append(f"Risk Appetite: **{risk}**")
        if amount:
            self.user_profile["monthly_budget"] = amount
            changes.append(f"Monthly Budget: **{format_indian_currency(amount)}**")
        if years:
            self.user_profile["investment_horizon"] = years
            changes.append(f"Horizon: **{years} years**")
        if changes:
            return "✅ Profile updated!\n" + "\n".join(f"• {c}" for c in changes)
        return "I couldn't detect profile details. Try: \"My risk is moderate, budget is ₹10000, horizon 5 years\""

    def _handle_general(self, query: str) -> str:
        # Aggressively try to be helpful with any query
        category = _extract_category(query)
        if category:
            return self._handle_recommend(query)

        amount = _extract_amount(query)
        years = _extract_years(query)

        # If they mention money + time = investment advice
        if amount and years:
            return self._handle_recommend(query)

        if amount and ("month" in query.lower() or "sip" in query.lower()):
            return self._handle_sip(query)

        # If they mention money at all = likely investment
        invest_words = ["invest", "plan", "fund", "grow", "return", "put", "save", "money"]
        if amount and any(w in query.lower() for w in invest_words):
            return self._handle_recommend(query)

        return (
            "I'm not sure what you're looking for. I can help with:\n"
            "• **Fund recommendations** — \"Recommend mid cap funds\"\n"
            "• **SIP calculations** — \"SIP of ₹5000 for 10 years\"\n"
            "• **Market overview** — \"How is the market?\"\n"
            "• **Fund details** — \"NAV of Mirae Asset Large Cap\"\n"
            "• **Deploy to GitHub** — \"Deploy the bot\"\n\n"
            "Try one of these!"
        )
