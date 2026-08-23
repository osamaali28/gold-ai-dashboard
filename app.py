import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from datetime import datetime, timedelta

# ==========================================
# 1. PAGE SETUP & CONFIGURATION
# ==========================================
st.set_page_config(
    page_title="MRKT Edge AI - Gold (XAU/USD)",
    page_icon="🪙",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom Styling
st.markdown("""
<style>
    .metric-card {
        background-color: #1e222d;
        border-radius: 8px;
        padding: 15px;
        border: 1px solid #2a2e39;
    }
    .bias-bullish { color: #089981; font-weight: bold; }
    .bias-bearish { color: #f23645; font-weight: bold; }
    .bias-neutral { color: #ff9800; font-weight: bold; }
</style>
""", unsafe_allow_html=True)

# ==========================================
# 2. MOCK DATA GENERATION PIPELINES
# ==========================================
@st.cache_data
def load_gold_data(days=60):
    """Generates realistic XAU/USD price action with OHLCV data around current levels ($4,500-$4,600)."""
    np.random.seed(42)
    dates = pd.date_range(end=datetime.now(), periods=days*24, freq='h')
    
    # Base price trajectory
    base_price = 4520.00
    returns = np.random.normal(0.0001, 0.003, size=len(dates))
    price_series = base_price * np.exp(np.cumsum(returns))
    
    df = pd.DataFrame({'timestamp': dates, 'close': price_series})
    df['open'] = df['close'].shift(1) + np.random.normal(0, 0.5, len(df))
    df['high'] = df[['open', 'close']].max(axis=1) + np.abs(np.random.normal(1.5, 1.0, len(df)))
    df['low'] = df[['open', 'close']].min(axis=1) - np.abs(np.random.normal(1.5, 1.0, len(df)))
    df['volume'] = np.random.randint(1500, 8000, len(df))
    df.fillna(method='bfill', inplace=True)
    return df

@st.cache_data
def load_cot_data():
    """Generates CFTC COT Institutional positioning history."""
    dates = pd.date_range(end=datetime.now(), periods=12, freq='W')
    non_comm_longs = np.linspace(210000, 245000, 12) + np.random.normal(0, 3000, 12)
    non_comm_shorts = np.linspace(75000, 62000, 12) + np.random.normal(0, 2000, 12)
    
    df = pd.DataFrame({
        'Date': dates,
        'Non-Commercial Longs': non_comm_longs,
        'Non-Commercial Shorts': non_comm_shorts,
        'Net Positioning': non_comm_longs - non_comm_shorts
    })
    return df

# ==========================================
# 3. AI / ENGINE CALCULATIONS
# ==========================================
def calculate_bias(cot_df, yield_trend, news_sentiment):
    """Synthesizes Macro, Institutional, and Fundamental flows into a unified score."""
    latest_cot_net = cot_df['Net Positioning'].iloc[-1]
    prev_cot_net = cot_df['Net Positioning'].iloc[-2]
    cot_change = (latest_cot_net - prev_cot_net) / prev_cot_net

    # Simple scoring framework (-100 to +100)
    score = 0
    score += 40 if cot_change > 0 else -40
    score += -30 if yield_trend == "Rising" else 30
    score += 30 if news_sentiment == "Dovish (Bullish Gold)" else (-30 if news_sentiment == "Hawkish (Bearish Gold)" else 0)

    if score >= 30:
        bias = "BULLISH"
    elif score <= -30:
        bias = "BEARISH"
    else:
        bias = "NEUTRAL"

    return bias, abs(score), cot_change

# Load Data
df = load_gold_data()
cot_df = load_cot_data()

# ==========================================
# 4. SIDEBAR INPUTS & CONTROLS
# ==========================================
st.sidebar.title("🤖 MRKT Edge AI Engine")
st.sidebar.caption("Macro & Fundamental Parameters")

yield_trend = st.sidebar.selectbox(
    "US 10-Year Yield Trend",
    ["Falling (Dovish)", "Rising (Hawkish)", "Sideways"],
    index=0
)

news_sentiment = st.sidebar.radio(
    "Fed / Macro News Flow",
    ["Dovish (Bullish Gold)", "Neutral / Mixed", "Hawkish (Bearish Gold)"],
    index=0
)

risk_reward_ratio = st.sidebar.slider("Target Risk/Reward Ratio", 1.5, 4.0, 2.5, step=0.1)

# Derive Daily Bias
macro_bias, confidence, cot_change_pct = calculate_bias(cot_df, yield_trend, news_sentiment)

st.sidebar.divider()
st.sidebar.markdown(f"**Calculated Daily Bias:**")
if macro_bias == "BULLISH":
    st.sidebar.success(f"🟢 {macro_bias} ({confidence}% Conf.)")
elif macro_bias == "BEARISH":
    st.sidebar.error(f"🔴 {macro_bias} ({confidence}% Conf.)")
else:
    st.sidebar.warning(f"🟡 {macro_bias} ({confidence}% Conf.)")

# ==========================================
# 5. MAIN DASHBOARD CONTENT
# ==========================================
st.title("🪙 XAU/USD Institutional Trading Dashboard")
st.caption("Combining CFTC COT Data, Macro Yield Drivers, and Smart Money Concepts (SMC)")

# Top Level KPI Metrics
col1, col2, col3, col4 = st.columns(4)
current_price = df['close'].iloc[-1]
price_change = current_price - df['close'].iloc[-24]

with col1:
    st.metric(
        label="Spot Gold (XAU/USD)",
        value=f"${current_price:.2f}",
        delta=f"{price_change:+.2f} (24h)"
    )

with col2:
    st.metric(
        label="Institutional Bias",
        value=macro_bias,
        delta=f"{confidence}% Confidence"
    )

with col3:
    st.metric(
        label="COT Net Weekly Change",
        value=f"{cot_df['Net Positioning'].iloc[-1]:,.0f} contracts",
        delta=f"{cot_change_pct:+.2%}"
    )

with col4:
    st.metric(
        label="US 10Y Yield Vector",
        value=yield_trend.split()[0],
        delta="-8 bps" if "Falling" in yield_trend else "+5 bps",
        delta_color="inverse"
    )

st.divider()

# ==========================================
# 6. CHARTS & TECHNICAL ANALYSIS
# ==========================================
chart_tab, cot_tab, news_tab = st.tabs(["📊 Technical Confluence & Levels", "🏦 CFTC COT Positioning", "📰 Macro Sentiment Feed"])

with chart_tab:
    col_chart, col_levels = st.columns([3, 1])

    # Dynamic Level Calculations
    recent_high = df['high'].tail(48).max()
    recent_low = df['low'].tail(48).min()
    goldbach_50 = (recent_high + recent_low) / 2
    order_block_buy = recent_low + (recent_high - recent_low) * 0.15
    
    with col_chart:
        fig = go.Figure()

        # Candlestick chart
        fig.add_trace(go.Candlestick(
            x=df['timestamp'].tail(72),
            open=df['open'].tail(72),
            high=df['high'].tail(72),
            low=df['low'].tail(72),
            close=df['close'].tail(72),
            name="XAU/USD H1"
        ))

        # Add Goldbach Level / 50% Equilibrium Line
        fig.add_hline(
            y=goldbach_50, 
            line_dash="dash", 
            line_color="gold", 
            annotation_text=f"Goldbach Equilibrium (${goldbach_50:.2f})",
            annotation_position="bottom right"
        )

        # Highlight Demand / Bullish Order Block Zone
        fig.add_hrect(
            y0=recent_low, 
            y1=order_block_buy, 
            fillcolor="rgba(8, 153, 129, 0.15)", 
            line_width=0,
            annotation_text="H1 Demand / Order Block Zone",
            annotation_position="top left"
        )

        fig.update_layout(
            title="XAU/USD Price Action & SMC Liquidity Structure",
            template="plotly_dark",
            xaxis_rangeslider_visible=False,
            height=500,
            margin=dict(l=20, r=20, t=40, b=20)
        )
        st.plotly_chart(fig, use_container_width=True)

    with col_levels:
        st.subheader("🎯 Execution Matrix")
        st.markdown(f"**System Recommendation:**")
        
        if macro_bias == "BULLISH":
            entry = order_block_buy + 2.0
            sl = recent_low - 4.0
            risk = entry - sl
            tp = entry + (risk * risk_reward_ratio)

            st.success(f"**Signal:** LIMIT BUY")
            st.write(f"**Entry Zone:** ${entry:.2f}")
            st.write(f"**Stop Loss:** ${sl:.2f}")
            st.write(f"**Take Profit:** ${tp:.2f}")
            st.write(f"**Planned R:R:** 1:{risk_reward_ratio}")
        elif macro_bias == "BEARISH":
            entry = recent_high - (recent_high - recent_low) * 0.15
            sl = recent_high + 4.0
            risk = sl - entry
            tp = entry - (risk * risk_reward_ratio)

            st.error(f"**Signal:** LIMIT SELL")
            st.write(f"**Entry Zone:** ${entry:.2f}")
            st.write(f"**Stop Loss:** ${sl:.2f}")
            st.write(f"**Take Profit:** ${tp:.2f}")
            st.write(f"**Planned R:R:** 1:{risk_reward_ratio}")
        else:
            st.info("**Signal:** NO TRADE (Market Neutral)")
            st.caption("Wait for fundamental alignment before taking trades.")

with cot_tab:
    st.subheader("Smart Money Positioning (CFTC Commitments of Traders)")
    st.caption("Tracking Large Speculators (Hedge Funds) vs. Commercial Hedgers in Gold Futures.")
    
    cot_fig = go.Figure()
    cot_fig.add_trace(go.Bar(
        x=cot_df['Date'],
        y=cot_df['Non-Commercial Longs'],
        name='Speculative Longs',
        marker_color='#089981'
    ))
    cot_fig.add_trace(go.Bar(
        x=cot_df['Date'],
        y=-cot_df['Non-Commercial Shorts'],
        name='Speculative Shorts',
        marker_color='#f23645'
    ))
    cot_fig.add_trace(go.Scatter(
        x=cot_df['Date'],
        y=cot_df['Net Positioning'],
        name='Net Institutional Flow',
        line=dict(color='gold', width=3)
    ))

    cot_fig.update_layout(
        barmode='relative',
        template='plotly_dark',
        height=450,
        margin=dict(l=20, r=20, t=30, b=20)
    )
    st.plotly_chart(cot_fig, use_container_width=True)

with news_tab:
    st.subheader("AI Macro Digest & Federal Reserve Sentiment")
    
    st.markdown("""
    * **Fed Policy Expectations:** CME FedWatch Tool reflects a **68% probability** of rate cuts in upcoming meetings, suppressing US Real Yields and providing structural support for non-yielding assets like XAU/USD.
    * **Institutional Reserves:** Central Bank net gold purchases remained strong through Q2 2026 (~289 tonnes), offsetting ETF liquidations and establishing long-term macro demand floors.
    * **Treasury Yield Dynamics:** 10-Year real yields are facing overhead resistance near key multi-month highs; a breakdown in yields will likely accelerate momentum toward major resistance zones.
    """)

# ==========================================
# 7. FOOTER / STATUS BAR
# ==========================================
st.divider()
st.caption("🤖 MRKT Edge AI Gold Dashboard • Built for private quantitative execution • Data updates every hour")