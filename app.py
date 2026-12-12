
import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
from yfinance import EquityQuery
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, time as dt_time, timedelta
from zoneinfo import ZoneInfo

st.set_page_config(
    page_title="US Stock Scanner",
    page_icon="📈",
    layout="wide"
)

st.title("📈 US STOCK PRE-BREAKOUT SCANNER")
st.caption("NASDAQ + NYSE | Large & Mid Cap | Sector Scanner | 4H")

# ==================================================
# SECTORS
# ==================================================

SECTORS = [
    "Technology",
    "Semiconductors",
    "Healthcare",
    "Financial Services",
    "Industrials",
    "Energy",
    "Communication Services",
    "Consumer Cyclical",
    "Consumer Defensive",
    "Basic Materials",
    "Utilities",
    "Real Estate"
]

CAP_OPTIONS = {
    "$1B - $5B": (1, 5),
    "$5B - $10B": (5, 10),
    "$10B - $20B": (10, 20),
    "$20B - $50B": (20, 50),
    "$50B - $100B": (50, 100),
    "$100B+": (100, None),
    "$1B+": (1, None)
}

NY = ZoneInfo("America/New_York")


# ==================================================
# YAHOO FINANCE STOCK SCREENER
# ==================================================

def get_market_stocks(min_cap, max_cap, limit):

    conditions = [
        EquityQuery("gt", ["intradaymarketcap", min_cap * 1_000_000_000])
    ]

    if max_cap is not None:
        conditions.append(
            EquityQuery("lt", ["intradaymarketcap", max_cap * 1_000_000_000])
        )

    query = EquityQuery("and", conditions)

    stocks = {}
    offset = 0
    page_size = 250

    while len(stocks) < limit:

        response = yf.screen(
            query,
            offset=offset,
            size=min(page_size, limit - len(stocks)),
            sortField="intradaymarketcap",
            sortAsc=False
        )

        quotes = response.get("quotes", [])

        if not quotes:
            break

        for item in quotes:

            symbol = item.get("symbol")
            market_cap = item.get("marketCap")
            price = item.get("regularMarketPrice")

            if not symbol or not market_cap or not price:
                continue

            if float(price) < 5:
                continue

            exchange = item.get("exchange", "")

            if exchange not in ["NMS", "NGM", "NCM", "NYQ", "ASE"]:
                continue

            sector = item.get("sector", "Unknown")
            industry = item.get("industry", "Unknown")

            stocks[symbol] = {
                "Ticker": symbol,
                "Name": item.get("shortName", symbol),
                "Market Cap ($B)": round(float(market_cap) / 1e9, 2),
                "Price": round(float(price), 2),
                "Sector": sector,
                "Industry": industry,
                "Exchange": exchange
            }

        offset += len(quotes)

        if len(quotes) < page_size:
            break

        if offset >= 10000:
            break

    return list(stocks.values())


# ==================================================
# GET 4H CLOSED CANDLES
# ==================================================

def get_4h_data(symbol):

    try:

        ticker = yf.Ticker(symbol)

        df = ticker.history(
            period="60d",
            interval="1h",
            auto_adjust=True,
            prepost=False
        )

        if df.empty:
            return None

        required = ["Open", "High", "Low", "Close", "Volume"]

        if not all(c in df.columns for c in required):
            return None

        df = df[required].dropna(subset=["Close"])

        if df.index.tz is None:
            df.index = df.index.tz_localize(NY)
        else:
            df.index = df.index.tz_convert(NY)

        now = datetime.now(NY)
        candles = []

        for day, group in df.groupby(df.index.date):

            session = group[
                (group.index.time >= dt_time(9, 30))
                & (group.index.time < dt_time(13, 30))
            ]

            if len(session) < 4:
                continue

            session = session.iloc[:4]

            candle_end = (
                session.index[0].to_pydatetime()
                + timedelta(hours=4)
            )

            if candle_end > now:
                continue

            candles.append({
                "Date": session.index[0],
                "Open": session["Open"].iloc[0],
                "High": session["High"].max(),
                "Low": session["Low"].min(),
                "Close": session["Close"].iloc[-1],
                "Volume": session["Volume"].sum()
            })

        if len(candles) < 25:
            return None

        result = pd.DataFrame(candles)
        result = result.set_index("Date").sort_index()

        return result

    except Exception:
        return None


# ==================================================
# RSI
# ==================================================

def calculate_rsi(series, period=14):

    delta = series.diff()

    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)

    avg_gain = gain.rolling(period).mean()
    avg_loss = loss.rolling(period).mean()

    rs = avg_gain / avg_loss.replace(0, np.nan)

    return 100 - (100 / (1 + rs))


# ==================================================
# TECHNICAL ANALYSIS
# ==================================================

def analyze_stock(stock):

    symbol = stock["Ticker"]

    df = get_4h_data(symbol)

    if df is None:
        return None

    try:

        close = df["Close"]

        price = float(close.iloc[-1])

        ema20 = close.ewm(span=20, adjust=False).mean().iloc[-1]
        ema50 = close.ewm(span=50, adjust=False).mean().iloc[-1]

        rsi = calculate_rsi(close).iloc[-1]

        recent = df.tail(30)

        # Kanalni oxirgi yopilgan shamdan oldingi
        # 29 ta sham asosida hisoblash
        history = recent.iloc[:-1]

        x = np.arange(len(history))

        upper_slope, upper_intercept = np.polyfit(
            x, history["High"].values, 1
        )

        lower_slope, lower_intercept = np.polyfit(
            x, history["Low"].values, 1
        )

        upper_now = (
            upper_slope * len(history) + upper_intercept
        )

        lower_now = (
            lower_slope * len(history) + lower_intercept
        )

        width = upper_now - lower_now

        if width <= 0:
            return None

        upper_distance = (
            (upper_now - price) / width
        ) * 100

        lower_distance = (
            (price - lower_now) / width
        ) * 100

        slope = (upper_slope + lower_slope) / 2

        if slope > price * 0.0005:
            channel = "Ascending"
        elif slope < -price * 0.0005:
            channel = "Descending"
        else:
            channel = "Horizontal"

        avg_volume = recent["Volume"].iloc[:-1].tail(20).mean()
        current_volume = float(recent["Volume"].iloc[-1])

        volume_ratio = (
            current_volume / avg_volume
            if avg_volume > 0 else 0
        )

        breakout = (
            price > upper_now
            and volume_ratio >= 1.3
        )

        pre_breakout = (
            0 <= upper_distance <= 15
            and volume_ratio >= 0.8
        )

        if breakout:
            signal = "BREAKOUT"
        elif pre_breakout:
            signal = "PRE-BREAKOUT"
        else:
            signal = "WAIT"

        return {
            **stock,
            "Price": round(price, 2),
            "EMA20": round(float(ema20), 2),
            "EMA50": round(float(ema50), 2),
            "RSI": round(float(rsi), 2) if pd.notna(rsi) else None,
            "Channel": channel,
            "Upper Distance %": round(float(upper_distance), 2),
            "Lower Distance %": round(float(lower_distance), 2),
            "Volume Ratio": round(float(volume_ratio), 2),
            "Trend": "BULLISH" if ema20 > ema50 else "BEARISH",
            "Signal": signal,
            "Last 4H Candle": str(df.index[-1])
        }

    except Exception:
        return None


# ==================================================
# SIDEBAR
# ==================================================

st.sidebar.header("⚙️ SCANNER SETTINGS")

cap_choice = st.sidebar.selectbox(
    "Market Capitalization",
    list(CAP_OPTIONS.keys()),
    index=6
)

min_cap, max_cap = CAP_OPTIONS[cap_choice]

selected_sectors = st.sidebar.multiselect(
    "Select Sectors",
    SECTORS,
    default=["Technology", "Healthcare", "Semiconductors"]
)

scan_limit = st.sidebar.selectbox(
    "Number of stocks",
    [100, 250, 500, 1000, 2000],
    index=2
)

min_price = st.sidebar.number_input(
    "Minimum stock price ($)",
    min_value=5.0,
    value=5.0,
    step=1.0
)

max_price = st.sidebar.number_input(
    "Maximum stock price ($)",
    min_value=5.0,
    value=10000.0,
    step=50.0
)

min_volume_ratio = st.sidebar.slider(
    "Minimum Volume Ratio",
    0.1, 3.0, 0.8, 0.1
)

max_workers = st.sidebar.slider(
    "Parallel Workers",
    1, 6, 3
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

start = st.sidebar.button(
    "🚀 START SCANNER",
    type="primary",
    use_container_width=True
)


# ==================================================
# RUN SCANNER
# ==================================================

if start:

    if not selected_sectors:
        st.error("Kamida bitta sektorni tanlang.")
        st.stop()

    if max_price < min_price:
        st.error("Maximum price minimum price'dan katta bo'lishi kerak.")
        st.stop()

    st.header("1. MARKET STOCKS")

    try:

        with st.spinner("Yahoo Finance'dan aksiyalar olinmoqda..."):

            stocks = get_market_stocks(
                min_cap,
                max_cap,
                scan_limit
            )

        if not stocks:
            st.error(
                "Yahoo Finance aksiyalar bermadi. "
                "Keyinroq qayta urinib ko'ring."
            )
            st.stop()

        market = pd.DataFrame(stocks)

        # Narx filtri
        market = market[
            (market["Price"] >= min_price)
            & (market["Price"] <= max_price)
        ].copy()

        # Sektor filtri
        if "Semiconductors" in selected_sectors:

            semiconductor = market[
                market["Industry"].astype(str).str.contains(
                    "semiconductor", case=False, na=False
                )
            ]

        else:
            semiconductor = pd.DataFrame()

        normal_sectors = [
            s for s in selected_sectors
            if s != "Semiconductors"
        ]

        if normal_sectors:
            regular = market[
                market["Sector"].isin(normal_sectors)
            ]
        else:
            regular = pd.DataFrame()

        market = pd.concat(
            [regular, semiconductor]
        ).drop_duplicates("Ticker")

        # Watchlist aksiyalarini ham qo'shish
        existing = set(market["Ticker"].tolist())

        missing_watchlist = [
            s for s in watchlist if s not in existing
        ]

        watchlist_stocks = []

        for symbol in missing_watchlist:

            try:
                info = yf.Ticker(symbol).info

                cap = info.get("marketCap", 0)
                price = info.get("currentPrice") or info.get("regularMarketPrice", 0)

                if not cap or not price:
                    continue

                if cap < min_cap * 1e9:
                    continue

                if max_cap is not None and cap > max_cap * 1e9:
                    continue

                if price < min_price or price > max_price:
                    continue

                watchlist_stocks.append({
                    "Ticker": symbol,
                    "Name": info.get("shortName", symbol),
                    "Market Cap ($B)": round(cap / 1e9, 2),
                    "Price": round(price, 2),
                    "Sector": info.get("sector", "Unknown"),
                    "Industry": info.get("industry", "Unknown"),
                    "Exchange": info.get("exchange", "Unknown")
                })

            except Exception:
                pass

        if watchlist_stocks:
            market = pd.concat([
                market,
                pd.DataFrame(watchlist_stocks)
            ]).drop_duplicates("Ticker")

        if market.empty:
            st.warning("Tanlangan sektor va filtrlarga mos aksiyalar yo'q.")
            st.stop()

        st.success(
            f"Tanlangan filtrlarga mos {len(market)} ta aksiya topildi."
        )

        st.dataframe(
            market,
            use_container_width=True,
            hide_index=True
        )

    except Exception as e:

        st.error(f"Market screener xatosi: {e}")
        st.stop()

    # ==================================================
    # TECHNICAL SCAN
    # ==================================================

    st.header("2. TECHNICAL ANALYSIS")

    stocks_list = market.to_dict("records")

    results = []
    progress = st.progress(0)
    status = st.empty()

    with ThreadPoolExecutor(max_workers=max_workers) as executor:

        futures = {
            executor.submit(analyze_stock, stock): stock["Ticker"]
            for stock in stocks_list
        }

        for i, future in enumerate(as_completed(futures), 1):

            try:
                result = future.result()

                if result:
                    results.append(result)

            except Exception:
                pass

            progress.progress(i / len(futures))

            status.write(
                f"Tekshirildi: {i}/{len(futures)} | "
                f"Muvaffaqiyatli: {len(results)}"
            )

    if not results:
        st.error(
            "4H tahlil uchun ma'lumot olinmadi. "
            "Yahoo Finance interval cheklovlarini tekshiring."
        )
        st.stop()

    data = pd.DataFrame(results)

    # ==================================================
    # ALL ANALYZED STOCKS
    # ==================================================

    st.header("3. ALL ANALYZED STOCKS")

    st.metric("Tahlil qilingan aksiyalar", len(data))

    st.dataframe(
        data.sort_values("Market Cap ($B)", ascending=False),
        use_container_width=True,
        hide_index=True
    )

    # ==================================================
    # PRE-BREAKOUT
    # ==================================================

    st.header("4. 🔥 PRE-BREAKOUT / BREAKOUT")

    candidates = data[
        (
            (data["Upper Distance %"] >= 0)
            & (data["Upper Distance %"] <= 15)
            & (data["Volume Ratio"] >= min_volume_ratio)
            & (data["Trend"] == "BULLISH")
        )
        | (data["Signal"] == "BREAKOUT")
    ].copy()

    candidates = candidates.sort_values(
        "Upper Distance %",
        ascending=True
    )

    st.metric("Topilgan signallar", len(candidates))

    st.dataframe(
        candidates,
        use_container_width=True,
        hide_index=True
    )

    # ==================================================
    # WATCHLIST
    # ==================================================

    st.header("5. ⭐ MY WATCHLIST")

    my_stocks = data[
        data["Ticker"].isin(watchlist)
    ].copy()

    st.metric("Watchlist natijalari", len(my_stocks))

    st.dataframe(
        my_stocks,
        use_container_width=True,
        hide_index=True
    )

    # ==================================================
    # DOWNLOAD
    # ==================================================

    st.header("6. DOWNLOAD")

    st.download_button(
        "Download All Stocks",
        data.to_csv(index=False).encode("utf-8"),
        "all_stocks.csv",
        "text/csv"
    )

    st.download_button(
        "Download Signals",
        candidates.to_csv(index=False).encode("utf-8"),
        "breakout_signals.csv",
        "text/csv"
    )

    st.download_button(
        "Download Watchlist",
        my_stocks.to_csv(index=False).encode("utf-8"),
        "watchlist.csv",
        "text/csv"
    )

    st.success("Scanner tugadi!")


else:

    st.info("Chap tomondan sektor va Market Cap tanlang, so'ng START SCANNER bosing.")

    st.subheader("Scanner imkoniyatlari")

    st.write("""
    - $1B dan yuqori kompaniyalar
    - Penny stocks chiqarib tashlanadi
    - Market Cap bo'yicha filtr
    - 12 ta sektor tanlash imkoniyati
    - 4H texnik tahlil
    - EMA20 / EMA50
    - RSI
    - Pre-Breakout / Breakout
    - Alohida Watchlist
    """)
    
