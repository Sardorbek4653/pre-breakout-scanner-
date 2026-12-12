
import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np

from yfinance import EquityQuery

st.set_page_config(
    page_title="US Pre-Breakout Scanner",
    page_icon="📈",
    layout="wide"
)

st.title("📈 US PRE-BREAKOUT SCANNER")
st.caption("NASDAQ + NYSE | Custom Market Cap | Daily + 4H Price Channels")

# =========================================================
# SIDEBAR SETTINGS — DAILY PRE-BREAKOUT SCANNER
# =========================================================

st.sidebar.header("Daily Scanner sozlamalari")

sector_options = [
    "Technology", "Healthcare", "Financial Services",
    "Consumer Cyclical", "Consumer Defensive", "Industrials",
    "Energy", "Basic Materials", "Communication Services",
    "Real Estate", "Utilities"
]

selected_sectors = st.sidebar.multiselect(
    "Sektor tanlash (bo'sh = barcha sektorlar)",
    options=sector_options,
    default=[]
)

st.sidebar.subheader("Market Cap ($ Billion)")
min_cap_b = st.sidebar.number_input(
    "Min Market Cap ($B)", min_value=0.0, value=1.0, step=0.5
)
max_cap_b = st.sidebar.number_input(
    "Max Market Cap ($B)", min_value=0.0, value=500.0, step=5.0
)

min_cap = int(min_cap_b * 1_000_000_000)
max_cap = int(max_cap_b * 1_000_000_000)

distance_limit = st.sidebar.slider("Resistance masofasi (%)", 1.0, 10.0, 5.0)
range_limit = st.sidebar.slider("Konsolidatsiya diapazoni (%)", 3.0, 25.0, 15.0)
max_stocks = st.sidebar.selectbox(
    "Tekshiriladigan aksiyalar soni", [250, 500, 750, 1000], index=1
)
require_trend = st.sidebar.checkbox("EMA20 > EMA50 sharti", False)

st.sidebar.divider()
st.sidebar.header("4H Channel Scanner qamrovi")
channel_scope = st.sidebar.selectbox(
    "Qancha aksiya tekshirilsin?",
    ["Barcha mavjud aksiyalar", "500", "1000", "2000", "5000"],
    index=0,
    help="Barcha mavjud aksiyalar tanlansa, Yahoo screener qaytargan barcha mos NASDAQ/NYSE aksiyalari olinadi. Juda uzoq davom etishi mumkin."
)
channel_limit = None if channel_scope == "Barcha mavjud aksiyalar" else int(channel_scope)

if min_cap_b > max_cap_b:
    st.sidebar.error("Min Market Cap Max qiymatidan katta bo'lishi mumkin emas.")

# =========================================================
# SHARED DATA HELPERS
# =========================================================

@st.cache_data(ttl=3600, show_spinner=False)
def get_stock_sector(ticker):
    try:
        info = yf.Ticker(ticker).get_info()
        return info.get("sector", "Unknown")
    except Exception:
        return "Unknown"


def get_universe(limit, min_market_cap, max_market_cap):
    """
    limit=None bo'lsa Yahoo screener qaytargan barcha mos aksiyalarni
    sahifalab oladi. limit son bo'lsa shu miqdorgacha oladi.
    """
    query = EquityQuery("and", [
        EquityQuery("eq", ["region", "us"]),
        EquityQuery("gte", ["intradaymarketcap", min_market_cap]),
        EquityQuery("lte", ["intradaymarketcap", max_market_cap]),
        EquityQuery("is-in", ["exchange", "NMS", "NYQ"])
    ])

    stocks = []
    offset = 0
    page_size = 250

    while True:
        if limit is not None and len(stocks) >= limit:
            break

        size = page_size if limit is None else min(page_size, limit - len(stocks))
        data = yf.screen(
            query,
            offset=offset,
            size=size,
            sortField="intradaymarketcap",
            sortAsc=False
        )
        quotes = data.get("quotes", [])
        if not quotes:
            break

        stocks.extend(quotes)
        offset += len(quotes)

        if len(quotes) < size:
            break

    unique = {}
    for item in stocks:
        symbol = item.get("symbol")
        if symbol:
            unique[symbol] = item

    result = list(unique.values())
    return result if limit is None else result[:limit]


def filter_by_sector(universe, sectors):
    if not sectors:
        return universe

    filtered = []
    for stock in universe:
        ticker = stock.get("symbol")
        if ticker and get_stock_sector(ticker) in sectors:
            filtered.append(stock)
    return filtered


# =========================================================
# DAILY PRE-BREAKOUT ANALYSIS
# =========================================================

def analyze_daily(ticker):
    df = yf.Ticker(ticker).history(
        period="6mo", interval="1d", auto_adjust=True
    )

    if df.empty or len(df) < 55:
        return None, "Ma'lumot yetarli emas"

    close, high, low, volume = df["Close"], df["High"], df["Low"], df["Volume"]
    price = float(close.iloc[-1])

    resistance = high.shift(1).rolling(20).max().iloc[-1]
    if pd.isna(resistance) or resistance <= 0:
        return None, "Resistance aniqlanmadi"

    distance = (resistance - price) / resistance * 100
    ema20 = close.ewm(span=20).mean().iloc[-1]
    ema50 = close.ewm(span=50).mean().iloc[-1]

    delta = close.diff()
    gain = delta.clip(lower=0).rolling(14).mean()
    loss = -delta.clip(upper=0).rolling(14).mean()
    rs = gain / loss.replace(0, np.nan)
    rsi_value = (100 - (100 / (1 + rs))).iloc[-1]

    avg_volume = volume.iloc[-21:-1].mean()
    volume_ratio = volume.iloc[-1] / avg_volume if avg_volume and avg_volume > 0 else 0
    range_pct = (high.iloc[-10:].max() - low.iloc[-10:].min()) / price * 100

    reasons = []
    if distance <= 0:
        reasons.append("Resistance buzilgan")
    elif distance > distance_limit:
        reasons.append("Resistance uzoq")
    if range_pct > range_limit:
        reasons.append("Konsolidatsiya zaif")
    if require_trend and ema20 <= ema50:
        reasons.append("EMA trend mos emas")

    if reasons:
        return None, ", ".join(reasons)

    score = 0
    if distance <= 2:
        score += 30
    elif distance <= 3:
        score += 25
    else:
        score += 15
    if ema20 > ema50:
        score += 20
    if pd.notna(rsi_value) and 50 <= rsi_value <= 70:
        score += 20
    if volume_ratio >= 1.2:
        score += 15
    if range_pct <= 8:
        score += 15

    return {
        "Ticker": ticker,
        "Narx": round(price, 2),
        "Resistance": round(float(resistance), 2),
        "Masofa %": round(float(distance), 2),
        "RSI": round(float(rsi_value), 1) if pd.notna(rsi_value) else None,
        "Volume x": round(float(volume_ratio), 2),
        "EMA20 > EMA50": "Ha" if ema20 > ema50 else "Yo'q",
        "Range %": round(float(range_pct), 2),
        "Score": score
    }, "Nomzod"


# =========================================================
# 4H PRICE CHANNEL DETECTION
# =========================================================

@st.cache_data(ttl=900, show_spinner=False)
def get_4h_data(ticker):
    """
    Yahoo Finance'dan 1 soatlik ma'lumot olib, 4 soatlik shamga yig'adi.
    Yahoo 4h intervalini barcha holatda bermagani uchun 1h ishlatiladi.
    """
    raw = yf.Ticker(ticker).history(
        period="60d", interval="1h", auto_adjust=True,
        prepost=False
    )
    if raw.empty:
        return pd.DataFrame()

    raw = raw[~raw.index.duplicated(keep="last")].sort_index()
    # AQSH muntazam savdo sessiyasi: 09:30–16:00 New York vaqti.
    # Har bir sessiya alohida yig'iladi; 4 soatlik to'liq sham va
    # sessiya oxiridagi qisqa sham alohida ko'rinishi mumkin.
    frames = []
    for _, day in raw.groupby(raw.index.date):
        if day.empty:
            continue
        day = day.between_time("09:30", "16:00", inclusive="left")
        if day.empty:
            continue
        bars = day.resample(
            "4h", origin="start_day", offset="9h30min",
            label="right", closed="left"
        ).agg({
            "Open": "first", "High": "max", "Low": "min",
            "Close": "last", "Volume": "sum"
        }).dropna(subset=["Open", "High", "Low", "Close"])
        frames.append(bars)

    if not frames:
        return pd.DataFrame()

    result = pd.concat(frames).sort_index()
    return result.dropna()


def find_pivots(series, left=2, right=2, high_pivot=True):
    values = series.to_numpy(dtype=float)
    points = []
    for i in range(left, len(values) - right):
        window = values[i-left:i+right+1]
        if high_pivot and values[i] == np.max(window):
            points.append(i)
        elif not high_pivot and values[i] == np.min(window):
            points.append(i)
    return points


def detect_price_channel(df, ticker, proximity_pct=2.0):
    if df.empty or len(df) < 25:
        return None, "4H ma'lumot yetarli emas"

    # Hozir shakllanayotgan oxirgi shamdan foydalanmaslik uchun
    # faqat yakunlangan shamlar olinadi. Yahoo vaqt belgisi kechikishi
    # mumkin; shuning uchun bu natija real-time kafolat emas.
    data = df.copy().tail(80)
    if len(data) < 25:
        return None, "Shamlar soni kam"

    highs = find_pivots(data["High"], high_pivot=True)
    lows = find_pivots(data["Low"], high_pivot=False)

    if len(highs) < 2 or len(lows) < 2:
        return None, "Kamida 2 ta swing high va 2 ta swing low topilmadi"

    # Eng so'nggi 5 ta pivotning har biridan regressiya chizig'i olinadi.
    hi_idx = np.array(highs[-5:], dtype=float)
    lo_idx = np.array(lows[-5:], dtype=float)
    hi_y = data["High"].iloc[hi_idx.astype(int)].to_numpy(dtype=float)
    lo_y = data["Low"].iloc[lo_idx.astype(int)].to_numpy(dtype=float)

    upper_slope, upper_intercept = np.polyfit(hi_idx, hi_y, 1)
    lower_slope, lower_intercept = np.polyfit(lo_idx, lo_y, 1)

    x_now = len(data) - 1
    upper_now = upper_slope * x_now + upper_intercept
    lower_now = lower_slope * x_now + lower_intercept

    if not np.isfinite(upper_now) or not np.isfinite(lower_now) or upper_now <= lower_now:
        return None, "Kanal chiziqlari to'g'ri joylashmagan"

    price = float(data["Close"].iloc[-1])
    if price <= 0:
        return None, "Narx xato"

    width_pct = (upper_now - lower_now) / price * 100
    if width_pct < 1.0 or width_pct > 30.0:
        return None, "Kanal kengligi me'yordan tashqarida"

    # Ikki trendline parallel bo'lishi kerak: narxga nisbatan slope farqi.
    slope_gap_pct = abs(upper_slope - lower_slope) / price * 100
    if slope_gap_pct > 0.20:
        return None, "Yuqori va pastki chiziqlar parallel emas"

    avg_slope_pct = ((upper_slope + lower_slope) / 2) / price * 100
    if avg_slope_pct > 0.03:
        direction = "Ko'tariluvchi"
    elif avg_slope_pct < -0.03:
        direction = "Tushuvchi"
    else:
        direction = "Gorizontal"

    # Pivotlar chiziqqa qanchalik yaqin joylashganini tekshirish.
    upper_fit = upper_slope * hi_idx + upper_intercept
    lower_fit = lower_slope * lo_idx + lower_intercept
    upper_error = np.mean(np.abs(hi_y - upper_fit) / hi_y) * 100
    lower_error = np.mean(np.abs(lo_y - lower_fit) / lo_y) * 100
    if upper_error > 2.5 or lower_error > 2.5:
        return None, "Swing nuqtalari trendline'ga mos kelmadi"

    distance_lower = (price - lower_now) / lower_now * 100
    near_lower = -0.5 <= distance_lower <= proximity_pct

    return {
        "Ticker": ticker,
        "Yo'nalish": direction,
        "4H Close": round(price, 2),
        "Pastki chiziq": round(float(lower_now), 2),
        "Yuqori chiziq": round(float(upper_now), 2),
        "Pastki chiziqqacha %": round(float(distance_lower), 2),
        "Kanal kengligi %": round(float(width_pct), 2),
        "Swing High": len(highs),
        "Swing Low": len(lows),
        "Pastki chiziqqa yaqin": "HA" if near_lower else "Yo'q"
    }, "Kanal topildi"


# =========================================================
# TABS
# =========================================================

daily_tab, channel_tab = st.tabs([
    "📈 Daily Pre-Breakout Scanner",
    "📐 4H Price Channel Scanner"
])

with daily_tab:
    st.subheader("Daily Pre-Breakout")
    st.caption("Oldingi kundalik scanner filtrlari va Score tizimi saqlangan.")

    if st.button("🚀 AKSIYALARNI SKANERLASH", key="daily_scan"):
        if min_cap_b > max_cap_b:
            st.error("Min Market Cap Max Market Cap'dan katta!")
            st.stop()

        try:
            with st.spinner("Yahoo Finance aksiyalar ro'yxatini yuklamoqda..."):
                universe = get_universe(max_stocks, min_cap, max_cap)

            if not universe:
                st.error("Aksiyalar ro'yxati kelmadi. Keyinroq qayta urinib ko'ring.")
                st.stop()

            st.success(f"{len(universe)} ta aksiya Market Cap filtri bo'yicha olindi.")

            if selected_sectors:
                with st.spinner("Sektorlar tekshirilmoqda..."):
                    universe = filter_by_sector(universe, selected_sectors)
                st.info(f"Sektor filtridan keyin {len(universe)} ta aksiya qoldi.")

            if not universe:
                st.warning("Tanlangan sektorda aksiyalar topilmadi.")
                st.stop()

            results, diagnostics = [], []
            progress = st.progress(0)
            status = st.empty()

            for i, stock in enumerate(universe):
                ticker = stock.get("symbol")
                if ticker:
                    try:
                        result, reason = analyze_daily(ticker)
                        if result:
                            results.append(result)
                        diagnostics.append({"Ticker": ticker, "Holat": reason})
                    except Exception as e:
                        diagnostics.append({
                            "Ticker": ticker, "Holat": "Xatolik: " + str(e)[:100]
                        })
                progress.progress((i + 1) / len(universe))
                status.write(f"Tekshirilmoqda: {ticker} ({i+1}/{len(universe)})")

            st.subheader("🎯 PRE-BREAKOUT NOMZODLARI")
            if results:
                result_df = pd.DataFrame(results).sort_values("Score", ascending=False)
                st.success(f"{len(results)} ta nomzod topildi.")
                st.dataframe(result_df, use_container_width=True, hide_index=True)
                st.download_button(
                    "📥 Natijalarni CSV yuklab olish",
                    result_df.to_csv(index=False),
                    "pre_breakout_results.csv",
                    "text/csv"
                )
            else:
                st.warning("Mos aksiya topilmadi.")

            st.subheader("🔎 Tekshiruv diagnostikasi")
            st.dataframe(pd.DataFrame(diagnostics), use_container_width=True, hide_index=True)
            st.caption(
                f"Market Cap: ${min_cap_b:g}B – ${max_cap_b:g}B | "
                f"Sektor: {', '.join(selected_sectors) if selected_sectors else 'All Sectors'} | "
                "Yahoo Finance | Daily"
            )
        except Exception as e:
            st.error(f"Scanner xatoligi: {str(e)}")


with channel_tab:
    st.subheader("📐 4H PRICE CHANNEL SCANNER")
    st.write(
        "Bu bo'lim 4 soatlik shamlar asosida ko'tariluvchi, tushuvchi va "
        "gorizontal kanallarni qidiradi. Kanalda kamida 2 ta swing high "
        "va 2 ta swing low bo'lishi shart."
    )

    st.markdown("#### Watchlist — faqat o'zingiz tanlagan tickerlar")
    if "channel_watchlist" not in st.session_state:
        st.session_state.channel_watchlist = []

    watch_input = st.text_input(
        "Ticker qo'shish (masalan: SNDK, ORCL, TER)",
        placeholder="Ticker yozing"
    )
    add_col, clear_col = st.columns([1, 1])
    with add_col:
        if st.button("➕ Watchlist'ga qo'shish"):
            symbol = watch_input.strip().upper()
            if symbol and symbol not in st.session_state.channel_watchlist:
                st.session_state.channel_watchlist.append(symbol)
                st.success(f"{symbol} Watchlist'ga qo'shildi.")
            elif symbol:
                st.info("Bu ticker Watchlist'da bor.")
    with clear_col:
        if st.button("🗑 Watchlist'ni tozalash"):
            st.session_state.channel_watchlist = []

    st.write(
        "Watchlist: " +
        (", ".join(st.session_state.channel_watchlist)
         if st.session_state.channel_watchlist else "Hozircha bo'sh")
    )

    remove_symbol = st.selectbox(
        "Watchlist'dan ticker o'chirish",
        ["— tanlang —"] + st.session_state.channel_watchlist
    )
    if st.button("Tanlangan tickerni o'chirish"):
        if remove_symbol != "— tanlang —":
            st.session_state.channel_watchlist.remove(remove_symbol)
            st.rerun()

    proximity = st.slider(
        "Pastki kanal chizig'iga yaqinlik chegarasi (%)",
        min_value=0.5, max_value=5.0, value=2.0, step=0.5,
        help="Narx pastki trendline'dan shu foiz yoki undan kam masofada bo'lsa, yaqin deb belgilanadi."
    )

    st.caption(
        "Hozircha Telegram ulanmagan. Natijalar faqat shu sahifada ko'rsatiladi. "
        "Watchlist Streamlit session davomida saqlanadi; sahifa/session yangilanganda "
        "qayta kiritish kerak bo'lishi mumkin."
    )

    st.info(
        "Kanal qidiruvi butun tanlangan bozor universumida ishlaydi. "
        "Watchlist esa faqat siz tanlagan tickerlar uchun signal chiqarishni belgilaydi."
    )

    if st.button("🌎 BUTUN BOZORDA 4H KANALLARNI SKANERLASH", key="channel_scan"):
        if min_cap_b > max_cap_b:
            st.error("Min Market Cap Max Market Cap'dan katta!")
            st.stop()

        try:
            with st.spinner("NASDAQ + NYSE aksiyalari ro'yxati olinmoqda..."):
                market_universe = get_universe(
                    channel_limit, min_cap, max_cap
                )

            if not market_universe:
                st.error("Yahoo Finance'dan aksiya ro'yxati olinmadi.")
                st.stop()

            st.success(
                f"Bozor skaneri uchun {len(market_universe)} ta aksiya olindi."
            )

            if selected_sectors:
                with st.spinner("Bozor aksiyalari sektor bo'yicha saralanmoqda..."):
                    market_universe = filter_by_sector(
                        market_universe, selected_sectors
                    )
                st.info(
                    f"Sektor filtridan keyin {len(market_universe)} ta aksiya qoldi."
                )

            # Watchlist tickerlari market-cap/sector filtridan tashqarida
            # bo'lsa ham, ular alohida tekshiriladi.
            market_symbols = {
                item.get("symbol") for item in market_universe
                if item.get("symbol")
            }
            extra_watchlist = [
                {"symbol": symbol}
                for symbol in st.session_state.channel_watchlist
                if symbol not in market_symbols
            ]
            scan_universe = market_universe + extra_watchlist

            if extra_watchlist:
                st.caption(
                    "Bozor filtridan tashqaridagi Watchlist tickerlar ham qo'shildi: "
                    + ", ".join(item["symbol"] for item in extra_watchlist)
                )

            channel_results, channel_diagnostics = [], []
            progress = st.progress(0)
            status = st.empty()

            for i, stock in enumerate(scan_universe):
                ticker = stock.get("symbol")
                if not ticker:
                    continue

                try:
                    bars = get_4h_data(ticker)
                    result, reason = detect_price_channel(
                        bars, ticker, proximity
                    )
                    if result:
                        result["Watchlist"] = (
                            "Ha" if ticker in st.session_state.channel_watchlist
                            else "Yo'q"
                        )
                        channel_results.append(result)

                    channel_diagnostics.append({
                        "Ticker": ticker,
                        "Watchlist": (
                            "Ha" if ticker in st.session_state.channel_watchlist
                            else "Yo'q"
                        ),
                        "Holat": reason
             
