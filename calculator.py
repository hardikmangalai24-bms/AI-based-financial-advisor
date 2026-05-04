"""
FinSage — Financial Calculator Module
Pure-Python financial math: SIP projections, CAGR, lumpsum, and risk metrics.
No external dependencies required.
"""

import math
from typing import Dict, List, Optional


def calculate_sip_returns(
    monthly_amount: float,
    expected_annual_rate: float,
    years: int,
) -> Dict[str, float]:
    """
    Calculate projected SIP corpus using the standard future-value-of-annuity formula.
    
    FV = P × [((1 + r)^n − 1) / r] × (1 + r)
    where:
        P = monthly investment
        r = monthly rate of return
        n = total number of months

    Args:
        monthly_amount: Monthly SIP amount in ₹
        expected_annual_rate: Expected annual return rate (e.g. 12.0 for 12%)
        years: Investment horizon in years

    Returns:
        Dict with total_invested, estimated_returns, total_corpus, and yearly_breakdown
    """
    monthly_rate = (expected_annual_rate / 100) / 12
    total_months = years * 12
    total_invested = monthly_amount * total_months

    if monthly_rate == 0:
        total_corpus = total_invested
    else:
        total_corpus = monthly_amount * (
            (((1 + monthly_rate) ** total_months) - 1) / monthly_rate
        ) * (1 + monthly_rate)

    estimated_returns = total_corpus - total_invested

    # Yearly breakdown for charting
    yearly_breakdown = []
    for year in range(1, years + 1):
        months = year * 12
        invested = monthly_amount * months
        if monthly_rate == 0:
            corpus = invested
        else:
            corpus = monthly_amount * (
                (((1 + monthly_rate) ** months) - 1) / monthly_rate
            ) * (1 + monthly_rate)
        yearly_breakdown.append({
            "year": year,
            "invested": round(invested, 2),
            "corpus": round(corpus, 2),
            "returns": round(corpus - invested, 2),
        })

    return {
        "monthly_amount": monthly_amount,
        "annual_rate": expected_annual_rate,
        "years": years,
        "total_invested": round(total_invested, 2),
        "estimated_returns": round(estimated_returns, 2),
        "total_corpus": round(total_corpus, 2),
        "yearly_breakdown": yearly_breakdown,
    }


def calculate_lumpsum_returns(
    amount: float,
    expected_annual_rate: float,
    years: int,
) -> Dict[str, float]:
    """
    Calculate returns on a one-time lumpsum investment using compound interest.

    FV = PV × (1 + r)^n

    Args:
        amount: Lumpsum investment amount in ₹
        expected_annual_rate: Expected annual return rate (e.g. 12.0 for 12%)
        years: Investment horizon in years

    Returns:
        Dict with invested, corpus, returns, and yearly_breakdown
    """
    rate = expected_annual_rate / 100

    total_corpus = amount * ((1 + rate) ** years)
    estimated_returns = total_corpus - amount

    yearly_breakdown = []
    for year in range(1, years + 1):
        corpus = amount * ((1 + rate) ** year)
        yearly_breakdown.append({
            "year": year,
            "invested": round(amount, 2),
            "corpus": round(corpus, 2),
            "returns": round(corpus - amount, 2),
        })

    return {
        "amount": amount,
        "annual_rate": expected_annual_rate,
        "years": years,
        "total_invested": round(amount, 2),
        "estimated_returns": round(estimated_returns, 2),
        "total_corpus": round(total_corpus, 2),
        "yearly_breakdown": yearly_breakdown,
    }


def calculate_cagr(
    start_value: float,
    end_value: float,
    years: float,
) -> float:
    """
    Compute Compound Annual Growth Rate.

    CAGR = (End / Start)^(1 / Years) − 1

    Args:
        start_value: Beginning NAV or value
        end_value: Ending NAV or value
        years: Number of years between the two values

    Returns:
        CAGR as a percentage (e.g. 14.5 for 14.5%)
    """
    if start_value <= 0 or years <= 0:
        return 0.0
    cagr = ((end_value / start_value) ** (1.0 / years)) - 1
    return round(cagr * 100, 2)


def calculate_standard_deviation(returns: List[float]) -> float:
    """
    Compute the population standard deviation of a list of periodic returns.
    Used for volatility measurement.

    Args:
        returns: List of periodic return values (as decimals, e.g. 0.02 for 2%)

    Returns:
        Standard deviation as a percentage
    """
    if not returns or len(returns) < 2:
        return 0.0

    n = len(returns)
    mean = sum(returns) / n
    variance = sum((r - mean) ** 2 for r in returns) / n
    std_dev = math.sqrt(variance)
    return round(std_dev * 100, 2)


def calculate_annualized_std_dev(daily_returns: List[float]) -> float:
    """
    Annualize daily standard deviation using √252 trading days.

    Args:
        daily_returns: List of daily return values (as decimals)

    Returns:
        Annualized standard deviation as a percentage
    """
    daily_std = calculate_standard_deviation(daily_returns)
    annualized = daily_std * math.sqrt(252)
    return round(annualized, 2)


def calculate_sharpe_ratio(
    annualized_return: float,
    annualized_std_dev: float,
    risk_free_rate: float = 6.0,
) -> float:
    """
    Compute the Sharpe Ratio for a fund.

    Sharpe = (Rp − Rf) / σp

    Args:
        annualized_return: Annualized return percentage (e.g. 14.5)
        annualized_std_dev: Annualized standard deviation percentage (e.g. 18.0)
        risk_free_rate: Risk-free rate (default 6.0% for Indian govt bonds)

    Returns:
        Sharpe ratio (higher is better; >1 is good, >2 is excellent)
    """
    if annualized_std_dev == 0:
        return 0.0
    sharpe = (annualized_return - risk_free_rate) / annualized_std_dev
    return round(sharpe, 2)


def format_indian_currency(amount: float) -> str:
    """
    Format a number into Indian currency notation with lakhs and crores.
    
    Examples:
        1500      → ₹1,500
        150000    → ₹1,50,000
        10000000  → ₹1,00,00,000
    """
    if amount < 0:
        return f"-{format_indian_currency(-amount)}"

    amount = round(amount, 2)
    integer_part = int(amount)
    decimal_part = round(amount - integer_part, 2)

    s = str(integer_part)
    if len(s) <= 3:
        formatted = s
    else:
        # Last 3 digits
        last3 = s[-3:]
        remaining = s[:-3]
        # Group remaining digits in pairs from right
        groups = []
        while remaining:
            groups.append(remaining[-2:])
            remaining = remaining[:-2]
        groups.reverse()
        formatted = ",".join(groups) + "," + last3

    if decimal_part > 0:
        dec_str = f"{decimal_part:.2f}"[1:]  # ".XX"
        return f"₹{formatted}{dec_str}"
    return f"₹{formatted}"


def format_compact_currency(amount: float) -> str:
    """
    Format large amounts in compact Indian notation.
    
    Examples:
        75000     → ₹75K
        1500000   → ₹15.0L
        25000000  → ₹2.50Cr
    """
    if amount >= 1_00_00_000:
        return f"₹{amount / 1_00_00_000:.2f}Cr"
    elif amount >= 1_00_000:
        return f"₹{amount / 1_00_000:.1f}L"
    elif amount >= 1_000:
        return f"₹{amount / 1_000:.0f}K"
    else:
        return f"₹{amount:.0f}"
