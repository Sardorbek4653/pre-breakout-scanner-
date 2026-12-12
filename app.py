
import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import requests
import re
import time

from datetime import datetime, time as dt_time, timedelta
from zoneinfo import ZoneInfo
from concurrent.futures import ThreadPoolExecutor, as_completed

# ==================================================
# PAGE
# ==================================================

st.set_page_config(
    page_title="US Pre-Breakout Scanner",
    page_icon="📈",
    layout="wide"
)

st.title("📈 US PRE-BREAKOUT SCANNER")
st.caption("NASDAQ + NYSE | 4H Closed Candles | Pre-Breakout | Watchlist")

# ==================================================
# SETTINGS
# ==================================================

NY = ZoneInfo("America/New_York")

# ==================================================
# GET NASDAQ + NYSE STOCK LIST
# ==================================================

@st.cache_data(ttl=3600)
def get_us_stocks():

    urls = {
        "nasdaq": "https://www.nasdaqtrader.com/dynamic/SymDir/nasdaqlisted.txt",
        "other": "https://www.nasdaqtrader.com/dynamic/SymDir/otherlisted.txt"
    }

    symbols = set()

    headers = {
        "User-Agent": "Mozilla/5.0"
    }

    for market, url in urls.items():

        try:
            response = requests.get(
                url,
                headers=headers,
                timeout=30
            )

            response.raise_for_status()

            lines = response.text.splitlines()

            for line in lines[1:]:

                parts = line.split("|")

                if market == "nasdaq":

                    if len(parts) < 7:
                        continue

                    symbol = parts[0].strip().upper()
                    test_issue = parts[3].strip()
                    is_etf = parts[6].strip()

                else:

                    if len(parts) < 7:
                        continue

                    symbol = parts[0].strip().upper()
                    is_etf = parts[4].strip()
                    test_issue = parts[6].strip()

                if not symbol:
                    continue

                if symbol in ["FILE", "ACT SYMBOL"]:
                    continue

                if test_issue == "Y" or is_etf == "Y":
                    continue

                if not re.fullmatch(r"[A-Z0-9.-]+", symbol):
                    continue

                symbols.add(symbol)

        except Exception as e:
            st.warning(
                f"{market.upper()} ro'yxatini olishda xato: {e}"
            )

    return sorted(symbols)


# ==================================================
# DOWNLOAD 1H DATA AND BUILD CLOSED 4H CANDLES
# ==================================================

def get_4h_data(symbol):

    yahoo_symbol = symbol.replace(".", "-")

    try:

        df = yf.Ticker(yahoo_symbol).history(
            period="60d",
            interval="1h",
            auto_adjust=True,
            prepost=False
        )

        if df.empty:
            return None, "Yahoo Finance ma'lumot bermadi"

        required = [
            "Open", "High", "Low", "Close", "Volume"
        ]

        if not all(c in df.columns for c in required):
            return None, "Kerakli ustunlar yo'q"

        df = df[required].dropna(subset=["Close"])

        if df.empty:
            return None, "Bo'sh ma'lumot"

        if df.index.tz is None:
            df.index = df.index.tz_localize("America/New_York")
        else:
            df.index = df.index.tz_convert("America/New_York")

        now = datetime.now(NY)

        candles = []

        # Har bir savdo kunining 09:30-13:30 oralig'idagi
        # to'rtta 1H shamdan bitta 4H sham yig'iladi.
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

            # Faqat to'liq yopilgan 4H sham
            if candle_end > now:
                continue

            if len(session) != 4:
                continue

            candles.append({
                "Date": session.index[0],
                "Open": session["Open"].iloc[0],
                "High": session["High"].max(),
                "Low": session["Low"].min(),
                "Close": session["Close"].iloc[-1],
                "Volume": session["Volume"].sum()
            })

        if len(candles) < 20:
            return None, "4H tarixiy shamlar yetarli emas"

        h4 = pd.DataFrame(candles)
        h4 = h4.set_index("Date")
        h4 = h4.sort_index()

        return h4, None

    except Exception as e:
        return None, str(e)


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

    rsi = 100 - (100 / (1 + rs))

    return rsi


# ==================================================
# STOCK ANALYSIS
# ==================================================

def analyze_stock(symbol):

    df, error = get_4h_data(symbol)

    if df is None:
        return None, error

    try:

        recent = df.tail(30).copy()

        if len(recent) < 20:
            return None, "Shamlar yetarli emas"

        x = np.arange(len(recent))

        highs = recent["High"].to_numpy(dtype=float)
        lows = recent["Low"].to_numpy(dtype=float)
        closes = recent["Close"].to_numpy(dtype=float)

        # Upper channel
        high_slope, high_intercept = np.polyfit(
            x, highs, 1
        )

        # Lower channel
        low_slope, low_intercept = np.polyfit(
            x, lows, 1
        )

        upper = high_slope * x + high_intercept
        lower = low_slope * x + low_intercept

        upper_now = float(upper[-1])
        lower_now = float(lower[-1])
        price = float(closes[-1])

        width = upper_now - lower_now

        if width <= 0:
            return None, "Kanal kengligi noto'g'ri"

        # Channel position
        upper_distance = (
            (upper_now - price) / width
        ) * 100

        lower_distance = (
            (price - lower_now) / width
        ) * 100

        # Volume
        volumes = recent["Volume"]

        avg_volume = volumes.iloc[:-1].tail(20).mean()
        current_volume = float(volumes.iloc[-1])

        if pd.isna(avg_volume) or avg_volume <= 0:
            volume_ratio = 0
        else:
            volume_ratio = current_volume / avg_volume

        # RSI
        rsi_value = calculate_rsi(df["Close"]).iloc[-1]

        rsi = (
            round(float(rsi_value), 2)
            if pd.notna(rsi_value)
            else None
        )

        # Channel direction
        slope = (high_slope + low_slope) / 2

        if slope > price * 0.0005:
            channel = "Ascending"

        elif slope < -price * 0.0005:
            channel = "Descending"

        else:
            channel = "Horizontal"

        # Breakout
        breakout = (
            price > upper_now
            and volume_ratio >= 1.3
        )

        # Pre-breakout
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

        result = {

            "Ticker": symbol,

            "Price": round(price, 2),

            "Channel": channel,

            "Upper Distance %": round(
                upper_distance, 2
            ),

            "Lower Distance %": round(
                lower_distance, 2
            ),

            "Volume Ratio": round(
                volume_ratio, 2
            ),

            "RSI": rsi,

            "Signal": signal,

            "4H Candle": str(df.index[-1])

        }

        return result, None

    except Exception as e:

        return None, str(e)


# ==================================================
# SIDEBAR
# ==================================================

st.sidebar.header("⚙️ Scanner Settings")

market_limit = st.sidebar.selectbox(
    "Market scan limit",
    ["250", "500", "1000", "2000", "ALL"],
    index=1
)

workers = st.sidebar.slider(
    "Parallel workers",
    min_value=1,
    max_value=6,
    value=3
)

pre_breakout_distance = st.sidebar.slider(
    "Pre-Breakout distance %",
    min_value=1,
    max_value=30,
    value=15
)

volume_minimum = st.sidebar.slider(
    "Minimum volume ratio",
    min_value=0.1,
    max_value=3.0,
    value=0.8,
    step=0.1
)

watchlist_text = st.sidebar.text_area(
    "⭐ MY WATCHLIST",
    "MU,NVDA,AMD,MRVL,TER,FORM,QCOM,INTC,SNDK,ORCL"
)

watchlist = sorted(set(
    x.strip().upper()
    for x in watchlist_text.replace("\n", ",").split(",")
    if x.strip()
))

start_scan = st.sidebar.button(
    "🚀 START SCANNER",
    type="primary",
    use_container_width=True
)


# ==================================================
# MAIN SCANNER
# ==================================================

if start_scan:

    with st.spinner("AQSH aksiyalari ro'yxati olinmoqda..."):

        universe = get_us_stocks()

    if not universe:

        st.error(
            "NASDAQ/NYSE ro'yxatini yuklab bo'lmadi. "
            "Internet yoki ro'yxat manbasini tekshiring."
        )

        st.stop()

    st.success(
        f"Birja ro'yxatida {len(universe)} ta aksiya topildi."
    )

    if market_limit != "ALL":

        universe = universe[:int(market_limit)]

    # Watchlist aksiyalari ham majburiy tekshiriladi
    scan_symbols = sorted(
        set(universe + watchlist)
    )

    st.info(
        f"Jami tekshiriladigan aksiyalar: {len(scan_symbols)}"
    )

    results = []
    errors = []

    progress = st.progress(0)
    status = st.empty()

    total = len(scan_symbols)

    # ==================================================
    # PARALLEL SCAN
    # ==================================================

    with ThreadPoolExecutor(
        max_workers=workers
    ) as executor:

        futures = {
            executor.submit(analyze_stock, symbol): symbol
            for symbol in scan_symbols
        }

        for i, future in enumerate(
            as_completed(futures), 1
        ):

            symbol = futures[future]

            try:

                result, error = future.result()

                if result is not None:
                    results.append(result)

                elif error:
                    errors.append({
                        "Ticker": symbol,
                        "Error": error
                    })

            except Exception as e:

                errors.append({
                    "Ticker": symbol,
                    "Error": str(e)
                })

            progress.progress(i / total)

            status.write(
                f"Tekshirildi: {i}/{total} | "
                f"Natija: {len(results)} | "
                f"Xato: {len(errors)}"
            )

    # ==================================================
    # DIAGNOSTICS
    # ==================================================

    st.header("📊 SCAN STATISTICS")

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Tekshirilgan",
        total
    )

    col2.metric(
        "Tahlil muvaffaqiyatli",
        len(results)
    )

    col3.metric(
        "Xatolar",
        len(errors)
    )

    if not results:

        st.error(
            "Aksiyalar ro'yxati olindi, lekin "
            "Yahoo Finance'dan tahlil uchun ma'lumot kelmadi."
        )

        if errors:

            st.subheader("Xatolar namunasi")

            st.dataframe(
                pd.DataFrame(errors[:30]),
                use_container_width=True,
                hide_index=True
            )

        st.stop()

    data = pd.DataFrame(results)

    # ==================================================
    # ALL STOCKS
    # ==================================================

    st.header("🌎 ALL ANALYZED US STOCKS")

    st.metric(
        "Tahlil qilingan aksiyalar",
        len(data)
    )

    all_data = data.sort_values(
        "Upper Distance %",
        ascending=True
    )

    st.dataframe(
        all_data,
        use_container_width=True,
        hide_index=True
    )

    # ==================================================
    # PRE-BREAKOUT
    # ==================================================

    st.header("🔥 PRE-BREAKOUT STOCKS")

    candidates = data[
        (
            (data["Upper Distance %"] >= 0)
            &
            (data["Upper Distance %"] <= pre_breakout_distance)
            &
            (data["Volume Ratio"] >= volume_minimum)
        )
        |
        (data["Signal"] == "BREAKOUT")
    ].copy()

    candidates = candidates.sort_values(
        "Upper Distance %",
        ascending=True
    )

    st.metric(
        "Pre-Breakout / Breakout topilgan",
        len(candidates)
    )

    if len(candidates) > 0:

        st.dataframe(
            candidates,
            use_container_width=True,
            hide_index=True
        )

    else:

        st.warning(
            "Tanlangan filtrlarga mos aksiya topilmadi. "
            "Barcha tahlil qilingan aksiyalar yuqorida ko'rsatilgan."
        )

    # ==================================================
    # WATCHLIST
    # ==================================================

    st.header("⭐ MY WATCHLIST SIGNALS")

    my_stocks = data[
        data["Ticker"].isin(watchlist)
    ].copy()

    st.metric(
        "Watchlist tahlil qilingan",
        len(my_stocks)
    )

    if len(my_stocks) > 0:

        my_stocks = my_stocks.sort_values(
            "Upper Distance %",
            ascending=True
        )

        st.dataframe(
            my_stocks,
            use_container_width=True,
            hide_index=True
        )

        signals = my_stocks[
            my_stocks["Signal"].isin(
                ["BREAKOUT", "PRE-BREAKOUT"]
            )
        ]

        st.subheader("🚨 WATCHLIST SIGNALS")

        if len(signals) > 0:

            st.success(
                f"{len(signals)} ta Watchlist signali topildi."
            )

            st.dataframe(
                signals,
                use_container_width=True,
                hide_index=True
            )

        else:

            st.info(
                "Watchlist ichida hozircha signal yo'q."
            )

    else:

        st.warning(
            "Watchlist aksiyalari bo'yicha ma'lumot olinmadi."
        )

    # ==================================================
    # ERRORS
    # ==================================================

    with st.expander("⚠️ Ma'lumot olinmagan aksiyalar"):

        if errors:

            st.dataframe(
                pd.DataFrame(errors),
                use_container_width=True,
                hide_index=True
            )

        else:

            st.success("Xatolik yo'q.")

    # ==================================================
    # DOWNLOAD
    # ==================================================

    st.header("📥 DOWNLOAD RESULTS")

    st.download_button(
        "Download ALL stocks CSV",
        data=data.to_csv(index=False).encode("utf-8"),
        file_name="all_us_stocks.csv",
        mime="text/csv"
    )

    st.download_button(
        "Download PRE-BREAKOUT CSV",
        data=candidates.to_csv(index=False).encode("utf-8"),
        file_name="pre_breakout_stocks.csv",
        mime="text/csv"
    )

    st.download_button(
        "Download WATCHLIST CSV",
        data=my_stocks.to_csv(index=False).encode("utf-8"),
        file_name="watchlist.csv",
        mime="text/csv"
    )

    st.success("Scanner tekshiruvi tugadi!")


# ==================================================
# HOME SCREEN
# ==================================================

else:

    st.info(
        "Scanner ishga tushirish uchun "
        "START SCANNER tugmasini bosing."
    )

    st.subheader("Scanner imkoniyatlari")

    st.write("""
    - NASDAQ va NYSE aksiyalar ro'yxati
    - 4H yopilgan shamlar
    - Ascending / Descending / Horizontal kanallar
    - Pre-Breakout saralash
    - Breakout va Volume tekshiruvi
    - RSI indikatori
    - Alohida Watchlist signallari
    - CSV natijalarini yuklab olish
    - Xatolarni ko'rish
    """)
            
