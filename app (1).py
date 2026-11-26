import streamlit as st
import pandas as pd
from core import DEFAULT_WATCHLIST, load, add_indicators, get_signal, position_size

st.set_page_config(page_title="NSE Learning Assistant", layout="wide")
st.title("NSE Learning Assistant")
st.caption("Educational tool. Signals are trend readings, not investment advice. Markets can move against any signal.")

if "watchlist" not in st.session_state:
    st.session_state.watchlist = DEFAULT_WATCHLIST.copy()

tab1, tab2, tab3, tab4 = st.tabs(["Analyse a stock", "Watchlist scan", "Risk calculator", "Learn"])

with tab1:
    sym = st.text_input("NSE symbol (e.g. RELIANCE, TCS, NIFTYBEES, or ^NSEI for Nifty 50)", "RELIANCE").upper().strip()
    if sym:
        df = load(sym)
        if df.empty:
            st.error("No data found. Check the symbol.")
        else:
            df = add_indicators(df)
            label, score, reasons = get_signal(df)
            c1, c2, c3 = st.columns(3)
            c1.metric("Last close (Rs)", f"{df.Close.iloc[-1]:,.2f}")
            c2.metric("RSI (14)", f"{df.RSI.iloc[-1]:.0f}")
            c3.metric("Trend read", label)
            st.line_chart(df[["Close", "SMA50", "SMA200"]].tail(300))
            st.subheader("Why")
            for r in reasons:
                st.write(r)
            if st.button("Add to watchlist") and sym not in st.session_state.watchlist:
                st.session_state.watchlist.append(sym)

with tab2:
    st.write("Watchlist:", ", ".join(st.session_state.watchlist))
    extra = st.text_input("Edit watchlist (comma separated)", ",".join(st.session_state.watchlist))
    st.session_state.watchlist = [s.strip().upper() for s in extra.split(",") if s.strip()]
    if st.button("Scan now"):
        rows = []
        for s in st.session_state.watchlist:
            d = load(s)
            if len(d) < 200:
                continue
            d = add_indicators(d)
            label, score, _ = get_signal(d)
            rows.append({"Symbol": s, "Close": round(d.Close.iloc[-1], 2),
                         "RSI": round(d.RSI.iloc[-1]), "Score": score, "Trend read": label})
        st.dataframe(pd.DataFrame(rows), use_container_width=True)

with tab3:
    st.write("Decide your exit BEFORE you enter. This tells you how many shares to buy.")
    a, b = st.columns(2)
    capital = a.number_input("Total capital (Rs)", 1000.0, value=50000.0, step=1000.0)
    risk = a.slider("Max loss you accept on this trade (% of capital)", 0.25, 2.0, 1.0, 0.25)
    entry = b.number_input("Entry price (Rs)", 1.0, value=100.0)
    stop = b.number_input("Stop-loss price (Rs)", 1.0, value=95.0)
    qty, cost = position_size(capital, risk, entry, stop)
    st.metric("Shares to buy", qty)
    st.write(f"Investment: Rs {cost:,.0f} | Max loss if stop hits: Rs {capital * risk / 100:,.0f}")
    if cost > capital * 0.25:
        st.warning("This is over 25% of your capital in one stock. Consider a smaller position.")

with tab4:
    st.markdown("""
**Step 1: Basics (weeks 1-2)**
Demat and trading account, NSE vs BSE, Nifty 50, Sensex, market hours (9:15-15:30), delivery vs intraday, brokerage, STT, DP charges.

**Step 2: Mutual funds and index funds**
Index fund vs active fund, expense ratio, SIP, direct vs regular plans, ELSS. Most beginners start here.

**Step 3: Reading a company**
P/E, ROE, debt-to-equity, revenue and profit growth, promoter holding. Read screener.in and annual reports.

**Step 4: IPOs**
Read the RHP, check the fresh issue vs offer-for-sale split, valuation vs peers, use of proceeds, GMP is unreliable. Apply with money you can leave locked.

**Step 5: Risk**
Diversify, position sizing, stop-loss, never borrow to invest, keep an emergency fund first.

**Step 6: Paper trade**
Track hypothetical trades for 3 months before using significant money.

**Resources:** Zerodha Varsity (free), NSE Academy, SEBI Investor portal (investor.sebi.gov.in), Screener.in.
""")
