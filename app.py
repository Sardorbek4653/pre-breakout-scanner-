
import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import requests
from io import StringIO
from datetime import datetime
from zoneinfo import ZoneInfo
from concurrent.futures import ThreadPoolExecutor, as_completed

st.set_page_config(
    page_title="US Pre-Breakout Scanner",
    page_icon="📈",
    layout="wide"
)

st.title("📈 US PRE-BREAKOUT SCANNER")
st.caption("NASDAQ + NYSE | 4H Price Channel | Watchlist Signals")

# ---------------- SETTINGS ----------------

@st.cache_data(ttl=3600)
def get_us_stocks():
    urls = [
        "https://www.nasdaqtrader.com/dynamic/SymDir/nasdaqlisted.txt",
        "https://www.nasdaqtrader.com/dynamic/SymDir/otherlisted.txt"
    ]

    symbols = set()

    for url in urls:
        try:
            response = requests.get(url, timeout=20)
            response.raise_for_status()
            lines = response.text.splitlines()

            for line in lines[1:]:
                parts = line.split("|")
                if len(parts) < 2:
                    continue

                ticker = parts[0].strip().upper()

                if (
                    ticker
                    and ticker.isalnum()
                    and len(ticker) <= 5
                    and ticker not in ["FILE", "TEST"]
                ):
                    symbols.add(ticker)

        except Exception:
            pass

    return sorted(symbols)


# ---------------- 4H DATA ----------------

def get_4h_data(ticker):
    try:
        df = yf.download(
            ticker,
            period="60d",
            interval="1h",
            auto_adjust=True,
            progress=False,
            threads=False
        )

        if df.empty:
            return None

        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)

        required = ["Open", "High", "Low", "Close", "Volume"]

        if not all(c in df.columns for c in required):
            return None

        df = df[required].dropna()

        # 4 soatlik shamlarni yig'ish
        h4 = df.resample(
            "4h",
            origin="start_day"
        ).agg({
            "Open": "first",
            "High": "max",
            "Low": "min",
            "Close": "last",
            "Volume": "sum"
        })

        counts = df["Close"].resample(
            "4h",
            origin="start_day"
        ).count()

        h4["Count"] = counts

        # Kamida 3 ta soatlik sham bo'lgan 4H guruhlar
        h4 = h4[h4["Count"] >= 3].dropna()

        if len(h4) < 20:
            return None

        # Hali yopilmagan joriy 4H shamni chiqarib tashlash
        now_ny = datetime.now(ZoneInfo("America/New_York"))
        current_bucket = pd.Timestamp(
            now_ny.replace(tzinfo=None)
        ).floor("4h")

        if h4.index[-1] >= current_bucket:
            h4 = h4.iloc[:-1]

        if len(h4) < 20:
            return None

        return h4

    except Exception:
        return None


# ---------------- CHANNEL ANALYSIS ----------------

def analyze_stock(ticker):
    df = get_4h_data(ticker)

    if df is None or len(df) < 20:
        return None

    recent = df.tail(30).copy()

    x = np.arange(len(recent))

    high = recent["High"].values
    low = recent["Low"].values
    close = recent["Close"].values

    high_slope, high_intercept = np.polyfit(x, high, 1)
    low_slope, low_intercept = np.polyfit(x, low, 1)

    upper = high_slope * x + high_intercept
    lower = low_slope * x + low_intercept

    last_close = close[-1]
    upper_now = upper[-1]
    lower_now = lower[-1]

    channel_width = upper_now - lower_now

    if channel_width <= 0:
        return None

    # Swing high va low
    swing_highs = sum(
        1 for i in range(1, len(high)-1)
        if high[i] > high[i-1] and high[i] > high[i+1]
    )

    swing_lows = sum(
        1 for i in range(1, len(low)-1)
        if low[i] < low[i-1] and low[i] < low[i+1]
    )

    if swing_highs < 2 or swing_lows < 2:
        return None

    slope = (high_slope + low_slope) / 2

    if slope > last_close * 0.0005:
        channel = "Ascending"
    elif slope < -last_close * 0.0005:
        channel = "Descending"
    else:
        channel = "Horizontal"

    # Kanalga nisbatan narx joylashuvi
    distance_lower = (
        (last_close - lower_now) / channel_width
    ) * 100

    distance_upper = (
        (upper_now - last_close) / channel_width
    ) * 100

    # Volume
    avg_volume = recent["Volume"].tail(20).iloc[:-1].mean()
    current_volume = recent["Volume"].iloc[-1]

    volume_ratio = (
        current_volume / avg_volume
        if avg_volume > 0 else 0
    )

    # Breakout
    breakout = (
        last_close > upper_now
        and volume_ratio >= 1.3
    )

    # RSI
    delta = df["Close"].diff()
    gain = delta.clip(lower=0).rolling(14).mean()
    loss = -delta.clip(upper=0).rolling(14).mean()

    rs = gain / loss.replace(0, np.nan)
    rsi = (100 - (100 / (1 + rs))).iloc[-1]

    return {
        "Ticker": ticker,
        "Price": round(float(last_close), 2),
        "Channel": channel,
        "Lower Distance %": round(float(distance_lower), 2),
        "Upper Distance %": round(float(distance_upper), 2),
        "Volume Ratio": round(float(volume_ratio), 2),
        "RSI": round(float(rsi), 2) if pd.notna(rsi) else None,
        "Breakout": bool(breakout),
        "Signal": "BREAKOUT" if breakout else "WAIT",
        "4H Candle": str(df.index[-1])
    }


# ---------------- SIDEBAR ----------------

st.sidebar.header("⚙️ Scanner Settings")

market_limit = st.sidebar.selectbox(
    "Market scan limit",
    ["250", "500", "1000", "2000", "ALL"],
    index=1
)

workers = st.sidebar.slider(
    "Parallel workers",
    2, 12, 5
)

distance_filter = st.sidebar.slider(
    "Lower channel distance %",
    1, 50, 15
)

watchlist_text = st.sidebar.text_area(
    "My Watchlist",
    "MU,NVDA,AMD,MRVL,TER,FORM,QCOM,INTC,SNDK,ORCL"
)

watchlist = [
    x.strip().upper()
    for x in watchlist_text.replace("\n", ",").split(",")
    if x.strip()
]

run_scan = st.sidebar.button(
    "🚀 START SCANNER",
    type="primary",
    use_container_width=True
)

# ---------------- MAIN SCANNER ----------------

if run_scan:

    with st.spinner("AQSH aksiyalari ro'yxati yuklanmoqda..."):
        universe = get_us_stocks()

    if not universe:
        st.error("Aksiyalar ro'yxatini yuklab bo'lmadi.")
        st.stop()

    if market_limit != "ALL":
        universe = universe[:int(market_limit)]

    # Watchlistdagi aksiyalar ham albatta tekshiriladi
    scan_symbols = sorted(set(universe + watchlist))

    st.info(
        f"Jami tekshiriladigan aksiyalar: {len(scan_symbols)}"
    )

    results = []
    progress = st.progress(0)
    status = st.empty()

    with ThreadPoolExecutor(max_workers=workers) as executor:

        futures = {
            executor.submit(analyze_stock, ticker): ticker
            for ticker in scan_symbols
        }

        total = len(futures)

        for i, future in enumerate(as_completed(futures), 1):
            try:
                result = future.result()

                if result:
                    results.append(result)

            except Exception:
                pass

            progress.progress(i / total)
            status.write(f"Tekshirildi: {i}/{total}")

    if not results:
        st.warning("Hozircha natija topilmadi.")
        st.stop()

    data = pd.DataFrame(results)

    # ---------------- ALL MARKET RESULTS ----------------

    st.header("🌎 ALL US STOCKS")

    candidates = data[
        (data["Lower Distance %"] <= distance_filter)
        | (data["Breakout"])
    ].copy()

    candidates = candidates.sort_values(
        "Lower Distance %",
        ascending=True
    )

    st.metric("Topilgan aksiyalar", len(candidates))

    st.dataframe(
        candidates,
        use_container_width=True,
        hide_index=True
    )

    # ---------------- WATCHLIST SIGNALS ----------------

    st.header("⭐ MY WATCHLIST SIGNALS")

    my_stocks = data[
        data["Ticker"].isin(watchlist)
    ].copy()

    if my_stocks.empty:
        st.warning("Watchlist aksiyalari bo'yicha ma'lumot yo'q.")
    else:
        signals = my_stocks[
            my_stocks["Breakout"] == True
        ].copy()

        st.metric("Watchlist aksiyalari", len(my_stocks))
        st.metric("BREAKOUT SIGNALS", len(signals))

        st.dataframe(
            my_stocks.sort_values(
                "Breakout",
                ascending=False
            ),
            use_container_width=True,
            hide_index=True
        )

        if len(signals) > 0:
            st.success("🚨 WATCHLIST BREAKOUT SIGNAL!")

            st.dataframe(
                signals,
                use_container_width=True,
                hide_index=True
            )

        else:
            st.info("Hozircha Watchlist'da BREAKOUT signali yo'q.")

    # ---------------- DOWNLOAD ----------------

    st.download_button(
        "📥 Download all results CSV",
        data.to_csv(index=False).encode("utf-8"),
        file_name="us_scanner_results.csv",
        mime="text/csv"
    )

    st.download_button(
        "📥 Download Watchlist CSV",
        my_stocks.to_csv(index=False).encode("utf-8"),
        file_name="watchlist_results.csv",
        mime="text/csv"
    )

else:
    st.info(
        "Scanner ishga tushirish uchun chap tomondagi "
        "START SCANNER tugmasini bosing."
    )

    st.write("### Scanner imkoniyatlari")
    st.write("- NASDAQ va NYSE aksiyalarini qidirish")
    st.write("- 4H Price Channel")
    st.write("- Ascending / Descending / Horizontal")
    st.write("- Breakout va Volume tekshiruvi")
    st.write("- Watchlist uchun alohida signallar")
    
