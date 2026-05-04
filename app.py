"""
FinSage — Premium Streamlit Dashboard v3
Enhanced UI with live fund charts, full AMFI search, enlarged branding.
"""
import streamlit as st
import plotly.graph_objects as go
import pandas as pd
from agent import FinSageAgent
from calculator import (calculate_sip_returns, calculate_lumpsum_returns,
                        format_indian_currency, format_compact_currency)
from market_tools import get_market_context, get_top_stocks
from fund_tools import (get_all_categories, get_category_display_name,
                        search_funds_by_category, get_fund_nav,
                        get_fund_chart_data, search_all_funds, get_fund_details)

st.set_page_config(page_title="FinSage — AI Financial Advisor",
                   page_icon="🇮🇳", layout="wide", initial_sidebar_state="expanded")

# ═══ CSS ═══
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800;900&display=swap');
:root{--pri:#6366f1;--acc:#a855f7;--ok:#10b981;--no:#ef4444;--warn:#f59e0b}
.stApp{font-family:'Inter',sans-serif}
#MainMenu,footer,header{visibility:hidden}

/* Hero */
.hero{background:linear-gradient(135deg,#0f0c29,#302b63,#24243e);border-radius:24px;
padding:44px 52px;margin-bottom:24px;border:1px solid rgba(99,102,241,.15);overflow:hidden;position:relative}
.hero::after{content:'';position:absolute;top:-40%;right:-30%;width:80%;height:160%;
background:radial-gradient(ellipse,rgba(168,85,247,.08),transparent 70%);pointer-events:none}
.hero-title{font-size:3.2rem;font-weight:900;background:linear-gradient(135deg,#6366f1,#a855f7,#ec4899);
-webkit-background-clip:text;-webkit-text-fill-color:transparent;letter-spacing:-1px;margin:0}
.hero-sub{color:#94a3b8;font-size:1.15rem;font-weight:400;margin:6px 0 0}
.hero-badge{display:inline-block;background:rgba(99,102,241,.15);border:1px solid rgba(99,102,241,.3);
color:#818cf8;padding:5px 16px;border-radius:100px;font-size:.78rem;font-weight:700;margin-top:14px;letter-spacing:.5px}

/* Ticker */
.ticker-bar{display:flex;gap:10px;overflow-x:auto;padding:6px 0;margin-bottom:18px}
.ticker-pill{flex-shrink:0;padding:10px 22px;border-radius:14px;font-weight:700;font-size:.9rem;border:1px solid}
.ticker-up{background:rgba(16,185,129,.08);color:#10b981;border-color:rgba(16,185,129,.2)}
.ticker-down{background:rgba(239,68,68,.08);color:#ef4444;border-color:rgba(239,68,68,.2)}

/* Stock cards */
.stock-card{background:rgba(255,255,255,.03);border:1px solid rgba(255,255,255,.06);
border-radius:16px;padding:16px 20px;margin-bottom:6px}
.stock-name{font-weight:700;font-size:1rem;color:#e2e8f0;margin:0}
.stock-sector{font-size:.72rem;color:#64748b;font-weight:600;text-transform:uppercase;letter-spacing:.8px}
.stock-price{font-size:1.35rem;font-weight:800;color:#e2e8f0;margin:0}
.chg-up{color:#10b981;font-weight:700;font-size:.88rem}
.chg-dn{color:#ef4444;font-weight:700;font-size:.88rem}

/* Sidebar brand */
.sidebar-brand{font-size:1.8rem;font-weight:900;background:linear-gradient(135deg,#6366f1,#a855f7);
-webkit-background-clip:text;-webkit-text-fill-color:transparent;display:block;margin-bottom:2px}

/* Buttons */
.stButton>button{background:linear-gradient(135deg,#6366f1,#a855f7);color:#fff;border:none;
border-radius:12px;padding:10px 20px;font-weight:600;font-size:.88rem;transition:all .3s}
.stButton>button:hover{transform:translateY(-2px);box-shadow:0 6px 20px rgba(99,102,241,.35)}

/* Tabs */
.stTabs [data-baseweb="tab-list"]{gap:6px}
.stTabs [data-baseweb="tab"]{border-radius:12px;padding:10px 22px;font-weight:600;font-size:.95rem}

/* Risk badges */
.risk-badge{display:inline-block;padding:3px 10px;border-radius:100px;font-size:.72rem;font-weight:700;text-transform:uppercase;letter-spacing:.5px}
.risk-low{background:rgba(16,185,129,.15);color:#10b981}
.risk-moderate{background:rgba(245,158,11,.15);color:#f59e0b}
.risk-high{background:rgba(239,68,68,.15);color:#ef4444}
.risk-veryhigh{background:rgba(168,85,247,.15);color:#a855f7}

@keyframes pulse{0%,100%{opacity:1}50%{opacity:.5}}
.live-dot{display:inline-block;width:8px;height:8px;background:#10b981;border-radius:50%;animation:pulse 2s infinite;margin-right:6px}

/* Font sizing for chat & content */
h1,h2,h3{font-family:'Inter',sans-serif!important}

/* Chat message font control */
.stChatMessage [data-testid="stMarkdownContainer"] {font-size:.92rem;line-height:1.6}
.stChatMessage [data-testid="stMarkdownContainer"] h2 {font-size:1.1rem;margin:12px 0 6px}
.stChatMessage [data-testid="stMarkdownContainer"] h3 {font-size:1rem;margin:10px 0 4px}
.stChatMessage [data-testid="stMarkdownContainer"] h4 {font-size:.95rem;margin:8px 0 4px}
.stChatMessage [data-testid="stMarkdownContainer"] p {font-size:.92rem;margin:4px 0}
.stChatMessage [data-testid="stMarkdownContainer"] li {font-size:.88rem}
.stChatMessage [data-testid="stMarkdownContainer"] em {font-size:.78rem;color:#94a3b8}
.stChatMessage [data-testid="stMarkdownContainer"] hr {margin:6px 0;border-color:rgba(255,255,255,.06)}
.stChatMessage [data-testid="stMarkdownContainer"] table {font-size:.84rem}
.stChatMessage [data-testid="stMarkdownContainer"] th {font-size:.8rem;padding:4px 8px}
.stChatMessage [data-testid="stMarkdownContainer"] td {font-size:.84rem;padding:3px 8px}

/* General markdown sizing */
.stMarkdown h2 {font-size:1.3rem}
.stMarkdown h3 {font-size:1.1rem}
</style>
""", unsafe_allow_html=True)

# ═══ STATE ═══
if "agent" not in st.session_state:
    st.session_state.agent = FinSageAgent()
if "messages" not in st.session_state:
    st.session_state.messages = []
if "market_data" not in st.session_state:
    st.session_state.market_data = None
if "stocks_data" not in st.session_state:
    st.session_state.stocks_data = None
if "pending_query" not in st.session_state:
    st.session_state.pending_query = None

agent = st.session_state.agent

# ═══ SIDEBAR ═══
with st.sidebar:
    st.markdown('<span class="sidebar-brand">🇮🇳 FinSage</span>', unsafe_allow_html=True)
    st.caption("Autonomous AI Financial Advisor")
    st.divider()
    st.markdown("#### 👤 Investor Profile")
    risk = st.selectbox("Risk Appetite", ["Not Set","Low","Low to Moderate","Moderate","Moderately High","High","Very High"])
    if risk != "Not Set": agent.user_profile["risk_appetite"] = risk
    horizon = st.slider("Horizon (years)", 1, 30, 5)
    agent.user_profile["investment_horizon"] = horizon
    budget = st.number_input("Monthly Budget (₹)", 500, 10000000, 10000, 500)
    agent.user_profile["monthly_budget"] = budget
    st.divider()

    st.markdown("#### ⚡ Quick Actions")
    qa = [("🏦 Investment Plan","I have 10000 rs and want to invest for 5 years get me a plan"),
          ("📈 Market Today","How is the market today"),
          ("💰 SIP Calc","Calculate SIP of 10000 for 10 years at 12 percent"),
          ("🛡️ ELSS Funds","Recommend ELSS funds for tax saving"),
          ("📊 Index Funds","Recommend index funds"),
          ("🔍 Mid Cap","Recommend mid cap funds")]
    for label, qq in qa:
        if st.button(label, use_container_width=True, key=f"qa_{label}"):
            # Don't process here — set pending query and let chat area handle it
            st.session_state.pending_query = qq
            st.rerun()

    st.divider()
    if st.button("🗑️ Clear Chat", use_container_width=True, key="clear"):
        st.session_state.messages = []
        st.session_state.agent = FinSageAgent()
        st.session_state.pending_query = None
        st.rerun()
    st.caption("⚠️ AI analysis only. Not SEBI-registered advice.")

# ═══ HERO ═══
st.markdown("""
<div class="hero">
    <p class="hero-title">FinSage</p>
    <p class="hero-sub">🇮🇳 Autonomous AI Financial Advisor &bull; Real-time AMFI &bull; Live NSE/BSE</p>
    <span class="hero-badge"><span class="live-dot"></span>LIVE DATA POWERED</span>
</div>
""", unsafe_allow_html=True)

# ═══ TICKER BAR ═══
if st.session_state.market_data is None:
    with st.spinner("Loading indices..."):
        st.session_state.market_data = get_market_context()
mkt = st.session_state.market_data
if mkt and mkt.get("indices"):
    html = '<div class="ticker-bar">'
    for idx in mkt["indices"].values():
        s = "+" if idx["change_pct"] >= 0 else ""
        c = "ticker-up" if idx["change_pct"] >= 0 else "ticker-down"
        a = "▲" if idx["change_pct"] >= 0 else "▼"
        html += f'<div class="ticker-pill {c}">{idx["name"]} ₹{idx["current_price"]:,.0f} {a} {s}{idx["change_pct"]}%</div>'
    st.markdown(html + '</div>', unsafe_allow_html=True)

# ═══ TABS ═══
tab_chat, tab_market, tab_sip, tab_explore = st.tabs(
    ["💬 Chat Advisor", "📈 Live Market", "💰 SIP Calculator", "🔍 Explore & Search Funds"])

# ─── CHAT ───
with tab_chat:
    # Handle pending query from quick actions
    if st.session_state.pending_query:
        pq = st.session_state.pending_query
        st.session_state.pending_query = None  # clear immediately

        st.session_state.messages.append({"role": "user", "content": pq})

        # Show all previous messages
        for msg in st.session_state.messages[:-1]:
            av = "💬" if msg["role"] == "user" else "🤖"
            with st.chat_message(msg["role"], avatar=av):
                st.markdown(msg["content"])

        # Show the new user message
        with st.chat_message("user", avatar="💬"):
            st.markdown(pq)

        # Process and show response
        with st.chat_message("assistant", avatar="🤖"):
            with st.spinner("⏳ Fetching live data from AMFI & NSE/BSE..."):
                try:
                    resp = agent.process_query(pq)
                except Exception as e:
                    resp = f"❌ Error processing request: {str(e)}"
            st.markdown(resp)

        st.session_state.messages.append({"role": "assistant", "content": resp})
        st.rerun()

    else:
        # Normal chat display
        if not st.session_state.messages:
            c1, c2 = st.columns([2, 1])
            with c1:
                st.markdown("""
#### 👋 Welcome to FinSage!
Ask me anything about Indian mutual funds, SIP planning, or market conditions.

**Try these:**
- 📊 *"I have ₹15,000 to invest for 7 years, make me a plan"*
- 📈 *"How is the market today?"*
- 💰 *"Calculate SIP of ₹8000 for 15 years at 14%"*
- 🔍 *"Search HDFC funds"* or *"Tell me about Parag Parikh Flexi Cap"*
- 🛡️ *"Best ELSS funds for tax saving"*
                """)
            with c2:
                st.markdown("""
#### 🎯 What you get:
- ✅ Asset allocation plan
- ✅ 2-3 fund picks per category
- ✅ Projected returns table
- ✅ Step-by-step action plan
- ✅ Live market context
- ✅ Full AMFI fund search
                """)
        else:
            for msg in st.session_state.messages:
                av = "💬" if msg["role"] == "user" else "🤖"
                with st.chat_message(msg["role"], avatar=av):
                    st.markdown(msg["content"])

    inp = st.chat_input("Ask FinSage anything about Indian markets...", key="chat_main")
    if inp:
        st.session_state.pending_query = inp
        st.rerun()

# ─── LIVE MARKET ───
with tab_market:
    st.markdown("### 📈 Live Market Dashboard")
    st.markdown('<span class="live-dot"></span><span style="color:#94a3b8;font-size:.88rem;">Real-time from NSE/BSE</span>', unsafe_allow_html=True)
    if st.button("🔄 Refresh All", key="ref_mkt"):
        st.session_state.market_data = get_market_context()
        st.session_state.stocks_data = None
        st.rerun()

    st.markdown("#### 🏛️ Indices")
    if mkt and mkt.get("indices"):
        cols = st.columns(len(mkt["indices"]))
        for i, (k, idx) in enumerate(mkt["indices"].items()):
            with cols[i]:
                s = "+" if idx["change_pct"] >= 0 else ""
                dc = "normal" if idx["change_pct"] >= 0 else "inverse"
                st.metric(idx["name"], f"₹{idx['current_price']:,.0f}", f"{s}{idx['change_pct']}%", delta_color=dc)
                st.caption(f"52W: ₹{idx['low_52w']:,.0f} — ₹{idx['high_52w']:,.0f}")
        se = {"bullish":"🟢","mildly_bullish":"🟡","neutral":"⚪","mildly_bearish":"🟠","bearish":"🔴"}
        st.info(f"{se.get(mkt['sentiment'],'⚪')} **{mkt['sentiment'].replace('_',' ').title()}** — {mkt['outlook']}")

    st.divider()
    st.markdown("#### 🏢 Top Stocks — Live Charts")
    if st.session_state.stocks_data is None:
        with st.spinner("Loading stocks..."):
            st.session_state.stocks_data = get_top_stocks(6)
    stocks = st.session_state.stocks_data or []
    for ri in range(0, len(stocks), 2):
        cols = st.columns(2)
        for ci in range(2):
            si = ri + ci
            if si >= len(stocks): break
            stk = stocks[si]
            with cols[ci]:
                s = "+" if stk["change_pct"] >= 0 else ""
                cc2 = "chg-up" if stk["change_pct"] >= 0 else "chg-dn"
                ar = "▲" if stk["change_pct"] >= 0 else "▼"
                st.markdown(f"""<div class="stock-card"><div style="display:flex;justify-content:space-between;align-items:flex-start">
<div><p class="stock-name">{stk['name']}</p><span class="stock-sector">{stk['sector']}</span></div>
<div style="text-align:right"><p class="stock-price">₹{stk['current_price']:,.2f}</p>
<span class="{cc2}">{ar} {s}{stk['change_pct']}%</span></div></div></div>""", unsafe_allow_html=True)
                if stk.get("chart_prices") and len(stk["chart_prices"]) > 2:
                    cl = "#10b981" if stk["change_pct"] >= 0 else "#ef4444"
                    fl = "rgba(16,185,129,.1)" if stk["change_pct"] >= 0 else "rgba(239,68,68,.1)"
                    fig = go.Figure(go.Scatter(x=stk["chart_dates"], y=stk["chart_prices"],
                        mode="lines", fill="tozeroy", fillcolor=fl,
                        line=dict(color=cl, width=2), hovertemplate="₹%{y:,.2f}<extra></extra>"))
                    fig.update_layout(height=130, margin=dict(l=0,r=0,t=0,b=0),
                        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                        xaxis=dict(visible=False), yaxis=dict(visible=False), showlegend=False)
                    st.plotly_chart(fig, use_container_width=True, key=f"sc_{stk['ticker']}")
                d1,d2,d3,d4 = st.columns(4)
                d1.caption(f"O: ₹{stk['open']:,.0f}")
                d2.caption(f"H: ₹{stk['high']:,.0f}")
                d3.caption(f"L: ₹{stk['low']:,.0f}")
                vs = f"{stk['volume']/1e6:.1f}M" if stk['volume']>1e6 else f"{stk['volume']/1e3:.0f}K"
                d4.caption(f"Vol: {vs}")

# ─── SIP CALC ───
with tab_sip:
    st.markdown("### 💰 SIP Return Calculator")
    c1,c2,c3 = st.columns(3)
    with c1: sa = st.number_input("Monthly SIP (₹)", 500, 10000000, 10000, 500, key="sa")
    with c2: sr = st.slider("Expected Return (%)", 1.0, 30.0, 12.0, 0.5, key="sr")
    with c3: sy = st.slider("Duration (years)", 1, 40, 10, key="sy")
    res = calculate_sip_returns(sa, sr, sy)
    m1,m2,m3,m4 = st.columns(4)
    m1.metric("💵 Invested", format_compact_currency(res["total_invested"]))
    m2.metric("📈 Returns", format_compact_currency(res["estimated_returns"]))
    m3.metric("🏆 Corpus", format_compact_currency(res["total_corpus"]))
    m4.metric("✖️ Multiplier", f"{res['total_corpus']/res['total_invested']:.1f}x")
    yl = [y["year"] for y in res["yearly_breakdown"]]
    il = [y["invested"] for y in res["yearly_breakdown"]]
    cl2 = [y["corpus"] for y in res["yearly_breakdown"]]
    rl = [y["returns"] for y in res["yearly_breakdown"]]
    fig = go.Figure()
    fig.add_trace(go.Bar(x=yl, y=il, name="Invested", marker_color="#6366f1", opacity=.85))
    fig.add_trace(go.Bar(x=yl, y=rl, name="Returns", marker_color="#10b981", opacity=.85))
    fig.add_trace(go.Scatter(x=yl, y=cl2, name="Corpus", line=dict(color="#f59e0b", width=3), mode="lines+markers"))
    fig.update_layout(barmode="stack", template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)", font=dict(family="Inter"), height=400,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1))
    st.plotly_chart(fig, use_container_width=True)
    st.markdown("#### 📋 Year-wise Breakdown")
    df = pd.DataFrame(res["yearly_breakdown"])
    df.columns = ["Year", "Invested (₹)", "Corpus (₹)", "Returns (₹)"]
    st.dataframe(df, use_container_width=True, hide_index=True)

# ─── EXPLORE & SEARCH ───
with tab_explore:
    st.markdown("### 🔍 Search Any Mutual Fund in India")
    st.caption("Search across ALL AMFI-registered mutual funds — over 40,000 schemes")

    search_query = st.text_input("🔎 Search by fund name, AMC, or type", placeholder="e.g. HDFC, Parag Parikh, midcap, ELSS...", key="fund_search")

    if search_query and len(search_query) >= 2:
        with st.spinner(f"Searching all AMFI funds for '{search_query}'..."):
            results = search_all_funds(search_query, max_results=20)
        if results:
            st.success(f"Found **{len(results)}** funds matching '{search_query}'")
            for f in results:
                with st.expander(f"📄 {f['name']}", expanded=False):
                    c1, c2 = st.columns([2, 1])
                    with c1:
                        st.markdown(f"**AMC:** {f.get('amc','N/A')} | **Code:** `{f['code']}`")
                        r = f.get('risk', 'N/A')
                        if r != 'N/A':
                            rc = r.lower().replace(" ", "").replace("to", "")
                            b = "risk-low" if ("low" in rc and "moderate" not in rc) else "risk-moderate" if "moderate" in rc else "risk-veryhigh" if "very" in rc else "risk-high"
                            st.markdown(f'Risk: <span class="risk-badge {b}">{r}</span>', unsafe_allow_html=True)
                    with c2:
                        if st.button("📡 Live NAV + Chart", key=f"nav_{f['code']}"):
                            with st.spinner("Fetching..."):
                                nav = get_fund_nav(f["code"])
                                chart = get_fund_chart_data(f["code"], period_days=365)
                            if nav:
                                st.metric("NAV", f"₹{nav['nav']:.2f}", help=f"Updated: {nav['last_updated']}")
                            if chart and chart.get("navs") and len(chart["navs"]) > 5:
                                chg = chart["change_pct"]
                                lc = "#10b981" if chg >= 0 else "#ef4444"
                                fc = "rgba(16,185,129,.12)" if chg >= 0 else "rgba(239,68,68,.12)"
                                fig = go.Figure(go.Scatter(x=chart["dates"], y=chart["navs"],
                                    mode="lines", fill="tozeroy", fillcolor=fc,
                                    line=dict(color=lc, width=2)))
                                fig.update_layout(height=180, margin=dict(l=0,r=0,t=20,b=0),
                                    paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                                    xaxis=dict(showgrid=False), yaxis=dict(showgrid=False), showlegend=False,
                                    title=dict(text=f"1Y NAV Trend ({'+' if chg>=0 else ''}{chg}%)", font=dict(size=12)))
                                st.plotly_chart(fig, use_container_width=True, key=f"chart_{f['code']}")
                            elif not nav:
                                st.error("Could not fetch data.")
        else:
            st.warning("No funds found. Try a different search term.")

    st.divider()
    st.markdown("### 📂 Browse by Category")
    categories = get_all_categories()
    sel = st.selectbox("Category", categories, format_func=get_category_display_name)
    funds = search_funds_by_category(sel)
    if funds:
        for f in funds:
            with st.expander(f"📄 {f['name']}", expanded=False):
                c1, c2, c3 = st.columns(3)
                c1.markdown(f"**AMC:** {f['amc']}")
                c2.markdown(f"**Code:** `{f['code']}`")
                rc = f['risk'].lower().replace(" ","").replace("to","")
                b = "risk-low" if ("low" in rc and "moderate" not in rc) else "risk-moderate" if "moderate" in rc else "risk-veryhigh" if "very" in rc else "risk-high"
                c3.markdown(f'<span class="risk-badge {b}">{f["risk"]}</span>', unsafe_allow_html=True)
                if st.button("📡 NAV + Chart", key=f"cat_nav_{f['code']}"):
                    with st.spinner("Fetching..."):
                        nav = get_fund_nav(f["code"])
                        chart = get_fund_chart_data(f["code"], period_days=365)
                    if nav:
                        st.success(f"✅ NAV: ₹{nav['nav']:.2f} (Updated: {nav['last_updated']})")
                    if chart and chart.get("navs") and len(chart["navs"]) > 5:
                        chg = chart["change_pct"]
                        lc = "#10b981" if chg >= 0 else "#ef4444"
                        fc = "rgba(16,185,129,.12)" if chg >= 0 else "rgba(239,68,68,.12)"
                        fig = go.Figure(go.Scatter(x=chart["dates"], y=chart["navs"],
                            mode="lines", fill="tozeroy", fillcolor=fc,
                            line=dict(color=lc, width=2)))
                        fig.update_layout(height=200, margin=dict(l=0,r=0,t=24,b=0),
                            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                            xaxis=dict(showgrid=False), yaxis=dict(showgrid=False), showlegend=False,
                            title=dict(text=f"1Y NAV Trend ({'+' if chg>=0 else ''}{chg}%)", font=dict(size=12)))
                        st.plotly_chart(fig, use_container_width=True, key=f"cat_chart_{f['code']}")
                    elif not nav:
                        st.error("Could not fetch data.")
    else:
        st.info("No funds in this category.")
