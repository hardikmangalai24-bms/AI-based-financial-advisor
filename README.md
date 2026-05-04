# 🇮🇳 FinSage — AI Financial Advisor for Indian Markets

An autonomous, agentic AI financial advisor built exclusively for the Indian financial market. FinSage provides real-time mutual fund recommendations, SIP projections, market analysis, and risk assessments using live AMFI and NSE/BSE data.

## ✨ Features

- **🤖 Agentic Reasoning** — PLAN → ACT → OBSERVE → REFLECT → RESPOND loop
- **📊 Real-time NAV** — Live mutual fund data from AMFI via mftool
- **📈 Market Indices** — Nifty 50, Sensex, Bank Nifty via yfinance
- **💰 SIP Calculator** — Projected corpus with year-wise breakdown
- **⚖️ Risk Assessment** — AMFI Risk-o-meter for every recommendation
- **🏆 Curated Fund DB** — 37+ top-rated funds across 8 categories
- **🚀 GitHub Deploy** — One-command autonomous deployment via PyGithub
- **🎨 Premium UI** — Streamlit dashboard with glassmorphism dark theme
- **💻 CLI Mode** — Rich terminal interface for quick access

## 📦 Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/FinSage-AI.git
cd FinSage-AI

# Install dependencies
pip install -r requirements.txt

# (Optional) Set up GitHub token for deployment
cp .env.example .env
# Edit .env with your GitHub Personal Access Token
```

## 🚀 Usage

### Streamlit Dashboard
```bash
streamlit run app.py
```

### CLI Mode
```bash
python cli.py
```

### Example Queries
- "Recommend large cap funds for ₹10,000 SIP"
- "Calculate SIP of ₹5000/month for 10 years at 12%"
- "How is the market today?"
- "Tell me about Parag Parikh Flexi Cap Fund"
- "Is mid cap risky for conservative investors?"
- "Deploy the bot to GitHub"

## 🏗️ Architecture

```
FinSage/
├── agent.py          # Core reasoning engine + NLU
├── fund_tools.py     # AMFI/mftool wrapper + fund database
├── market_tools.py   # yfinance wrapper for indices
├── calculator.py     # SIP, CAGR, Sharpe math
├── github_deploy.py  # PyGithub automation
├── app.py            # Streamlit premium dashboard
├── cli.py            # Rich CLI interface
├── requirements.txt  # Dependencies
├── .env.example      # Config template
└── README.md         # Documentation
```

## 📋 Fund Categories

| Category | Funds | Risk Level |
|----------|-------|------------|
| Large Cap | Mirae, ICICI, SBI, Axis, HDFC | Very High |
| ELSS (Tax Saver) | Mirae, Quant, Axis, SBI, Kotak | Very High |
| Index Fund | UTI, HDFC, Motilal Oswal, SBI | Very High |
| Flexi Cap | PPFAS, HDFC, Quant, UTI | Very High |
| Mid Cap | Quant, HDFC, Kotak, Axis | Very High |
| Small Cap | Quant, SBI, Axis, Nippon | Very High |
| Liquid | HDFC, SBI, Axis, Kotak | Low |
| Debt | HDFC, ICICI, Axis, SBI | Low-Moderate |

## ⚠️ Disclaimer

This is AI-generated analysis for educational purposes only. It is **not** SEBI-registered investment advice. Always consult a certified financial advisor before making investment decisions.

## 📄 License

MIT License
