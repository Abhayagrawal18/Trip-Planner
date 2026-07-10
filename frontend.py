import os
from datetime import datetime, timedelta, timezone

import streamlit as st
import extra_streamlit_components as stx
from langchain_core.messages import HumanMessage

import auth
import db
from main import app

st.set_page_config(
    page_title="AI Travel Planning System",
    page_icon="✈️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ── DB bootstrap (idempotent) + cookie-backed auth ──────────────────────────────
@st.cache_resource
def _bootstrap_db():
    db.init_db()
    return True

_bootstrap_db()


# Instantiate the cookie component once per run with a stable key. It renders a
# widget, so it must NOT live inside an @st.cache_resource function.
cookie_manager = stx.CookieManager(key="auth_cookie_manager")


def current_user():
    """Resolve the logged-in user from session_state, falling back to the cookie."""
    if st.session_state.get("user"):
        return st.session_state["user"]
    token = cookie_manager.get(auth.COOKIE_NAME)
    resolved = auth.resolve_session(token) if token else None
    if resolved:
        st.session_state["user"] = dict(resolved)
    return st.session_state.get("user")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

html, body, .stApp {
    font-family: 'Inter', sans-serif;
    background-color: #080d14;
}

/* ── Hero ── */
.hero-wrapper {
    position: relative;
    border-radius: 20px;
    overflow: hidden;
    margin-bottom: 2rem;
    height: 280px;
}
.hero-bg {
    width: 100%;
    height: 100%;
    object-fit: cover;
    display: block;
    filter: brightness(0.35);
    position: absolute;
    top: 0; left: 0;
}
.hero-content {
    position: relative;
    z-index: 2;
    height: 100%;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    text-align: center;
    padding: 2rem;
}
.hero-badge {
    background: rgba(58,123,213,0.25);
    border: 1px solid rgba(58,123,213,0.5);
    color: #7ab8f5 !important;
    font-size: 0.75rem;
    font-weight: 600;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    padding: 0.3rem 0.9rem;
    border-radius: 20px;
    margin-bottom: 0.9rem;
    display: inline-block;
}
.hero-title {
    font-size: 2.6rem;
    font-weight: 700;
    color: #ffffff;
    margin: 0 0 0.6rem;
    line-height: 1.2;
}
.hero-sub {
    color: #94adc8;
    font-size: 1rem;
    max-width: 560px;
}

/* ── Input card ── */
.input-card {
    background: #0e1623;
    border: 1px solid #1e2e44;
    border-radius: 16px;
    padding: 1.6rem 1.8rem;
    margin-bottom: 1.5rem;
}
.input-label {
    color: #7ab8f5;
    font-size: 0.8rem;
    font-weight: 600;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    margin-bottom: 0.5rem;
}

/* ── Quick destinations ── */
.dest-row {
    display: flex;
    gap: 0.5rem;
    flex-wrap: wrap;
    margin: 0.8rem 0 1.2rem;
}
.dest-chip {
    background: #111b2b;
    border: 1px solid #1e3050;
    color: #f7fdf4;
    padding: 0.35rem 0.85rem;
    border-radius: 20px;
    font-size: 0.82rem;
    cursor: pointer;
    transition: all 0.2s;
}
.dest-chip:hover { background: #1a2e47; border-color: #3a7bd5; color: #fff; }

/* ── Generate button ── */
div[data-testid="stButton"] > button {
    background: linear-gradient(135deg, #1a6bbf 0%, #0d4a8a 50%, #0a3d75 100%) !important;
    color: #ffffff !important;
    border: none !important;
    border-radius: 12px !important;
    padding: 0.85rem 2.5rem !important;
    font-size: 1.05rem !important;
    font-weight: 700 !important;
    letter-spacing: 0.03em !important;
    width: 100% !important;
    box-shadow: 0 0 24px rgba(26,107,191,0.35), 0 4px 15px rgba(0,0,0,0.4) !important;
    transition: all 0.3s ease !important;
}
div[data-testid="stButton"] > button:hover {
    box-shadow: 0 0 40px rgba(26,107,191,0.6), 0 6px 20px rgba(0,0,0,0.5) !important;
    transform: translateY(-2px) !important;
    background: linear-gradient(135deg, #2278d4 0%, #1057a0 50%, #0d4a8a 100%) !important;
}
div[data-testid="stButton"] > button:active {
    transform: translateY(0px) !important;
}

/* ── Agent status cards ── */
[data-testid="stStatusWidget"] {
    background: #0e1a2e !important;
    border: 1px solid #1e3050 !important;
    border-radius: 12px !important;
}
[data-testid="stStatusWidget"] > div:first-child {
    background: #0e1a2e !important;
    border-radius: 12px 12px 0 0 !important;
}
[data-testid="stStatusWidget"] details,
[data-testid="stStatusWidget"] details > div,
[data-testid="stStatusWidget"] [data-testid="stVerticalBlock"] {
    background: #0a1520 !important;
    color: #ffffff !important;
    padding: 0.25rem 0.5rem !important;
}
[data-testid="stStatusWidget"] * { color: #ffffff !important; }
[data-testid="stStatusWidget"] a { color: #4ea8f0 !important; }
[data-testid="stStatusWidget"] hr { border-color: #1e3050 !important; }

/* ── Section headers ── */
.sec-head {
    display: flex;
    align-items: center;
    gap: 0.6rem;
    margin: 2rem 0 0.75rem;
    padding-bottom: 0.5rem;
    border-bottom: 1px solid #1e2e44;
}
.sec-head span { font-size: 1.15rem; font-weight: 600; color: #e0edf8; }

/* ── Metric bar ── */
.metric-row {
    display: flex;
    gap: 1rem;
    margin: 1.5rem 0;
}
.metric-box {
    flex: 1;
    background: #0e1623;
    border: 1px solid #1e2e44;
    border-radius: 12px;
    padding: 1rem 1.2rem;
    text-align: center;
}
.metric-val { font-size: 1.8rem; font-weight: 700; color: #4ea8f0; }
.metric-lbl { font-size: 0.78rem; color: #5a7a96; margin-top: 0.2rem; text-transform: uppercase; letter-spacing: 0.08em; }

/* ── Final plan ── */
.final-card {
    background: linear-gradient(160deg, #0c1a2e 0%, #0a1520 100%);
    border: 1px solid #1e3a5c;
    border-left: 4px solid #3a7bd5;
    border-radius: 14px;
    padding: 1.8rem;
    line-height: 1.8;
    color: #cce0f5;
    font-size: 0.95rem;
}

/* ── Save bar ── */
.save-bar {
    background: #0e1623;
    border: 1px solid #1e2e44;
    border-radius: 10px;
    padding: 0.85rem 1.2rem;
    color: #5a8ab0;
    font-size: 0.88rem;
    margin-top: 0.5rem;
}

/* ── Sidebar ── */
section[data-testid="stSidebar"] {
    background: #090e18 !important;
    border-right: 1px solid #141f30 !important;
}
.sidebar-chip {
    background: #0e1a2b;
    border: 1px solid #1a2e44;
    border-radius: 8px;
    padding: 0.45rem 0.75rem;
    margin-bottom: 0.4rem;
    font-size: 0.83rem;
    color: #7aa8cc;
}
.sidebar-title { color: #e0edf8; font-size: 1rem; font-weight: 600; margin: 1rem 0 0.5rem; }

/* Hide only branding that is UNRELATED to the sidebar toggle. Do NOT hide the
   header/toolbar: Streamlit renders the sidebar's expand (») control there, and
   hiding the header leaves a collapsed sidebar with no way to reopen it. Keep the
   header transparent so the native collapse/expand controls keep working. */
#MainMenu, footer { visibility: hidden; }
header[data-testid="stHeader"] { background: transparent !important; }
/* Sidebar expand (») control — make the chevron white for contrast on dark bg. */
[data-testid="stExpandSidebarButton"],
[data-testid="stExpandSidebarButton"] * {
    color: #ffffff !important;
    fill: #ffffff !important;
}

/* Textarea */
.stTextArea textarea {
    background: #0a1520 !important;
    border: 1px solid #1e2e44 !important;
    border-radius: 10px !important;
    color: #e8f4ff !important;
    font-size: 0.95rem !important;
    resize: none !important;
}
.stTextArea textarea:focus {
    border-color: #3a7bd5 !important;
    box-shadow: 0 0 0 2px rgba(58,123,213,0.2) !important;
}
.stTextArea textarea::placeholder { color: #4a6a85 !important; }

/* Text input (sidebar User ID field) */
input[type="text"], .stTextInput input {
    background: #0e1a2b !important;
    border: 1px solid #1a2e44 !important;
    border-radius: 8px !important;
    color: #e0edf8 !important;
}
input[type="text"]:focus, .stTextInput input:focus {
    border-color: #3a7bd5 !important;
    box-shadow: 0 0 0 2px rgba(58,123,213,0.2) !important;
}
input[type="text"]::placeholder { color: #3a5570 !important; }

/* All Streamlit labels — dark bg → light text */
.stTextInput label, .stTextArea label,
.stSelectbox label, .stNumberInput label {
    color: #7ab8f5 !important;
    font-size: 0.82rem !important;
    font-weight: 600 !important;
    letter-spacing: 0.08em !important;
}

/* General markdown / paragraph text */
.stMarkdown p, .stMarkdown li, .stMarkdown td, .stMarkdown th {
    color: #cce0f5 !important;
}
.stMarkdown h1, .stMarkdown h2, .stMarkdown h3 { color: #e8f4ff !important; }
.stMarkdown code {
    background: #0e1a2b !important;
    color: #7ab8f5 !important;
    padding: 0.15em 0.4em;
    border-radius: 4px;
}

/* Metric labels — was #5a7a96 (too dim on dark bg) */
.metric-lbl { color: #7aa8cc !important; }

/* Save bar — was #5a8ab0 (slightly dim) */
.save-bar { color: #8ab8d8 !important; }
.save-bar code { color: #7ab8f5 !important; background: #0a1520 !important; }

/* Streamlit warning / info / success on dark bg */
.stAlert { background: #0e1a2b !important; border-radius: 10px !important; }
.stAlert p, .stAlert div { color: #e0edf8 !important; }

/* Sidebar text & dividers */
section[data-testid="stSidebar"] p,
section[data-testid="stSidebar"] span,
section[data-testid="stSidebar"] label,
section[data-testid="stSidebar"] .stMarkdown { color: #a0c4e0 !important; }
section[data-testid="stSidebar"] hr { border-color: #1a2e44 !important; }

/* Download button — light bg → dark text  */
div[data-testid="stDownloadButton"] > button {
    background: #1a3a5c !important;
    color: #e8f4ff !important;
    border: 1px solid #2a5080 !important;
    border-radius: 10px !important;
}

/* ── Weather cards ── */
.weather-current {
    background: linear-gradient(160deg, #0c1a2e 0%, #0a1520 100%);
    border: 1px solid #1e3a5c;
    border-left: 4px solid #4ea8f0;
    border-radius: 14px;
    padding: 1.4rem 1.6rem;
    margin: 0.5rem 0 1.2rem;
}
.weather-current .wc-city { font-size: 1.25rem; font-weight: 700; color: #e8f4ff; margin-bottom: 0.9rem; }
.weather-current .wc-grid { display: flex; flex-wrap: wrap; gap: 1.4rem; }
.weather-current .wc-item { min-width: 120px; }
.weather-current .wc-item .wc-lbl { font-size: 0.72rem; color: #5a7a96; text-transform: uppercase; letter-spacing: 0.07em; }
.weather-current .wc-item .wc-val { font-size: 1.15rem; font-weight: 600; color: #cce0f5; margin-top: 0.15rem; }
.forecast-row { display: flex; flex-wrap: wrap; gap: 0.9rem; margin: 0.3rem 0 0.5rem; }
.forecast-card {
    flex: 1 1 140px;
    background: #0e1623;
    border: 1px solid #1e2e44;
    border-radius: 12px;
    padding: 0.9rem 1rem;
    text-align: center;
}
.forecast-card .fc-when { font-size: 0.78rem; color: #7aa8cc; margin-bottom: 0.4rem; }
.forecast-card .fc-temp { font-size: 1.4rem; font-weight: 700; color: #4ea8f0; }
.forecast-card .fc-cond { font-size: 0.8rem; color: #9db8d0; margin-top: 0.35rem; }
</style>
""", unsafe_allow_html=True)


# ── Auth gate ───────────────────────────────────────────────────────────────────
def render_auth_page():
    st.markdown("""
    <div class="hero-wrapper">
        <img class="hero-bg"
             src="https://images.unsplash.com/photo-1436491865332-7a61a109cc05?w=1400&q=80"
             alt="airplane above clouds"/>
        <div class="hero-content">
            <div class="hero-badge">✦ Multi-Agent AI System</div>
            <div class="hero-title">✈️ AI Travel Planning System</div>
            <div class="hero-sub">Sign in to plan trips with flights, hotels, weather and a full itinerary.</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    _, mid, _ = st.columns([1, 2, 1])
    with mid:
        login_tab, signup_tab = st.tabs(["🔑  Login", "🆕  Sign Up"])

        with login_tab:
            with st.form("login_form"):
                lu = st.text_input("Username", key="login_user")
                lp = st.text_input("Password", type="password", key="login_pass")
                if st.form_submit_button("Login", use_container_width=True):
                    user = auth.login(lu, lp)
                    if user:
                        token = auth.start_session(user["id"])
                        cookie_manager.set(
                            auth.COOKIE_NAME, token,
                            expires_at=datetime.now(timezone.utc) + timedelta(days=auth.SESSION_TTL_DAYS),
                            key="set_login_cookie",
                        )
                        st.session_state["user"] = user
                        st.rerun()
                    else:
                        st.error("Invalid username or password.")

        with signup_tab:
            with st.form("signup_form"):
                su = st.text_input("Choose a username", key="signup_user")
                sp = st.text_input("Choose a password", type="password", key="signup_pass",
                                   help="At least 8 characters.")
                if st.form_submit_button("Create Account", use_container_width=True):
                    ok, msg = auth.signup(su, sp)
                    (st.success if ok else st.error)(msg)


user = current_user()
if not user:
    render_auth_page()
    st.stop()


# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("<div class='sidebar-title'>🌍 AI Travel Planner</div>", unsafe_allow_html=True)
    st.markdown("---")

    st.markdown(f"<div class='sidebar-chip'>👤 <b>{user['username']}</b></div>",
                unsafe_allow_html=True)
    if st.button("🚪  Logout", use_container_width=True):
        # Revoke server-side sessions so a lingering/unsynced cookie can't re-auth.
        token = cookie_manager.get(auth.COOKIE_NAME)
        if token:
            auth.end_session(token)
        db.delete_user_sessions(user["id"])
        # Best-effort cookie clear: the component's .delete() raises KeyError when the
        # cookie isn't in its local dict, so guard it — session_state clear is what
        # actually logs the user out for this session.
        try:
            cookie_manager.delete(auth.COOKIE_NAME, key="del_logout_cookie")
        except KeyError:
            pass
        st.session_state.pop("user", None)
        st.rerun()

    # Every run uses this user's single persistent LangGraph thread (server-side,
    # never from client input), so the checkpointer keeps their history as memory.
    thread_id = user["thread_id"]

    st.markdown("<div class='sidebar-title'>Powered by</div>", unsafe_allow_html=True)
    for tech in ["🔗 LangGraph", "🧠 Groq · LLaMA 3.3 70B", "🐘 PostgreSQL", "🔍 Tavily Search", "✈️ AviationStack"]:
        st.markdown(f"<div class='sidebar-chip'>{tech}</div>", unsafe_allow_html=True)

    st.markdown("<div class='sidebar-title'>Agent Pipeline</div>", unsafe_allow_html=True)
    for step in ["① Flight Agent", "② Hotel Agent", "③ Weather Agent", "④ Itinerary Agent", "⑤ Final Agent"]:
        st.markdown(f"<div class='sidebar-chip'>{step}</div>", unsafe_allow_html=True)

# ── Hero ──────────────────────────────────────────────────────────────────────
st.markdown("""
<div class="hero-wrapper">
    <img class="hero-bg"
         src="https://images.unsplash.com/photo-1436491865332-7a61a109cc05?w=1400&q=80"
         alt="airplane above clouds"/>
    <div class="hero-content">
        <div class="hero-badge">✦ Multi-Agent AI System</div>
        <div class="hero-title">✈️ AI Travel Planning System</div>
        <div class="hero-sub">Four specialized agents work together — searching flights, hotels, building an itinerary, and delivering your perfect trip plan.</div>
    </div>
</div>
""", unsafe_allow_html=True)

# ── Destination image strip ───────────────────────────────────────────────────
DESTINATIONS = [
    ("🇯🇵 Tokyo",     "https://images.unsplash.com/photo-1540959733332-eab4deabeeaf?w=300&q=70"),
    ("🇫🇷 Paris",     "https://images.unsplash.com/photo-1502602898657-3e91760cbb34?w=300&q=70"),
    ("🇹🇭 Bangkok",   "https://images.unsplash.com/photo-1508009603885-50cf7c579365?w=300&q=70"),
    ("🇮🇹 Rome",      "https://images.unsplash.com/photo-1552832230-c0197dd311b5?w=300&q=70"),
    ("🇦🇪 Dubai",     "https://images.unsplash.com/photo-1512453979798-5ea266f8880c?w=300&q=70"),
]

cols = st.columns(5)
for col, (name, img_url) in zip(cols, DESTINATIONS):
    with col:
        st.markdown(f"""
        <div style="border-radius:10px;overflow:hidden;position:relative;height:90px;cursor:pointer;">
            <img src="{img_url}" style="width:100%;height:100%;object-fit:cover;filter:brightness(0.55);" />
            <div style="position:absolute;bottom:8px;left:0;right:0;text-align:center;
                        color:#fff;font-size:0.8rem;font-weight:600;">{name}</div>
        </div>
        """, unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# ── Input ─────────────────────────────────────────────────────────────────────
st.markdown("<div class='input-label'>🗺️ Describe your trip</div>", unsafe_allow_html=True)

QUICK = ["7-day Japan under ₹2L", "Paris trip for 5 days", "Dubai weekend trip", "Bali backpacking 10 days"]
qcols = st.columns(len(QUICK))
quick_fill = ""
for qc, label in zip(qcols, QUICK):
    with qc:
        if st.button(label, key=f"q_{label}"):
            quick_fill = label

user_query = st.text_area(
    "Trip description",
    value=quick_fill,
    placeholder="e.g. Plan a complete 7-day Japan trip including flights, hotels and sightseeing under ₹2 lakhs",
    height=100,
    label_visibility="collapsed",
)

generate = st.button("🚀  Generate My Travel Plan", use_container_width=True)

# ── Agent pipeline ────────────────────────────────────────────────────────────
AGENT_META = {
    "flight_agent":    ("✈️", "Flight Agent"),
    "hotel_agent":     ("🏨", "Hotel Agent"),
    "weather_agent":   ("🌦️", "Weather Agent"),
    "itinerary_agent": ("🗓️", "Itinerary Agent"),
    "final_agent":     ("🧠", "Final Agent"),
}

# Order the agents run in (matches the LangGraph edges in main.py). Used to show a
# live loader for each agent, one at a time, as the graph streams its updates.
AGENT_ORDER = ["flight_agent", "hotel_agent", "weather_agent", "itinerary_agent", "final_agent"]


def _condition_emoji(condition):
    c = (condition or "").lower()
    if "thunder" in c or "storm" in c:  return "⛈"
    if "snow" in c:                     return "❄"
    if "rain" in c or "drizzle" in c:   return "🌧"
    if "clear" in c:                    return "☀"
    if "cloud" in c:                    return "☁"
    if "mist" in c or "fog" in c or "haze" in c: return "🌫"
    return "🌤"


def _fmt_forecast_when(dt_str):
    """'2026-07-08 15:00:00' -> '08 Jul • 3:00 PM'; falls back to the raw string.

    Avoids the platform-specific %-I / %#I strftime directive by stripping the
    leading zero from a 12-hour clock manually so it works on Windows and Linux.
    """
    try:
        dt = datetime.strptime(dt_str, "%Y-%m-%d %H:%M:%S")
    except (ValueError, TypeError):
        return dt_str or "—"
    hour12 = dt.strftime("%I").lstrip("0") or "12"
    return f"{dt.strftime('%d %b')} • {hour12}:{dt.strftime('%M %p')}"


def render_weather_cards(weather_data):
    """Render the structured weather dict as a current-weather card + forecast cards."""
    if not isinstance(weather_data, dict):
        return False

    current = weather_data.get("current") or {}
    forecast = weather_data.get("forecast") or []

    if not current and not forecast:
        return False

    if current:
        emoji = _condition_emoji(current.get("condition"))
        st.markdown(f"""
        <div class="weather-current">
            <div class="wc-city">📍 {current.get('city', 'Destination')}</div>
            <div class="wc-grid">
                <div class="wc-item"><div class="wc-lbl">🌡 Temp</div><div class="wc-val">{current.get('temperature_c', '—')}°C</div></div>
                <div class="wc-item"><div class="wc-lbl">🤗 Feels Like</div><div class="wc-val">{current.get('feels_like_c', '—')}°C</div></div>
                <div class="wc-item"><div class="wc-lbl">💧 Humidity</div><div class="wc-val">{current.get('humidity', '—')}%</div></div>
                <div class="wc-item"><div class="wc-lbl">{emoji} Condition</div><div class="wc-val">{(current.get('condition') or '—').title()}</div></div>
                <div class="wc-item"><div class="wc-lbl">💨 Wind</div><div class="wc-val">{current.get('wind_speed', '—')} m/s</div></div>
            </div>
        </div>
        """, unsafe_allow_html=True)

    if forecast:
        st.markdown("<div style='color:#7aa8cc;font-size:0.85rem;margin:0.3rem 0;'>📅 Forecast</div>",
                    unsafe_allow_html=True)
        cards = "".join(
            f"""<div class="forecast-card">
                    <div class="fc-when">{_fmt_forecast_when(item.get('datetime'))}</div>
                    <div class="fc-temp">{item.get('temperature', '—')}°C</div>
                    <div class="fc-cond">{_condition_emoji(item.get('weather'))} {(item.get('weather') or '').title()}</div>
                </div>"""
            for item in forecast
        )
        st.markdown(f"<div class='forecast-row'>{cards}</div>", unsafe_allow_html=True)

    return True


def render_node(node_name, state_update, collected):
    """Render a single agent's output into the current container + update `collected`."""
    if node_name == "flight_agent":
        text = state_update.get("flight_results", "")
        collected["flight_results"] = text
        st.markdown(text or "_No flight data returned._")

    elif node_name == "hotel_agent":
        text = state_update.get("hotel_results", "")
        collected["hotel_results"] = text
        st.markdown(text or "_No hotel data returned._")

    elif node_name == "weather_agent":
        text = state_update.get("weather_results", "")
        wdata = state_update.get("weather_data", {})
        collected["weather_results"] = text
        collected["weather_data"] = wdata
        if not render_weather_cards(wdata):
            st.markdown(text or "_No weather data returned._")

    elif node_name == "itinerary_agent":
        text = state_update.get("itinerary", "")
        collected["itinerary"] = text
        st.markdown(text or "_No itinerary generated._")

    elif node_name == "final_agent":
        msgs = state_update.get("messages", [])
        text = msgs[-1].content if msgs else ""
        collected["final_response"] = text
        st.markdown(text or "_No final response._")

    collected["llm_calls"] = state_update.get("llm_calls", collected["llm_calls"])


if generate:
    if not user_query.strip():
        st.warning("Please describe your trip first.")
    else:
        config = {"configurable": {"thread_id": thread_id}}
        collected = {"flight_results": "", "hotel_results": "", "weather_results": "",
                     "weather_data": {}, "itinerary": "", "final_response": "", "llm_calls": 0}

        st.markdown("---")
        st.markdown("<div class='sec-head'><span>🤖 Agent Pipeline — Live</span></div>",
                    unsafe_allow_html=True)

        stream_iter = app.stream(
            {
                "messages": [HumanMessage(content=user_query)],
                "user_query": user_query,
                "flight_results": "",
                "hotel_results": "",
                "weather_results": "",
                "weather_data": {},
                "itinerary": "",
                "final_response": "",
                "llm_calls": 0,
            },
            config=config,
            stream_mode="updates",
        )

        # Drive the stream one agent at a time: each opens with a live loader while
        # it runs, then flips to its rendered result. Pipeline order is deterministic
        # (AGENT_ORDER), so we can label the loader before the update arrives.
        for expected_node in AGENT_ORDER:
            icon, label = AGENT_META[expected_node]
            with st.status(f"{icon}  {label}", state="running", expanded=True) as box:
                try:
                    with st.spinner(f"{label} is working…"):
                        chunk = next(stream_iter)
                except StopIteration:
                    box.update(state="error")
                    break

                node_name, state_update = next(iter(chunk.items()))
                render_node(node_name, state_update, collected)
                r_icon, r_label = AGENT_META.get(node_name, ("🔧", node_name))
                box.update(label=f"{r_icon}  {r_label}", state="complete")

        # Metrics
        st.markdown(f"""
        <div class="metric-row">
            <div class="metric-box"><div class="metric-val">5</div><div class="metric-lbl">Agents Run</div></div>
            <div class="metric-box"><div class="metric-val">{collected['llm_calls']}</div><div class="metric-lbl">LLM Calls</div></div>
            <div class="metric-box"><div class="metric-val">✅</div><div class="metric-lbl">Status</div></div>
        </div>
        """, unsafe_allow_html=True)

        # Final plan card
        if collected["final_response"]:
            st.markdown("<div class='sec-head'><span>🧠 Final Travel Plan</span></div>",
                        unsafe_allow_html=True)
            st.markdown(f"<div class='final-card'>{collected['final_response']}</div>",
                        unsafe_allow_html=True)

        # Save
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"travel_plan_{timestamp}.md"
        save_dir = os.path.join(os.path.dirname(__file__), "travel_plans")
        os.makedirs(save_dir, exist_ok=True)

        file_content = f"""# Travel Plan
**Query:** {user_query}
**Generated:** {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
**User:** {user['username']}

---

## ✈️ Flight Information
{collected['flight_results'] or 'N/A'}

---

## 🏨 Hotel Information
{collected['hotel_results'] or 'N/A'}

---

## 🌦️ Weather Information
{collected['weather_results'] or 'N/A'}

---

## 🗓️ Itinerary
{collected['itinerary'] or 'N/A'}

---

## 🧠 Final Travel Plan
{collected['final_response'] or 'N/A'}

---
*LLM Calls: {collected['llm_calls']}*
"""
        with open(os.path.join(save_dir, filename), "w", encoding="utf-8") as f:
            f.write(file_content)

        dl_col, info_col = st.columns([1, 3])
        with dl_col:
            st.download_button("⬇️ Download Plan", data=file_content,
                               file_name=filename, mime="text/markdown",
                               use_container_width=True)
        with info_col:
            st.markdown(f"<div class='save-bar'>📁 Auto-saved → <code>travel_plans/{filename}</code></div>",
                        unsafe_allow_html=True)