"""
FinSage — Fund Tools Module v3
Wraps mftool for ALL AMFI mutual fund data — dynamic search across entire market,
real-time NAV, historical chart data, performance metrics, and risk classification.
"""
import traceback, math
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any

try:
    from mftool import Mftool
    MF = Mftool()
except ImportError:
    MF = None

from calculator import calculate_cagr, calculate_standard_deviation, calculate_sharpe_ratio

# ── CURATED TOP FUND DATABASE (quick access) ──
FUND_DATABASE = {
    "large_cap": [
        {"code": "120505", "name": "Mirae Asset Large Cap Fund - Direct Growth", "risk": "Very High", "amc": "Mirae Asset"},
        {"code": "120586", "name": "ICICI Prudential Bluechip Fund - Direct Growth", "risk": "Very High", "amc": "ICICI Prudential"},
        {"code": "119598", "name": "SBI Blue Chip Fund - Direct Growth", "risk": "Very High", "amc": "SBI"},
        {"code": "120503", "name": "Axis Bluechip Fund - Direct Growth", "risk": "Very High", "amc": "Axis"},
        {"code": "100520", "name": "HDFC Top 100 Fund - Direct Growth", "risk": "Very High", "amc": "HDFC"},
    ],
    "elss": [
        {"code": "120841", "name": "Mirae Asset Tax Saver Fund - Direct Growth", "risk": "Very High", "amc": "Mirae Asset"},
        {"code": "120823", "name": "Quant Tax Plan - Direct Growth", "risk": "Very High", "amc": "Quant"},
        {"code": "120356", "name": "Axis Long Term Equity Fund - Direct Growth", "risk": "Very High", "amc": "Axis"},
        {"code": "119775", "name": "SBI Long Term Equity Fund - Direct Growth", "risk": "Very High", "amc": "SBI"},
        {"code": "120621", "name": "Kotak Tax Saver Fund - Direct Growth", "risk": "Very High", "amc": "Kotak"},
    ],
    "index_fund": [
        {"code": "120716", "name": "UTI Nifty 50 Index Fund - Direct Growth", "risk": "Very High", "amc": "UTI"},
        {"code": "120684", "name": "HDFC Index Fund Nifty 50 - Direct Growth", "risk": "Very High", "amc": "HDFC"},
        {"code": "127042", "name": "Motilal Oswal Nifty 50 Index Fund - Direct Growth", "risk": "Very High", "amc": "Motilal Oswal"},
        {"code": "119364", "name": "SBI Nifty Index Fund - Direct Growth", "risk": "Very High", "amc": "SBI"},
    ],
    "flexi_cap": [
        {"code": "122639", "name": "Parag Parikh Flexi Cap Fund - Direct Growth", "risk": "Very High", "amc": "PPFAS"},
        {"code": "118989", "name": "HDFC Flexi Cap Fund - Direct Growth", "risk": "Very High", "amc": "HDFC"},
        {"code": "120828", "name": "Quant Flexi Cap Fund - Direct Growth", "risk": "Very High", "amc": "Quant"},
        {"code": "135781", "name": "UTI Flexi Cap Fund - Direct Growth", "risk": "Very High", "amc": "UTI"},
    ],
    "mid_cap": [
        {"code": "120837", "name": "Quant Mid Cap Fund - Direct Growth", "risk": "Very High", "amc": "Quant"},
        {"code": "118994", "name": "HDFC Mid-Cap Opportunities Fund - Direct Growth", "risk": "Very High", "amc": "HDFC"},
        {"code": "120602", "name": "Kotak Emerging Equity Fund - Direct Growth", "risk": "Very High", "amc": "Kotak"},
        {"code": "119062", "name": "Axis Midcap Fund - Direct Growth", "risk": "Very High", "amc": "Axis"},
    ],
    "small_cap": [
        {"code": "120838", "name": "Quant Small Cap Fund - Direct Growth", "risk": "Very High", "amc": "Quant"},
        {"code": "119243", "name": "SBI Small Cap Fund - Direct Growth", "risk": "Very High", "amc": "SBI"},
        {"code": "130503", "name": "Axis Small Cap Fund - Direct Growth", "risk": "Very High", "amc": "Axis"},
        {"code": "118778", "name": "Nippon India Small Cap Fund - Direct Growth", "risk": "Very High", "amc": "Nippon India"},
    ],
    "liquid": [
        {"code": "119028", "name": "HDFC Liquid Fund - Direct Growth", "risk": "Low", "amc": "HDFC"},
        {"code": "119550", "name": "SBI Liquid Fund - Direct Growth", "risk": "Low", "amc": "SBI"},
        {"code": "119064", "name": "Axis Liquid Fund - Direct Growth", "risk": "Low", "amc": "Axis"},
        {"code": "120169", "name": "Kotak Liquid Fund - Direct Growth", "risk": "Low", "amc": "Kotak"},
    ],
    "debt": [
        {"code": "119023", "name": "HDFC Short Term Debt Fund - Direct Growth", "risk": "Moderate", "amc": "HDFC"},
        {"code": "120584", "name": "ICICI Pru All Seasons Bond Fund - Direct Growth", "risk": "Moderate", "amc": "ICICI Prudential"},
        {"code": "119065", "name": "Axis Banking & PSU Debt Fund - Direct Growth", "risk": "Low to Moderate", "amc": "Axis"},
        {"code": "119519", "name": "SBI Banking & PSU Fund - Direct Growth", "risk": "Low to Moderate", "amc": "SBI"},
    ],
}

ALL_FUNDS = {}
for cat, funds in FUND_DATABASE.items():
    for f in funds:
        ALL_FUNDS[f["code"]] = {**f, "category": cat}

CATEGORY_ALIASES = {
    "large cap": "large_cap", "largecap": "large_cap", "bluechip": "large_cap", "blue chip": "large_cap",
    "elss": "elss", "tax saver": "elss", "tax saving": "elss", "80c": "elss",
    "index": "index_fund", "index fund": "index_fund", "nifty 50": "index_fund", "nifty": "index_fund", "passive": "index_fund",
    "flexi cap": "flexi_cap", "flexicap": "flexi_cap", "multi cap": "flexi_cap", "multicap": "flexi_cap",
    "mid cap": "mid_cap", "midcap": "mid_cap",
    "small cap": "small_cap", "smallcap": "small_cap",
    "liquid": "liquid", "money market": "liquid", "overnight": "liquid",
    "debt": "debt", "bond": "debt", "fixed income": "debt", "short term": "debt", "conservative": "debt",
}

RISK_LEVELS = ["Low", "Low to Moderate", "Moderate", "Moderately High", "High", "Very High"]

def _risk_idx(risk):
    try: return RISK_LEVELS.index(risk)
    except ValueError: return 5

# ── CACHE FOR ALL SCHEME CODES (loaded once) ──
_ALL_SCHEME_CODES = None

def _get_all_scheme_codes() -> Dict[str, str]:
    """Fetch ALL mutual fund scheme codes from AMFI. Cached after first call."""
    global _ALL_SCHEME_CODES
    if _ALL_SCHEME_CODES is not None:
        return _ALL_SCHEME_CODES
    if MF is None:
        return {}
    try:
        _ALL_SCHEME_CODES = MF.get_scheme_codes()
        return _ALL_SCHEME_CODES
    except Exception as e:
        print(f"[ERROR] Failed to fetch scheme codes: {e}")
        return {}


# ═══════════════════════════════════════
# PUBLIC API
# ═══════════════════════════════════════

def get_fund_nav(scheme_code: str) -> Optional[Dict[str, Any]]:
    if MF is None: return None
    try:
        q = MF.get_scheme_quote(scheme_code)
        if q and "nav" in q:
            return {"scheme_code": scheme_code, "scheme_name": q.get("scheme_name", "Unknown"),
                    "nav": float(q.get("nav", 0)), "last_updated": q.get("last_updated", "N/A")}
    except Exception as e:
        print(f"[ERROR] NAV fetch failed for {scheme_code}: {e}")
    return None


def get_fund_chart_data(scheme_code: str, period_days: int = 365) -> Optional[Dict[str, Any]]:
    """
    Fetch historical NAV data for charting.
    Returns dates and NAV values for the specified period.
    """
    if MF is None:
        return None
    try:
        data = MF.get_scheme_historical_nav(scheme_code, as_Dataframe=True)
        if data is None or data.empty:
            return None

        nav_col = [c for c in data.columns if "nav" in c.lower() or "net" in c.lower() or "value" in c.lower()]
        nav_col = nav_col[0] if nav_col else data.columns[0]
        data[nav_col] = data[nav_col].astype(float)

        # Limit to period
        rows = min(period_days, len(data))
        subset = data.iloc[:rows].iloc[::-1]  # reverse to chronological order

        navs = [round(float(x), 2) for x in subset[nav_col].values]
        # Try to get dates from index
        try:
            dates = [d.strftime("%Y-%m-%d") if hasattr(d, 'strftime') else str(d) for d in subset.index]
        except Exception:
            dates = list(range(len(navs)))

        if len(navs) < 2:
            return None

        start_nav = navs[0]
        end_nav = navs[-1]
        change_pct = round(((end_nav - start_nav) / start_nav) * 100, 2) if start_nav > 0 else 0

        return {
            "scheme_code": scheme_code,
            "dates": dates,
            "navs": navs,
            "start_nav": start_nav,
            "end_nav": end_nav,
            "change_pct": change_pct,
            "data_points": len(navs),
        }
    except Exception as e:
        print(f"[ERROR] Chart data failed for {scheme_code}: {e}")
        traceback.print_exc()
    return None


def get_fund_performance(scheme_code, years=3):
    if MF is None: return None
    try:
        data = MF.get_scheme_historical_nav(scheme_code, as_Dataframe=True)
        if data is None or data.empty: return None
        nav_col = [c for c in data.columns if "nav" in c.lower() or "net" in c.lower() or "value" in c.lower()]
        nav_col = nav_col[0] if nav_col else data.columns[0]
        data[nav_col] = data[nav_col].astype(float)
        total = len(data)
        target = min(years * 252, total)
        end_nav = data[nav_col].iloc[0]
        start_nav = data[nav_col].iloc[min(target-1, total-1)]
        actual_years = max(target / 252.0, 0.5)
        cagr = calculate_cagr(start_nav, end_nav, actual_years)
        nav_arr = data[nav_col].iloc[:target].values
        daily_ret = [(nav_arr[i]-nav_arr[i+1])/nav_arr[i+1] for i in range(len(nav_arr)-1) if nav_arr[i+1]!=0]
        std_d = calculate_standard_deviation(daily_ret)
        ann_std = round(std_d * math.sqrt(252), 2)
        sharpe = calculate_sharpe_ratio(cagr, ann_std)
        return {"scheme_code": scheme_code, "cagr": cagr, "std_dev": ann_std, "sharpe_ratio": sharpe,
                "start_nav": round(start_nav, 2), "end_nav": round(end_nav, 2), "period_years": round(actual_years, 1)}
    except Exception as e:
        print(f"[ERROR] Perf calc failed for {scheme_code}: {e}")
    return None


def get_risk_ometer(scheme_code):
    if scheme_code in ALL_FUNDS: return ALL_FUNDS[scheme_code]["risk"]
    perf = get_fund_performance(scheme_code, years=1)
    if perf and perf.get("std_dev"):
        s = perf["std_dev"]
        if s < 3: return "Low"
        elif s < 6: return "Low to Moderate"
        elif s < 10: return "Moderate"
        elif s < 15: return "Moderately High"
        elif s < 22: return "High"
    return "Very High"


def search_funds_by_category(category, risk_level=None, max_results=5):
    cat_key = CATEGORY_ALIASES.get(category.lower().strip(), category.lower().strip())
    if cat_key not in FUND_DATABASE:
        for alias, resolved in CATEGORY_ALIASES.items():
            if alias in category.lower():
                cat_key = resolved
                break
    if cat_key not in FUND_DATABASE: return []
    funds = FUND_DATABASE[cat_key]
    if risk_level:
        mx = _risk_idx(risk_level)
        funds = [f for f in funds if _risk_idx(f["risk"]) <= mx]
    return funds[:max_results]


def search_all_funds(query: str, max_results: int = 20) -> List[Dict[str, Any]]:
    """
    Search across ALL AMFI mutual fund schemes by name.
    This searches the entire market, not just curated funds.
    """
    if not query or len(query.strip()) < 2:
        return []

    query_lower = query.lower().strip()

    # First search curated database (faster, richer data)
    curated_results = []
    for code, fund in ALL_FUNDS.items():
        if query_lower in fund["name"].lower() or query_lower in fund.get("amc", "").lower():
            curated_results.append(fund)

    # Then search ALL AMFI schemes
    all_codes = _get_all_scheme_codes()
    amfi_results = []
    for code, name in all_codes.items():
        if query_lower in name.lower():
            # Check if already in curated results
            if code not in ALL_FUNDS:
                amfi_results.append({
                    "code": str(code),
                    "name": name,
                    "risk": "N/A",
                    "amc": _extract_amc_from_name(name),
                    "category": _guess_category(name),
                    "source": "amfi",
                })
            if len(amfi_results) >= max_results:
                break

    # Curated first, then AMFI
    return curated_results[:max_results] + amfi_results[:max_results - len(curated_results)]


def _extract_amc_from_name(name: str) -> str:
    """Extract AMC name from fund name."""
    known = ["HDFC", "ICICI", "SBI", "Axis", "Kotak", "Mirae", "Quant", "UTI",
             "Nippon", "DSP", "Tata", "Motilal", "PPFAS", "Parag Parikh",
             "Aditya Birla", "Franklin", "Invesco", "Canara", "Bandhan",
             "HSBC", "Baroda", "Edelweiss", "Sundaram", "L&T", "Mahindra",
             "PGIM", "Union", "JM", "360 ONE", "Groww", "WhiteOak", "Navi",
             "ITI", "Bank of India", "LIC", "Quantum", "Shriram"]
    name_upper = name.upper()
    for amc in known:
        if amc.upper() in name_upper:
            return amc
    return name.split(" ")[0] if name else "Unknown"


def _guess_category(name: str) -> str:
    """Guess fund category from its name."""
    name_l = name.lower()
    if "liquid" in name_l or "overnight" in name_l or "money market" in name_l: return "liquid"
    if "elss" in name_l or "tax" in name_l: return "elss"
    if "index" in name_l or "nifty" in name_l or "sensex" in name_l: return "index_fund"
    if "small" in name_l: return "small_cap"
    if "mid" in name_l: return "mid_cap"
    if "large" in name_l or "bluechip" in name_l or "blue chip" in name_l: return "large_cap"
    if "flexi" in name_l or "multi" in name_l: return "flexi_cap"
    if "debt" in name_l or "bond" in name_l or "gilt" in name_l or "income" in name_l: return "debt"
    if "balanced" in name_l or "hybrid" in name_l: return "hybrid"
    return "equity"


def get_fund_details(scheme_code: str) -> Optional[Dict[str, Any]]:
    """Get comprehensive fund details: NAV + performance + risk + chart data."""
    nav_data = get_fund_nav(scheme_code)
    if not nav_data: return None
    result = {**nav_data}
    if scheme_code in ALL_FUNDS:
        result["category"] = ALL_FUNDS[scheme_code]["category"]
        result["amc"] = ALL_FUNDS[scheme_code]["amc"]
        result["risk_ometer"] = ALL_FUNDS[scheme_code]["risk"]
    else:
        result["risk_ometer"] = get_risk_ometer(scheme_code)
        result["amc"] = _extract_amc_from_name(nav_data.get("scheme_name", ""))
        result["category"] = _guess_category(nav_data.get("scheme_name", ""))
    for py in [3, 5, 1]:
        perf = get_fund_performance(scheme_code, years=py)
        if perf:
            result[f"cagr_{py}y"] = perf["cagr"]
            result["std_dev"] = perf["std_dev"]
            result["sharpe_ratio"] = perf["sharpe_ratio"]
            break
    return result


def search_fund_by_name(query, max_results=10):
    """Search funds — first curated DB, then all AMFI schemes."""
    return search_all_funds(query, max_results)


def get_all_categories(): return list(FUND_DATABASE.keys())

def get_category_display_name(cat):
    names = {"large_cap": "Large Cap", "elss": "ELSS (Tax Saver)", "index_fund": "Index Fund",
             "flexi_cap": "Flexi Cap", "mid_cap": "Mid Cap", "small_cap": "Small Cap",
             "liquid": "Liquid", "debt": "Debt / Fixed Income", "hybrid": "Hybrid",
             "equity": "Equity"}
    return names.get(cat, cat.replace("_", " ").title())
