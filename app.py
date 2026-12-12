
import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from yfinance import EquityQuery

# ==========================================
# PAGE SETTINGS
# ==========================================
st.set_page_config(
    page_title="US Pre-Breakout Scanner",
    page_icon="📈",
    layout="wide"
)

st.title("📈 US PRE-BREAKOUT SCANNER")
st.caption("NASDAQ + NYSE | 4H Technical Scanner | Pre-Breakout & Breakout Signals")

# ==========================================
# CONSTANTS
# ==========================================
SECTORS = [
    "Technology",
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

WATCHLIST_DEFAULT = "MU,NVDA,AMD,MRVL,TER,FORM,QCOM,INTC,SNDK,ORCL"

# ==========================================
# SIDEBAR
# ==========================================
st.sidebar.header("⚙️ Scanner Settings")

min_price = st.sidebar.number_input(
    "Minimal aksiya narxi ($)",
    min_value=1.0,
    max_value=1000.0,
    value=5.0,
    step=1.0
)

cap_options = {
    "$1B+": 1_000_000_000,
    "$2B+": 2_000_000_000,
    "$5B+": 5_000_000_000,
    "$10B+": 10_000_000_000,
    "$20B+": 20_000_000_000,
    "$50B+": 50_000_000_000,
    "$100B+": 100_000_000_000
}

cap_label = st.sidebar.selectbox(
    "Minimal Market Cap",
    list(cap_options.keys()),
    index=0
)
min_cap = cap_options[cap_label]

scan_limit = st.sidebar.select_slider(
    "Skanerlanadigan aksiyalar soni",
    options=[100, 250, 500, 750, 1000, 1500, 2000, 2500],
    value=500
)

selected_sectors = st.sidebar.multiselect(
    "Sektorlarni tanlang",
    SECTORS,
    default=SECTORS
)

min_volume_ratio = st.sidebar.slider(
    "Minimal Volume Ratio",
    min_value=1.0,
    max_value=5.0,
    value=1.2,
    step=0.1
)

watchlist_text = st.sidebar.text_area(
    "Watchlist (tickerlar vergul bilan)",
    value=WATCHLIST_DEFAULT,
    height=100
)

run_market = st.sidebar.button(
    "🌎 BOZORNI SKANERLASH",
    type="primary",
    use_container_width=True
)

run_watchlist = st.sidebar.button(
    "⭐ WATCHLIST SIGNAL",
    use_container_width=True
)

# ==========================================
# YAHOO FINANCE MARKET SCREENER
# ==========================================
@st.cache_data(ttl=1800, show_spinner=False)
def get_market_stocks(minimum_cap, minimum_price, limit):
    query = EquityQuery(
        "and",
        [
            EquityQuery("gt", ["intradaymarketcap", minimum_cap]),
            EquityQuery("gt", ["intradayprice", minimum_price])
        ]
    )

    all_quotes = []
    offset = 0

    while len(all_quotes) < limit:
        size = min(250, limit - len(all_quotes))

        result = yf.screen(
            query,
            offset=offset,
            size=size,
            sortField="intradaymarketcap",
            sortAsc=False
        )

        quotes = result.get("quotes", [])

        if not quotes:
            break

        all_quotes.extend(quotes)
        offset += len(quotes)

        if len(quotes) < size:
            break

    rows = []

    for item in all_quotes:
        ticker = item.get("symbol")
        if not ticker:
            continue

        rows.append({
            "Ticker": ticker,
            "Name": item.get("shortName", ticker),
            "Price": item.get("regularMarketPrice"),
            "Market Cap": item.get("marketCap"),
            "Sector": item.get("sector", "")
        })

    df = pd.DataFrame(rows)

    if df.empty:
        return df

    df = df.drop_duplicates("Ticker")
    df["Price"] = pd.to_numeric(df["Price"], errors="coerce")
    df["Market Cap"] = pd.to_numeric(df["Market Cap"], errors="coerce")

    df = df[
        (df["Price"] >= minimum_price) &
        (df["Market Cap"] >= minimum_cap)
    ]

    return df.head(limit)


# ==========================================
# SECTOR LOOKUP
# ==========================================
def get_sector(ticker):
    try:
        info = yf.Ticker(ticker).info
        return info.get("sector", "Unknown")
    except Exception:
        return "Unknown"


def filter_sectors(df, sectors):
    if df.empty:
        return df

    if not sectors:
        return df.iloc[0:0]

    result = df.copy()

    missing = result["Sector"].isna() | (result["Sector"] == "")

    if missing.any():
        symbols = result.loc[missing, "Ticker"].tolist()
        sector_map = {}

        with ThreadPoolExecutor(max_workers=10) as executor:
            futures = {
                executor.submit(get_sector, symbol): symbol
                for symbol in symbols
            }

            for future in as_completed(futures):
                symbol = futures[future]
                try:
                    sector_map[symbol] = future.result()
                except Exception:
                    sector_map[symbol] = "Unknown"

        result.loc[missing, "Sector"] = (
            result.loc[missing, "Ticker"].map(sector_map)
        )

    return result[result["Sector"].isin(sectors)]


# ==========================================
# DOWNLOAD 4H DATA
# ==========================================
def get_4h_data(ticker):
    try:
        data = yf.download(
            ticker,
            period="730d",
            interval="1h",
            auto_adjust=True,
            progress=False,
            threads=False
        )

        if data.empty:
            return None

        if isinstance(data.columns, pd.MultiIndex):
            data.columns = data.columns.get_level_values(0)

        required = ["Open", "High", "Low", "Close", "Volume"]

        if not all(col in data.columns for col in required):
            return None

        data = data[required].dropna()

        # 1 soatlik shamlarni 4 soatlik shamga birlashtirish
        data = data.resample("4h").agg({
            "Open": "first",
            "High": "max",
            "Low": "min",
            "Close": "last",
            "Volume": "sum"
        }).dropna()

        if len(data) < 60:
            return None

        return data

    except Exception:
        return None


# ==========================================
# TECHNICAL ANALYSIS
# ==========================================
def analyze_stock(ticker):
    data = get_4h_data(ticker)

    if data is None or len(data) < 60:
        return None

    close = data["Close"]
    volume = data["Volume"]

    data["EMA20"] = close.ewm(span=20, adjust=False).mean()
    data["EMA50"] = close.ewm(span=50, adjust=False).mean()

    delta = close.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)

    avg_gain = gain.ewm(alpha=1/14, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1/14, adjust=False).mean()

    rs = avg_gain / avg_loss.replace(0, np.nan)
    data["RSI"] = 100 - (100 / (1 + rs))

    data["Average Volume"] = volume.rolling(20).mean()
    data["Volume Ratio"] = (
        volume / data["Average Volume"].replace(0, np.nan)
    )

    # Oxirgi yopilgan shamdan oldingi 20 shamning maksimumi
    data["Resistance"] = (
        data["High"].shift(1).rolling(20).max()
    )

    last = data.iloc[-1]

    price = float(last["Close"])
    ema20 = float(last["EMA20"])
    ema50 = float(last["EMA50"])
    rsi = float(last["RSI"])
    resistance = float(last["Resistance"])
    volume_ratio = float(last["Volume Ratio"])

    if not all(np.isfinite(x) for x in [
        price, ema20, ema50, rsi, resistance, volume_ratio
    ]):
        return None

    distance = ((resistance - price) / resistance) * 100

    signal = "NO SIGNAL"

    if price > resistance and volume_ratio >= 1.5:
        signal = "BREAKOUT"

    elif (
        price < resistance
        and distance >= 0
        and distance <= 5
        and ema20 > ema50
        and rsi >= 50
        and volume_ratio >= min_volume_ratio
    ):
        signal = "PRE-BREAKOUT"

    elif ema20 > ema50 and rsi >= 50:
        signal = "UPTREND"

    return {
        "Ticker": ticker,
        "Price": round(price, 2),
        "EMA20": round(ema20, 2),
        "EMA50": round(ema50, 2),
        "RSI": round(rsi, 1),
        "Volume Ratio": round(volume_ratio, 2),
        "Resistance": round(resistance, 2),
        "Distance %": round(distance, 2),
        "Signal": signal
    }


# ==========================================
# SCAN FUNCTION
# ==========================================
def scan_tickers(tickers):
    results = []
    progress = st.progress(0)
    status = st.empty()

    total = len(tickers)

    for i, ticker in enumerate(tickers):
        status.write(f"Skanerlanmoqda: {ticker} ({i+1}/{total})")

        result = analyze_stock(ticker)

        if result:
            results.append(result)

        progress.progress((i + 1) / total)

    status.success("Skanerlash tugadi.")
    progress.empty()

    return pd.DataFrame(results)


# ==========================================
# MARKET SCAN
# ==========================================
if run_market:
    st.subheader("🌎 AQSH AKSIYALARI")

    try:
        with st.spinner("Yahoo Finance orqali aksiyalar qidirilmoqda..."):
            market = get_market_stocks(
                min_cap,
                min_price,
                scan_limit
            )

        if market.empty:
            st.error(
                "Aksiyalar topilmadi. Yahoo Finance so‘rovni cheklagan "
                "bo‘lishi mumkin. Keyinroq qayta urinib ko‘ring."
            )
        else:
            st.write(f"Topilgan aksiyalar: {len(market)}")

            with st.spinner("Sektorlar tekshirilmoqda..."):
                market = filter_sectors(market, selected_sectors)

            if market.empty:
                st.warning(
                    "Tanlangan sektorlar bo‘yicha aksiyalar topilmadi."
                )
            else:
                st.write(
                    f"Tanlangan sektorlar bo‘yicha: {len(market)} ta aksiya"
                )

                tickers = market["Ticker"].tolist()

                with st.spinner("4 soatlik texnik tahlil bajarilmoqda..."):
                    results = scan_tickers(tickers)

                if results.empty:
                    st.warning("Texnik tahlil uchun yetarli ma’lumot topilmadi.")
                else:
                    results = results.merge(
                        market[["Ticker", "Name", "Sector", "Market Cap"]],
                        on="Ticker",
                        how="left"
                    )

                    results = results.sort_values(
                        ["Signal", "Volume Ratio"],
                        ascending=[True, False]
                    )

                    st.success(
                        f"Tahlil yakunlandi: {len(results)} ta aksiya"
                    )

                    col1, col2, col3 = st.columns(3)
                    col1.metric(
                        "BREAKOUT",
                        len(results[results["Signal"] == "BREAKOUT"])
                    )
                    col2.metric(
                        "PRE-BREAKOUT",
                        len(results[results["Signal"] == "PRE-BREAKOUT"])
                    )
                    col3.metric(
                        "UPTREND",
                        len(results[results["Signal"] == "UPTREND"])
                    )

                    st.dataframe(
                        results,
                        use_container_width=True,
                        hide_index=True
                    )

                    signals = results[
                        results["Signal"].isin(
                            ["BREAKOUT", "PRE-BREAKOUT"]
                        )
                    ]

                    st.subheader("🚨 Muhim signallar")

                    if signals.empty:
                        st.info("Hozircha BREAKOUT yoki PRE-BREAKOUT signali yo‘q.")
                    else:
                        st.dataframe(
                            signals,
                            use_container_width=True,
                            hide_index=True
                        )

    except Exception as e:
        st.error(f"Xatolik: {e}")
        st.info(
            "Yahoo Finance API yoki internet bilan bog‘liq muammo bo‘lishi mumkin."
        )


# ==========================================
# WATCHLIST SCAN
# ==========================================
if run_watchlist:
    st.subheader("⭐ WATCHLIST SIGNAL")

    tickers = [
        x.strip().upper()
        for x in watchlist_text.replace("\n", ",").split(",")
        if x.strip()
    ]

    tickers = list(dict.fromkeys(tickers))

    if not tickers:
        st.warning("Watchlist bo‘sh.")
    else:
        with st.spinner("Watchlist aksiyalari tahlil qilinmoqda..."):
            results = scan_tickers(tickers)

        if results.empty:
            st.warning("Watchlist bo‘yicha ma’lumot topilmadi.")
        else:
            st.dataframe(
                results,
                use_container_width=True,
                hide_index=True
            )

            signals = results[
                results["Signal"].isin(["BREAKOUT", "PRE-BREAKOUT"])
            ]

            st.subheader("🚨 WATCHLIST SIGNALLARI")

            if signals.empty:
                st.info("Hozircha Watchlist ichida kuchli signal yo‘q.")
            else:
                st.dataframe(
                    signals,
                    use_container_width=True,
                    hide_index=True
                )


# ==========================================
# FOOTER
# ==========================================
st.divider()
st.caption(
    "US PRE-BREAKOUT SCANNER | Ma’lumotlar Yahoo Finance’dan olinadi. "
    "Bu texnik indikatorlar asosidagi kuzatuv vositasi, "
    "investitsiya tavsiyasi emas."
)
