import sqlite3
from pathlib import Path
from datetime import datetime

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# =====================================================================================
# PAGE CONFIGURATION
# =====================================================================================
st.set_page_config(
    page_title="Retail Business Intelligence Dashboard",
    page_icon="◆",
    layout="wide",
    initial_sidebar_state="expanded",
)

# =====================================================================================
# DESIGN TOKENS
# =====================================================================================
COLORS = {
    "ink": "#0B1220",
    "ink_soft": "#151F32",
    "surface": "#FFFFFF",
    "canvas": "#F5F7FB",
    "border": "#E4E9F2",
    "text": "#0F172A",
    "text_muted": "#5B667A",
    "primary": "#3A5AFE",
    "primary_soft": "#EEF1FF",
    "amber": "#F59E0B",
    "amber_soft": "#FEF3E2",
    "jade": "#16A34A",
    "jade_soft": "#E9F9EF",
    "coral": "#EF4444",
    "coral_soft": "#FDEAEA",
    "teal": "#0EA5A4",
}
CHART_SEQUENCE = ["#3A5AFE", "#0EA5A4", "#F59E0B", "#8B5CF6", "#16A34A", "#EF4444"]
CURRENCY = "₹"

STOCK_CRITICAL = 20
STOCK_LOW = 50
RATING_STRONG = 4.5
RATING_OK = 4.0

APP_DIR = Path(__file__).resolve().parent

# We check a few sensible locations, in order, so the app works whether
# retail.db lives next to app.py, one level up, or in the current working
# directory you launched `streamlit run` from.
_DB_CANDIDATES = [
    APP_DIR / "database" / "retail.db",
    APP_DIR.parent / "database" / "retail.db",
    Path.cwd() / "database" / "retail.db",
    APP_DIR / "retail.db",
]
DB_PATH = next((p for p in _DB_CANDIDATES if p.exists()), _DB_CANDIDATES[0])


def fmt_currency(v, decimals=0):
    if v is None:
        v = 0
    return f"{CURRENCY}{v:,.{decimals}f}"


def fmt_number(v):
    if v is None:
        v = 0
    return f"{v:,.0f}"


# =====================================================================================
# GLOBAL CSS — modern type system, cards, sidebar, hero
# =====================================================================================
st.markdown(
    f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Sora:wght@400;600;700;800&family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@500;600;700&display=swap');

    html, body, [class*="css"] {{ font-family: 'Inter', sans-serif; }}
    .stApp {{ background: {COLORS['canvas']}; }}
    .block-container {{ padding-top: 1.4rem; padding-bottom: 3rem; max-width: 1280px; }}
    h1, h2, h3, h4 {{ font-family: 'Sora', sans-serif !important; color: {COLORS['text']}; letter-spacing: -0.01em; }}

    @keyframes driftGlow {{
        0%   {{ transform: translate(0, 0) scale(1); }}
        50%  {{ transform: translate(-16px, 12px) scale(1.08); }}
        100% {{ transform: translate(0, 0) scale(1); }}
    }}
    @keyframes fadeUp {{
        from {{ opacity: 0; transform: translateY(8px); }}
        to   {{ opacity: 1; transform: translateY(0); }}
    }}

    /* Sidebar */
    [data-testid="stSidebar"] {{
        background: linear-gradient(180deg, {COLORS['ink']} 0%, {COLORS['ink_soft']} 100%);
        border-right: 1px solid rgba(255,255,255,0.06);
    }}
    [data-testid="stSidebar"] * {{ color: #E7ECF7 !important; }}
    /* The rule above lights up sidebar text for readability on the dark panel —
       but selectbox / date-input controls keep a WHITE internal background,
       so their own text needs to stay dark or it becomes invisible. */
    [data-testid="stSidebar"] [data-baseweb="select"] *,
    [data-testid="stSidebar"] [data-baseweb="input"] input,
    [data-testid="stSidebar"] [data-baseweb="input"] * ,
    [data-testid="stSidebar"] [data-baseweb="popover"] *,
    [data-testid="stSidebar"] [data-baseweb="menu"] * {{
        color: {COLORS['text']} !important;
    }}
    [data-testid="stSidebar"] [data-baseweb="select"] > div,
    [data-testid="stSidebar"] [data-baseweb="base-input"] {{
        background: {COLORS['surface']} !important;
        border-radius: 10px !important;
        border: 1px solid rgba(255,255,255,0.14) !important;
    }}
    [data-testid="stSidebar"] label {{
        font-family: 'Sora', sans-serif !important;
        font-size: 0.76rem; text-transform: uppercase; letter-spacing: 0.06em;
        color: #8E9BB8 !important; font-weight: 600;
    }}
    .brand-block {{ padding: 2px 2px 18px 2px; margin-bottom: 14px; border-bottom: 1px solid rgba(255,255,255,0.08); display:flex; align-items:center; gap:12px; }}
    .brand-logo {{
        width:40px; height:40px; border-radius:11px; flex-shrink:0;
        background: linear-gradient(135deg, {COLORS['primary']} 0%, {COLORS['teal']} 100%);
        display:flex; align-items:center; justify-content:center;
        font-size:1.1rem; font-family:'Sora',sans-serif; font-weight:800; color:#fff;
        box-shadow: 0 6px 16px rgba(58,90,254,0.35);
    }}
    .brand-mark {{ font-family: 'Sora', sans-serif; font-weight: 800; font-size: 0.98rem; color: #FFFFFF; letter-spacing: -0.01em; line-height:1.25; }}
    .brand-tagline {{ font-size: 0.72rem; color: #8E9BB8 !important; margin-top: 2px; letter-spacing:0.02em; }}

    .sidebar-label {{
        font-family:'Sora',sans-serif; font-size:0.74rem; font-weight:700; letter-spacing:.09em;
        color:#7C8AAD !important; text-transform:uppercase; margin: 4px 0 10px 0; display:flex;
        align-items:center; gap:7px;
    }}
    .sidebar-label .dot {{ width:5px; height:5px; border-radius:50%; background:{COLORS['amber']}; }}

    /* Streamlit native bordered container, restyled as a sidebar filter card */
    [data-testid="stSidebar"] [data-testid="stVerticalBlockBorderWrapper"] {{
        background: rgba(255,255,255,0.035);
        border: 1px solid rgba(255,255,255,0.09) !important;
        border-radius: 14px !important;
        padding: 4px 2px;
    }}
    [data-testid="stSidebar"] .stButton button {{
        background: rgba(255,255,255,0.06); border: 1px solid rgba(255,255,255,0.14);
        color:#DCE4F5 !important; font-family:'Sora',sans-serif; font-weight:600; font-size:0.8rem;
        border-radius: 10px; width:100%; transition: all .15s ease;
    }}
    [data-testid="stSidebar"] .stButton button:hover {{
        background: rgba(245,158,11,0.16); border-color: {COLORS['amber']}55; color:#FFFFFF !important;
    }}

    .sidebar-stats {{ display:flex; gap:8px; margin: 4px 0 18px 0; }}
    .sidebar-stat {{
        flex:1; background: rgba(255,255,255,0.045); border:1px solid rgba(255,255,255,0.08);
        border-radius: 12px; padding: 10px 12px;
    }}
    .sidebar-stat-value {{ font-family:'JetBrains Mono',monospace; font-weight:700; font-size:1.05rem; color:#fff; }}
    .sidebar-stat-label {{ font-size:0.66rem; color:#8E9BB8 !important; text-transform:uppercase; letter-spacing:.05em; margin-top:2px; }}

    .sidebar-footer-card {{
        background: rgba(255,255,255,0.035); border:1px solid rgba(255,255,255,0.08);
        border-radius: 14px; padding: 12px 14px; margin-top: 6px;
    }}
    .sidebar-footer-title {{ font-family:'Sora',sans-serif; font-size:0.76rem; font-weight:700; color:#DCE4F5 !important; margin-bottom:8px; }}
    .sidebar-status-row {{ display:flex; align-items:center; gap:8px; font-size:0.74rem; color:#AEBAD6 !important; margin-bottom:6px; }}
    .sidebar-status-row:last-child {{ margin-bottom:0; }}
    .sidebar-status-row .status-dot {{ width:6px; height:6px; border-radius:50%; flex-shrink:0; box-shadow:0 0 6px currentColor; }}
    .sidebar-stack {{ font-size:0.68rem; color:#68759A !important; margin-top:12px; letter-spacing:.02em; }}

    /* Hero — layered gradient mesh + glass status rail */
    .hero {{
        background:
            radial-gradient(120% 140% at 100% 0%, rgba(245,158,11,0.16), transparent 55%),
            radial-gradient(90% 120% at 0% 100%, rgba(14,165,164,0.20), transparent 50%),
            linear-gradient(125deg, {COLORS['ink']} 0%, #16233F 45%, #0E3B4F 100%);
        border-radius: 24px; padding: 34px 38px; margin-bottom: 24px;
        position: relative; overflow: hidden;
        border: 1px solid rgba(255,255,255,0.06);
        animation: fadeUp .5s ease;
    }}
    .hero::after {{
        content:""; position:absolute; right:-70px; top:-70px; width:260px; height:260px;
        border-radius:50%; background: radial-gradient(circle, rgba(245,158,11,0.30), transparent 70%);
        animation: driftGlow 9s ease-in-out infinite;
    }}
    .hero::before {{
        content:""; position:absolute; left:-40px; bottom:-90px; width:220px; height:220px;
        border-radius:50%; background: radial-gradient(circle, rgba(58,90,254,0.28), transparent 70%);
        animation: driftGlow 11s ease-in-out infinite reverse;
    }}
    .hero-top {{ position:relative; z-index:1; display:flex; justify-content:space-between; align-items:flex-start; gap:24px; flex-wrap:wrap; }}
    .hero-badge-row {{ display:flex; align-items:center; gap:12px; margin-bottom:14px; }}
    .hero-logo {{
        width:46px; height:46px; border-radius:13px;
        background: linear-gradient(135deg, {COLORS['primary']} 0%, {COLORS['teal']} 100%);
        display:flex; align-items:center; justify-content:center;
        font-family:'Sora',sans-serif; font-weight:800; font-size:1.05rem; color:#fff;
        box-shadow: 0 10px 22px rgba(58,90,254,0.35); flex-shrink:0;
    }}
    .hero-eyebrow {{ font-family:'Sora',sans-serif; color:{COLORS['amber']}; font-weight:700; font-size:0.72rem; letter-spacing:0.16em; text-transform:uppercase; }}
    .hero-title {{
        font-family:'Sora',sans-serif; font-weight:800; font-size:2.15rem; margin:2px 0 6px 0;
        letter-spacing:-0.02em; line-height:1.15;
        background: linear-gradient(90deg, #FFFFFF 55%, #B9C4DC 100%);
        -webkit-background-clip: text; background-clip: text; -webkit-text-fill-color: transparent;
    }}
    .hero-title .accent {{
        background: linear-gradient(90deg, {COLORS['amber']} 0%, #FFD37A 100%);
        -webkit-background-clip: text; background-clip: text; -webkit-text-fill-color: transparent;
    }}
    .hero-sub {{ color:#B9C4DC; font-size:0.95rem; max-width:560px; }}
    .hero-chip {{
        background:rgba(255,255,255,0.07); backdrop-filter: blur(6px);
        border:1px solid rgba(255,255,255,0.14); border-radius:16px; padding:12px 18px; color:#FFFFFF;
        position:relative; z-index:1;
    }}
    .status-rail {{ position:relative; z-index:1; display:flex; gap:10px; flex-wrap:wrap; margin-top:20px; }}
    .status-pill {{
        display:flex; align-items:center; gap:7px;
        background:rgba(255,255,255,0.06); border:1px solid rgba(255,255,255,0.12);
        border-radius:999px; padding:7px 14px; font-size:0.78rem; font-weight:600; color:#DCE4F5;
    }}
    .status-dot {{ width:7px; height:7px; border-radius:50%; flex-shrink:0; box-shadow: 0 0 8px currentColor; }}

    /* KPI cards */
    .kpi-card {{
        background:{COLORS['surface']}; border:1px solid {COLORS['border']}; border-radius:16px;
        padding:20px 22px; position:relative; overflow:hidden; transition:transform .18s ease, box-shadow .18s ease;
        animation: fadeUp .45s ease;
    }}
    .kpi-card:hover {{ transform:translateY(-3px); box-shadow:0 14px 28px rgba(15,23,42,0.10); }}
    .kpi-accent {{ position:absolute; left:0; top:0; bottom:0; width:4px; }}
    .kpi-top-row {{ display:flex; align-items:center; justify-content:space-between; margin-bottom:8px; }}
    .kpi-label {{ font-size:0.76rem; font-weight:700; text-transform:uppercase; letter-spacing:0.06em; color:{COLORS['text_muted']}; }}
    .kpi-icon {{
        width:30px; height:30px; border-radius:9px; display:flex; align-items:center; justify-content:center;
        font-size:0.92rem; flex-shrink:0;
    }}
    .kpi-value {{ font-family:'JetBrains Mono',monospace; font-weight:700; font-size:1.8rem; color:{COLORS['text']}; line-height:1.1; }}
    .kpi-sub {{ margin-top:8px; font-size:0.82rem; font-weight:600; }}

    /* Panels */
    .panel {{ background:{COLORS['surface']}; border:1px solid {COLORS['border']}; border-radius:18px; padding:22px 24px; margin-bottom:22px; }}
    .panel-title {{ font-family:'Sora',sans-serif; font-weight:700; font-size:1.05rem; color:{COLORS['text']}; margin-bottom:2px; }}
    .panel-sub {{ font-size:0.86rem; color:{COLORS['text_muted']}; margin-bottom:14px; }}

    /* Insight cards */
    .insight-card {{ border-radius:16px; padding:18px 20px; border:1px solid transparent; margin-bottom:14px; }}
    .insight-title {{ font-family:'Sora',sans-serif; font-weight:700; font-size:0.98rem; margin-bottom:6px; }}
    .insight-body {{ font-size:0.88rem; color:{COLORS['text_muted']}; line-height:1.5; }}
    .insight-tag {{ display:inline-block; font-size:0.68rem; font-weight:700; text-transform:uppercase; letter-spacing:0.05em; padding:3px 9px; border-radius:999px; margin-bottom:10px; }}

    /* Tabs — underline / segmented hybrid */
    .stTabs [data-baseweb="tab-list"] {{
        gap: 22px; background: transparent; padding: 0 2px; border-radius: 0;
        border-bottom: 1px solid {COLORS['border']};
    }}
    .stTabs [data-baseweb="tab"] {{
        height: 44px; border-radius: 0; font-family:'Sora',sans-serif; font-weight:600; font-size:0.86rem;
        color: {COLORS['text_muted']}; background: transparent; border-bottom: 2px solid transparent;
        transition: color .15s ease, border-color .15s ease;
    }}
    .stTabs [data-baseweb="tab"]:hover {{ color: {COLORS['primary']}; }}
    .stTabs [aria-selected="true"] {{
        background: transparent !important; color: {COLORS['primary']} !important;
        border-bottom: 2px solid {COLORS['primary']} !important;
    }}
    .stTabs [data-baseweb="tab-highlight"] {{ display:none; }}
    .stTabs [data-baseweb="tab-border"] {{ display:none; }}

    [data-testid="stMetricValue"] {{ font-family:'JetBrains Mono', monospace; }}
    .stDataFrame {{ border-radius: 12px; overflow: hidden; }}
    footer {{visibility: hidden;}}
    #MainMenu {{visibility: hidden;}}
    </style>
    """,
    unsafe_allow_html=True,
)


KPI_ICONS = {
    "primary": "◆", "jade": "▲", "teal": "◐", "amber": "★", "coral": "●",
}


def kpi_card(label, value, color_key="primary", sub=None, sub_color=None, icon=None):
    accent = COLORS.get(color_key, COLORS["primary"])
    icon = icon or KPI_ICONS.get(color_key, "◆")
    sub_html = ""
    if sub:
        sub_color = sub_color or COLORS["text_muted"]
        sub_html = f'<div class="kpi-sub" style="color:{sub_color};">{sub}</div>'
    st.markdown(
        f"""<div class="kpi-card"><div class="kpi-accent" style="background:{accent};"></div>
        <div class="kpi-top-row">
            <div class="kpi-label">{label}</div>
            <div class="kpi-icon" style="background:{accent}1A; color:{accent};">{icon}</div>
        </div>
        <div class="kpi-value">{value}</div>{sub_html}</div>""",
        unsafe_allow_html=True,
    )


def panel_start(title, subtitle=""):
    sub_html = f'<div class="panel-sub">{subtitle}</div>' if subtitle else ""
    st.markdown(f"""<div class="panel"><div class="panel-title">{title}</div>{sub_html}""", unsafe_allow_html=True)


def panel_end():
    st.markdown("</div>", unsafe_allow_html=True)


TAG_STYLES = {
    "opportunity": ("jade_soft", "jade", "▲ OPPORTUNITY"),
    "risk": ("coral_soft", "coral", "▼ RISK"),
    "watch": ("amber_soft", "amber", "◉ WATCHLIST"),
    "info": ("primary_soft", "primary", "○ INSIGHT"),
}


def insight_card(kind, title, body):
    bg_key, border_key, tag_label = TAG_STYLES.get(kind, TAG_STYLES["info"])
    bg, border = COLORS[bg_key], COLORS[border_key]
    st.markdown(
        f"""<div class="insight-card" style="background:{bg}; border-color:{border}33;">
        <span class="insight-tag" style="background:{border}22; color:{border};">{tag_label}</span>
        <div class="insight-title" style="color:{border};">{title}</div>
        <div class="insight-body">{body}</div></div>""",
        unsafe_allow_html=True,
    )


# =====================================================================================
# DATABASE — cached connection + cached queries
# =====================================================================================
@st.cache_resource(show_spinner=False)
def get_connection(db_path: str):
    return sqlite3.connect(db_path, check_same_thread=False)


def resolve_db_path() -> str:
    """Find retail.db automatically, or let the user point to it once."""
    if DB_PATH.exists():
        return str(DB_PATH)

    st.error(
        f"Couldn't find `retail.db` automatically. I looked in:\n\n"
        + "\n".join(f"- `{p}`" for p in _DB_CANDIDATES)
    )
    st.info("Upload your `retail.db` below to continue (only needed once per session).")
    uploaded = st.file_uploader("Upload retail.db", type=["db", "sqlite", "sqlite3"])
    if uploaded is None:
        st.stop()
    tmp_path = Path(st.session_state.get("_tmp_db_path", APP_DIR / "_uploaded_retail.db"))
    tmp_path.write_bytes(uploaded.getvalue())
    st.session_state["_tmp_db_path"] = str(tmp_path)
    st.success("Database loaded — continuing below.")
    return str(tmp_path)


def q(sql, params=()):
    return pd.read_sql_query(sql, get_connection(RESOLVED_DB_PATH), params=params)


@st.cache_data(show_spinner=False)
def get_categories():
    return ["All"] + q("SELECT DISTINCT Category FROM Products WHERE Category IS NOT NULL ORDER BY 1")["Category"].tolist()


@st.cache_data(show_spinner=False)
def get_regions():
    return ["All"] + q("SELECT DISTINCT Region FROM Customers WHERE Region IS NOT NULL ORDER BY 1")["Region"].tolist()


@st.cache_data(show_spinner=False)
def get_date_bounds():
    row = q("SELECT MIN(OrderDate) AS lo, MAX(OrderDate) AS hi FROM Orders").iloc[0]
    lo, hi = row["lo"], row["hi"]
    if not lo or not hi:
        today = datetime.now().strftime("%Y-%m-%d")
        return today, today
    return lo, hi


def where_clause(category, start_date, end_date, region):
    clauses, params = ["o.OrderDate BETWEEN ? AND ?"], [start_date, end_date]
    if category != "All":
        clauses.append("p.Category = ?")
        params.append(category)
    if region != "All":
        clauses.append("c.Region = ?")
        params.append(region)
    return " AND ".join(clauses), params


@st.cache_data(show_spinner=False)
def get_kpis(category, start_date, end_date, region):
    where, params = where_clause(category, start_date, end_date, region)
    sql = f"""
        SELECT COUNT(DISTINCT o.OrderID) AS orders, COUNT(DISTINCT o.CustomerID) AS active_customers,
               COALESCE(SUM(o.Quantity * p.Price), 0) AS gross_revenue,
               COALESCE(SUM(o.DiscountApplied), 0) AS discounts,
               COALESCE(SUM((p.Price - p.CostPrice) * o.Quantity), 0) - COALESCE(SUM(o.DiscountApplied), 0) AS profit
        FROM Orders o JOIN Products p ON o.ProductID = p.ProductID JOIN Customers c ON o.CustomerID = c.CustomerID
        WHERE {where}
    """
    row = q(sql, tuple(params)).iloc[0]
    total_products = q(
        "SELECT COUNT(*) AS n FROM Products" + (" WHERE Category = ?" if category != "All" else ""),
        (category,) if category != "All" else (),
    ).iloc[0]["n"]
    total_customers = q("SELECT COUNT(*) AS n FROM Customers").iloc[0]["n"]
    net_revenue = row["gross_revenue"] - row["discounts"]
    margin_pct = (row["profit"] / net_revenue * 100) if net_revenue else 0
    return {
        "orders": int(row["orders"]), "products": int(total_products), "customers": int(total_customers),
        "active_customers": int(row["active_customers"]), "gross_revenue": float(row["gross_revenue"]),
        "net_revenue": float(net_revenue), "discounts": float(row["discounts"]),
        "profit": float(row["profit"]), "margin_pct": float(margin_pct),
    }


@st.cache_data(show_spinner=False)
def revenue_by_product(category, start_date, end_date, region, limit=10):
    where, params = where_clause(category, start_date, end_date, region)
    sql = f"""SELECT p.ProductName AS Product, p.Category AS Category, SUM(o.Quantity * p.Price) AS Revenue,
              SUM(o.Quantity) AS UnitsSold FROM Orders o JOIN Products p ON o.ProductID = p.ProductID
              JOIN Customers c ON o.CustomerID = c.CustomerID WHERE {where}
              GROUP BY p.ProductName, p.Category ORDER BY Revenue DESC LIMIT {int(limit)}"""
    return q(sql, tuple(params))


@st.cache_data(show_spinner=False)
def products_by_category():
    return q("SELECT Category, COUNT(*) AS Products FROM Products GROUP BY Category ORDER BY Products DESC")


@st.cache_data(show_spinner=False)
def revenue_by_category(start_date, end_date, region):
    where, params = where_clause("All", start_date, end_date, region)
    sql = f"""SELECT p.Category AS Category, SUM(o.Quantity * p.Price) AS Revenue,
              SUM((p.Price - p.CostPrice) * o.Quantity) AS Profit FROM Orders o
              JOIN Products p ON o.ProductID = p.ProductID JOIN Customers c ON o.CustomerID = c.CustomerID
              WHERE {where} GROUP BY p.Category ORDER BY Revenue DESC"""
    return q(sql, tuple(params))


@st.cache_data(show_spinner=False)
def top_rated_products(category, limit=5):
    if category != "All":
        return q("""SELECT ProductName AS Product, Brand, Category, ProductRating AS Rating, StockQuantity
                     FROM Products WHERE Category = ? ORDER BY Rating DESC LIMIT ?""", (category, limit))
    return q("""SELECT ProductName AS Product, Brand, Category, ProductRating AS Rating, StockQuantity
                 FROM Products ORDER BY Rating DESC LIMIT ?""", (limit,))


@st.cache_data(show_spinner=False)
def all_products():
    return q("""SELECT ProductID, ProductName AS Product, Category, Brand, Price, CostPrice,
                 ROUND((Price-CostPrice)/NULLIF(Price,0)*100, 1) AS MarginPct,
                 StockQuantity, ProductRating AS Rating, Discount FROM Products ORDER BY ProductName""")


@st.cache_data(show_spinner=False)
def top_customers(category, start_date, end_date, region, limit=10):
    where, params = where_clause(category, start_date, end_date, region)
    sql = f"""SELECT c.CustomerName AS Customer, c.Segment, c.Region, c.City,
              SUM(o.Quantity * p.Price) AS TotalSpent, COUNT(DISTINCT o.OrderID) AS Orders
              FROM Orders o JOIN Customers c ON o.CustomerID = c.CustomerID JOIN Products p ON o.ProductID = p.ProductID
              WHERE {where} GROUP BY c.CustomerName, c.Segment, c.Region, c.City
              ORDER BY TotalSpent DESC LIMIT {int(limit)}"""
    return q(sql, tuple(params))


@st.cache_data(show_spinner=False)
def customers_by_segment():
    return q("SELECT Segment, COUNT(*) AS Customers FROM Customers GROUP BY Segment ORDER BY Customers DESC")


@st.cache_data(show_spinner=False)
def customers_by_region():
    return q("SELECT Region, COUNT(*) AS Customers FROM Customers GROUP BY Region ORDER BY Customers DESC")


@st.cache_data(show_spinner=False)
def all_customers_with_spend():
    return q("""SELECT c.CustomerName AS Customer, c.Segment, c.Region, c.City,
                 COALESCE(SUM(o.Quantity * p.Price), 0) AS TotalSpent, COUNT(DISTINCT o.OrderID) AS Orders
                 FROM Customers c LEFT JOIN Orders o ON o.CustomerID = c.CustomerID
                 LEFT JOIN Products p ON o.ProductID = p.ProductID
                 GROUP BY c.CustomerName, c.Segment, c.Region, c.City ORDER BY TotalSpent DESC""")


@st.cache_data(show_spinner=False)
def daily_revenue(category, start_date, end_date, region):
    where, params = where_clause(category, start_date, end_date, region)
    sql = f"""SELECT o.OrderDate AS Date, SUM(o.Quantity * p.Price) AS Revenue,
              SUM((p.Price - p.CostPrice) * o.Quantity) AS Profit, COUNT(DISTINCT o.OrderID) AS Orders
              FROM Orders o JOIN Products p ON o.ProductID = p.ProductID JOIN Customers c ON o.CustomerID = c.CustomerID
              WHERE {where} GROUP BY o.OrderDate ORDER BY o.OrderDate"""
    df = q(sql, tuple(params))
    if not df.empty:
        df["Date"] = pd.to_datetime(df["Date"])
    return df


@st.cache_data(show_spinner=False)
def payment_method_mix(start_date, end_date):
    return q("""SELECT PaymentMethod, COUNT(*) AS Orders FROM Orders WHERE OrderDate BETWEEN ? AND ?
                 GROUP BY PaymentMethod ORDER BY Orders DESC""", (start_date, end_date))


@st.cache_data(show_spinner=False)
def payment_status_mix(start_date, end_date):
    return q("""SELECT PaymentStatus, COUNT(*) AS Orders FROM Orders WHERE OrderDate BETWEEN ? AND ?
                 GROUP BY PaymentStatus ORDER BY Orders DESC""", (start_date, end_date))


@st.cache_data(show_spinner=False)
def delivery_status_mix(start_date, end_date):
    return q("""SELECT DeliveryStatus, COUNT(*) AS Orders FROM Orders WHERE OrderDate BETWEEN ? AND ?
                 GROUP BY DeliveryStatus ORDER BY Orders DESC""", (start_date, end_date))


@st.cache_data(show_spinner=False)
def inventory_snapshot(category="All"):
    if category != "All":
        return q("""SELECT ProductID, ProductName AS Product, Category, Brand, StockQuantity, Price, ProductRating AS Rating
                     FROM Products WHERE Category = ? ORDER BY StockQuantity ASC""", (category,))
    return q("""SELECT ProductID, ProductName AS Product, Category, Brand, StockQuantity, Price, ProductRating AS Rating
                 FROM Products ORDER BY StockQuantity ASC""")


@st.cache_data(show_spinner=False)
def inventory_value_by_category():
    return q("""SELECT Category, SUM(StockQuantity * CostPrice) AS StockValue, SUM(StockQuantity) AS Units
                 FROM Products GROUP BY Category ORDER BY StockValue DESC""")


@st.cache_data(show_spinner=False)
def order_feed(start_date, end_date, limit=200):
    return q("""SELECT o.OrderID, c.CustomerName AS Customer, p.ProductName AS Product, p.Category,
                 o.Quantity, o.OrderDate, o.PaymentMethod, o.PaymentStatus, o.DeliveryStatus,
                 (o.Quantity * p.Price) AS LineRevenue
                 FROM Orders o JOIN Customers c ON o.CustomerID = c.CustomerID JOIN Products p ON o.ProductID = p.ProductID
                 WHERE o.OrderDate BETWEEN ? AND ? ORDER BY o.OrderDate DESC LIMIT ?""",
             (start_date, end_date, limit))


# =====================================================================================
# AI RECOMMENDATION ENGINE — rule-based, transparent
# =====================================================================================
def build_recommendations(category, start_date, end_date, region):
    recs = []
    kpis = get_kpis(category, start_date, end_date, region)
    rev_products = revenue_by_product(category, start_date, end_date, region, limit=50)
    top_cust = top_customers(category, start_date, end_date, region, limit=5)
    inventory = inventory_snapshot(category)
    ratings = top_rated_products(category, limit=50)
    pay_status = payment_status_mix(start_date, end_date)
    delivery_status = delivery_status_mix(start_date, end_date)
    cat_rev = revenue_by_category(start_date, end_date, region)

    if not rev_products.empty:
        top = rev_products.iloc[0]
        recs.append({"kind": "opportunity", "title": f"Double down on \u201c{top['Product']}\u201d",
                      "body": f"It leads all products with {fmt_currency(top['Revenue'])} in revenue "
                              f"({int(top['UnitsSold'])} units sold). Prioritise ad spend, homepage placement, "
                              "and stock allocation here."})

    if len(rev_products) >= 3:
        laggards = rev_products.tail(3)
        names = ", ".join(f"\u201c{n}\u201d" for n in laggards["Product"])
        recs.append({"kind": "watch", "title": "Long-tail products dragging on revenue",
                      "body": f"{names} generated the least revenue in this period. Consider a bundle, "
                              "a limited-time discount, or reviewing whether these SKUs are worth the shelf space."})

    if not inventory.empty:
        critical = inventory[inventory["StockQuantity"] < STOCK_CRITICAL]
        low = inventory[(inventory["StockQuantity"] >= STOCK_CRITICAL) & (inventory["StockQuantity"] < STOCK_LOW)]
        if not critical.empty:
            worst = critical.iloc[0]
            extra = f" and {len(critical)-1} other item(s)" if len(critical) > 1 else ""
            recs.append({"kind": "risk", "title": "Critical stock — restock now",
                          "body": f"\u201c{worst['Product']}\u201d has only {int(worst['StockQuantity'])} units left{extra}. "
                                  "Raise a purchase order today to avoid a stockout."})
        elif not low.empty:
            recs.append({"kind": "watch", "title": f"{len(low)} product(s) entering low-stock range",
                          "body": f"Including \u201c{low.iloc[0]['Product']}\u201d at {int(low.iloc[0]['StockQuantity'])} units. "
                                  "Plan replenishment this week."})
        else:
            recs.append({"kind": "info", "title": "Inventory is healthy",
                          "body": "No products are currently in the low or critical stock range for this filter."})

    if not top_cust.empty:
        vc = top_cust.iloc[0]
        recs.append({"kind": "opportunity", "title": f"Protect your top customer: {vc['Customer']}",
                      "body": f"{vc['Customer']} ({vc['Segment']}, {vc['City']}) has spent {fmt_currency(vc['TotalSpent'])} "
                              f"across {int(vc['Orders'])} order(s). A loyalty perk helps retain this relationship."})

    if not ratings.empty:
        avg_rating = ratings["Rating"].mean()
        if avg_rating >= RATING_STRONG:
            msg, kind = "Customers are highly satisfied — protect this with consistent quality checks.", "opportunity"
        elif avg_rating >= RATING_OK:
            msg, kind = "Ratings are solid but not exceptional — small tweaks could push you past 4.5.", "watch"
        else:
            msg, kind = "Ratings are below target — investigate returns or delivery complaints before scaling spend.", "risk"
        recs.append({"kind": kind, "title": f"Average product rating: {avg_rating:.2f} / 5", "body": msg})

    if not pay_status.empty:
        total_orders = pay_status["Orders"].sum()
        pending = pay_status[pay_status["PaymentStatus"].str.lower() != "paid"]["Orders"].sum()
        pending_pct = (pending / total_orders * 100) if total_orders else 0
        if pending_pct > 15:
            recs.append({"kind": "risk", "title": f"{pending_pct:.0f}% of orders have unpaid or pending payment",
                          "body": "Follow up on outstanding payments to protect cash flow."})
        elif pending_pct > 0:
            recs.append({"kind": "watch", "title": f"{pending_pct:.0f}% of orders still pending payment",
                          "body": "Small enough to monitor, but worth a light-touch reminder."})

    if not delivery_status.empty:
        total_orders = delivery_status["Orders"].sum()
        delivered = delivery_status[delivery_status["DeliveryStatus"].str.lower() == "delivered"]["Orders"].sum()
        delivered_pct = (delivered / total_orders * 100) if total_orders else 0
        if delivered_pct < 70:
            recs.append({"kind": "watch", "title": f"Only {delivered_pct:.0f}% of orders marked Delivered",
                          "body": "A large share are still Processing or Shipped — check for fulfillment bottlenecks."})

    if not cat_rev.empty and "Profit" in cat_rev.columns:
        best_cat = cat_rev.sort_values("Profit", ascending=False).iloc[0]
        recs.append({"kind": "opportunity", "title": f"\u201c{best_cat['Category']}\u201d is your most profitable category",
                      "body": f"It generated {fmt_currency(best_cat['Profit'])} in profit from "
                              f"{fmt_currency(best_cat['Revenue'])} in revenue. Shift promo budget here."})
    return recs


def business_health_score(kpis, avg_rating, delivered_pct, low_stock_pct):
    margin_score = max(0, min(100, kpis["margin_pct"] * 2.5))
    rating_score = max(0, min(100, (avg_rating / 5) * 100))
    fulfillment_score = max(0, min(100, delivered_pct))
    inventory_score = max(0, min(100, 100 - low_stock_pct))
    composite = margin_score * 0.30 + rating_score * 0.25 + fulfillment_score * 0.25 + inventory_score * 0.20
    if composite >= 80:
        label = "Excellent"
    elif composite >= 65:
        label = "Healthy"
    elif composite >= 45:
        label = "Needs Attention"
    else:
        label = "At Risk"
    return {
        "score": round(composite, 1), "label": label,
        "components": {"Margin": round(margin_score, 1), "Customer rating": round(rating_score, 1),
                        "Order fulfillment": round(fulfillment_score, 1), "Inventory health": round(inventory_score, 1)},
    }


# Resolve the database location once, up front — before any cached query runs.
RESOLVED_DB_PATH = resolve_db_path()

# =====================================================================================
# SIDEBAR — brand + filters
# =====================================================================================
st.sidebar.markdown(
    """<div class="brand-block"><div class="brand-logo">BI</div>
    <div><div class="brand-mark">Retail Business<br/>Intelligence Dashboard</div>
    <div class="brand-tagline">Sales &amp; Inventory Analytics</div></div></div>""",
    unsafe_allow_html=True,
)

_total_products = int(products_by_category()["Products"].sum())
_total_customers = int(customers_by_segment()["Customers"].sum())
st.sidebar.markdown(
    f"""<div class="sidebar-stats">
        <div class="sidebar-stat"><div class="sidebar-stat-value">{_total_products}</div><div class="sidebar-stat-label">Products</div></div>
        <div class="sidebar-stat"><div class="sidebar-stat-value">{_total_customers}</div><div class="sidebar-stat-label">Customers</div></div>
    </div>""",
    unsafe_allow_html=True,
)

st.sidebar.markdown('<div class="sidebar-label"><span class="dot"></span>FILTERS</div>', unsafe_allow_html=True)

with st.sidebar.container(border=True):
    category = st.selectbox("Category", get_categories(), key="flt_category")
    region = st.selectbox("Region", get_regions(), key="flt_region")

    lo, hi = get_date_bounds()
    lo_d, hi_d = datetime.strptime(lo, "%Y-%m-%d"), datetime.strptime(hi, "%Y-%m-%d")
    date_range = st.date_input("Order date range", value=(lo_d, hi_d), min_value=lo_d, max_value=hi_d, key="flt_dates")

if isinstance(date_range, tuple) and len(date_range) == 2:
    start_date, end_date = date_range[0].strftime("%Y-%m-%d"), date_range[1].strftime("%Y-%m-%d")
else:
    start_date, end_date = lo, hi

if st.sidebar.button("↺  Reset Filters", width='stretch'):
    for k in ("flt_category", "flt_region", "flt_dates"):
        st.session_state.pop(k, None)
    st.rerun()

st.sidebar.markdown("<div style='height:16px'></div>", unsafe_allow_html=True)
st.sidebar.markdown(
    f"""<div class="sidebar-footer-card">
        <div class="sidebar-footer-title">System Status</div>
        <div class="sidebar-status-row"><span class="status-dot" style="background:{COLORS['jade']}; color:{COLORS['jade']};"></span>Database connected</div>
        <div class="sidebar-status-row"><span class="status-dot" style="background:{COLORS['amber']}; color:{COLORS['amber']};"></span>AI engine live</div>
        <div class="sidebar-status-row"><span class="status-dot" style="background:{COLORS['primary']}; color:{COLORS['primary']};"></span>SQLite · local</div>
        <div class="sidebar-stack">Python · SQLite · Streamlit · Plotly</div>
    </div>""",
    unsafe_allow_html=True,
)

# =====================================================================================
# HERO
# =====================================================================================
today = datetime.now().strftime("%d %B %Y")
now_time = datetime.now().strftime("%I:%M %p")
st.markdown(
    f"""
    <div class="hero">
        <div class="hero-top">
            <div>
                <div class="hero-badge-row">
                    <div class="hero-logo">BI</div>
                    <div class="hero-eyebrow">EXECUTIVE DASHBOARD</div>
                </div>
                <div class="hero-title">Retail Business <span class="accent">Intelligence</span> Dashboard</div>
                <div class="hero-sub">Turning raw retail data into real-time decisions — powered by Python, SQL, Plotly &amp; Streamlit.</div>
            </div>
            <div class="hero-chip">
                <div style="font-size:0.72rem; color:#9FB0CE; text-transform:uppercase; letter-spacing:.06em;">Live snapshot</div>
                <div style="font-weight:700; margin-top:4px;">{today} &nbsp;·&nbsp; {now_time}</div>
            </div>
        </div>
        <div class="status-rail">
            <div class="status-pill"><span class="status-dot" style="background:{COLORS['jade']}; color:{COLORS['jade']};"></span>Database connected</div>
            <div class="status-pill"><span class="status-dot" style="background:{COLORS['amber']}; color:{COLORS['amber']};"></span>AI engine live</div>
            <div class="status-pill"><span class="status-dot" style="background:{COLORS['primary']}; color:{COLORS['primary']};"></span>Filters: {category} · {region}</div>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

kpis = get_kpis(category, start_date, end_date, region)

c1, c2, c3, c4, c5 = st.columns(5)
with c1:
    kpi_card("Net Revenue", fmt_currency(kpis["net_revenue"]), "primary", f"{fmt_currency(kpis['gross_revenue'])} gross")
with c2:
    kpi_card("Profit", fmt_currency(kpis["profit"]), "jade", f"{kpis['margin_pct']:.1f}% margin", COLORS["jade"])
with c3:
    kpi_card("Orders", fmt_number(kpis["orders"]), "teal", f"{kpis['active_customers']} active buyers")
with c4:
    kpi_card("Customers", fmt_number(kpis["customers"]), "amber", "total on file")
with c5:
    kpi_card("Products", fmt_number(kpis["products"]), "coral", "in catalog" if category == "All" else f"in {category}")

st.markdown("<div style='height:22px'></div>", unsafe_allow_html=True)

# =====================================================================================
# TABBED NAVIGATION
# =====================================================================================
tab_overview, tab_products, tab_customers, tab_sales, tab_inventory, tab_ai, tab_summary = st.tabs(
    ["◈ Overview", "◧ Products", "◎ Customers", "↗ Sales", "▣ Inventory", "✦ AI Recommendations", "▤ Executive Summary"]
)

# ---------------------------------------------------------------------------
# OVERVIEW
# ---------------------------------------------------------------------------
with tab_overview:
    col1, col2 = st.columns((1.4, 1))
    with col1:
        panel_start("Revenue & Profit Trend", "Daily performance across the selected period")
        trend = daily_revenue(category, start_date, end_date, region)
        if trend.empty:
            st.info("No orders in this date range / filter combination.")
        else:
            fig = px.area(trend, x="Date", y="Revenue", color_discrete_sequence=[CHART_SEQUENCE[0]])
            fig.add_scatter(x=trend["Date"], y=trend["Profit"], mode="lines+markers", name="Profit",
                             line=dict(color=CHART_SEQUENCE[4], width=2))
            fig.update_layout(height=340, margin=dict(l=10, r=10, t=10, b=10),
                               legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
                               plot_bgcolor="white", paper_bgcolor="white")
            st.plotly_chart(fig, width='stretch')
        panel_end()
    with col2:
        panel_start("Revenue by Category", "Where the money is coming from")
        cat_rev = revenue_by_category(start_date, end_date, region)
        if cat_rev.empty:
            st.info("No data for this filter.")
        else:
            fig = px.pie(cat_rev, values="Revenue", names="Category", hole=0.55, color_discrete_sequence=CHART_SEQUENCE)
            fig.update_traces(textinfo="percent+label", textposition="inside")
            fig.update_layout(height=340, margin=dict(l=10, r=10, t=10, b=10), showlegend=False)
            st.plotly_chart(fig, width='stretch')
        panel_end()

    col1, col2 = st.columns(2)
    with col1:
        panel_start("Top Products by Revenue", "Best sellers in the selected window")
        top_products = revenue_by_product(category, start_date, end_date, region, limit=6)
        if top_products.empty:
            st.info("No product sales in this filter.")
        else:
            fig = px.bar(top_products.sort_values("Revenue"), x="Revenue", y="Product", orientation="h",
                         color="Revenue", color_continuous_scale=["#EEF1FF", "#3A5AFE"])
            fig.update_layout(height=300, margin=dict(l=10, r=10, t=10, b=10), coloraxis_showscale=False)
            st.plotly_chart(fig, width='stretch')
        panel_end()
    with col2:
        panel_start("Top Customers by Spend", "Your most valuable relationships")
        top_cust_ov = top_customers(category, start_date, end_date, region, limit=6)
        if top_cust_ov.empty:
            st.info("No customer spend in this filter.")
        else:
            fig = px.bar(top_cust_ov.sort_values("TotalSpent"), x="TotalSpent", y="Customer", orientation="h",
                         color="TotalSpent", color_continuous_scale=["#E9F9EF", "#16A34A"])
            fig.update_layout(height=300, margin=dict(l=10, r=10, t=10, b=10), coloraxis_showscale=False)
            st.plotly_chart(fig, width='stretch')
        panel_end()

    panel_start("✦ Quick AI Read", "The single most important thing to act on right now")
    recs_quick = build_recommendations(category, start_date, end_date, region)
    if recs_quick:
        top_priority = next((r for r in recs_quick if r["kind"] == "risk"), recs_quick[0])
        insight_card(top_priority["kind"], top_priority["title"], top_priority["body"])
        st.caption("See the **✦ AI Recommendations** tab above for the full list.")
    else:
        st.info("Not enough data yet to generate recommendations for this filter.")
    panel_end()

# ---------------------------------------------------------------------------
# PRODUCTS
# ---------------------------------------------------------------------------
with tab_products:
    rev_products = revenue_by_product(category, start_date, end_date, region, limit=10)
    cat_counts = products_by_category()
    cat_rev_p = revenue_by_category(start_date, end_date, region)
    ratings = top_rated_products(category, limit=5)

    c1, c2, c3 = st.columns(3)
    with c1:
        kpi_card("Products Tracked", str(int(cat_counts["Products"].sum())), "primary")
    with c2:
        kpi_card("Best Seller", rev_products.iloc[0]["Product"] if not rev_products.empty else "—", "jade")
    with c3:
        kpi_card("Avg. Rating (top 5)", f"{ratings['Rating'].mean():.2f} / 5" if not ratings.empty else "—", "amber")

    st.markdown("<div style='height:20px'></div>", unsafe_allow_html=True)

    col1, col2 = st.columns((1.3, 1))
    with col1:
        panel_start("Revenue by Product", "Top 10 products in the selected filter")
        if rev_products.empty:
            st.info("No sales in this filter.")
        else:
            fig = px.bar(rev_products.sort_values("Revenue"), x="Revenue", y="Product", orientation="h",
                         color="Category", color_discrete_sequence=CHART_SEQUENCE)
            fig.update_layout(height=400, margin=dict(l=10, r=10, t=10, b=10))
            st.plotly_chart(fig, width='stretch')
        panel_end()
    with col2:
        panel_start("Products by Category", "Catalog composition")
        fig = px.bar(cat_counts, x="Products", y="Category", orientation="h", color="Category",
                     color_discrete_sequence=CHART_SEQUENCE)
        fig.update_layout(height=400, margin=dict(l=10, r=10, t=10, b=10), showlegend=False)
        st.plotly_chart(fig, width='stretch')
        panel_end()

    panel_start("Revenue vs. Profit by Category", "Where volume and margin actually line up")
    if cat_rev_p.empty:
        st.info("No data for this filter.")
    else:
        melted = cat_rev_p.melt(id_vars="Category", value_vars=["Revenue", "Profit"], var_name="Metric", value_name="Amount")
        fig = px.bar(melted, x="Category", y="Amount", color="Metric", barmode="group",
                     color_discrete_sequence=[CHART_SEQUENCE[0], CHART_SEQUENCE[4]])
        fig.update_layout(height=360, margin=dict(l=10, r=10, t=10, b=10))
        st.plotly_chart(fig, width='stretch')
    panel_end()

    panel_start("Highest Rated Products", "Top 5 — candidates for hero placement and testimonials")
    if ratings.empty:
        st.info("No products found for this filter.")
    else:
        fig = px.bar(ratings.sort_values("Rating"), x="Rating", y="Product", orientation="h",
                     color="Rating", color_continuous_scale=["#FEF3E2", "#F59E0B"], text="Rating")
        fig.update_traces(texttemplate="%{text:.1f}★", textposition="outside")
        fig.update_layout(height=300, margin=dict(l=10, r=10, t=10, b=10), coloraxis_showscale=False)
        st.plotly_chart(fig, width='stretch')
        st.dataframe(
            ratings.style.background_gradient(subset=["Rating"], cmap="YlGn").format({"Rating": "{:.1f} ★"}),
            width='stretch', hide_index=True,
        )
        best = ratings.iloc[0]
        insight_card("opportunity", f"★ “{best['Product']}” is your top-rated product",
                     f"Rating: {best['Rating']:.1f}/5. Use it in ads, homepage banners, and promotional campaigns.")
    panel_end()

    panel_start("Full Product Catalog", "Every product with live margin and stock")
    catalog = all_products()
    st.dataframe(
        catalog.style.format({"Price": "{:,.0f}", "CostPrice": "{:,.0f}", "MarginPct": "{:.1f}%", "Rating": "{:.1f}"}),
        width='stretch', hide_index=True,
    )
    st.download_button("↓ Download catalog (CSV)", catalog.to_csv(index=False).encode("utf-8"),
                        "product_catalog.csv", "text/csv")
    panel_end()

# ---------------------------------------------------------------------------
# CUSTOMERS
# ---------------------------------------------------------------------------
with tab_customers:
    top_cust = top_customers(category, start_date, end_date, region, limit=10)
    by_segment = customers_by_segment()
    by_region = customers_by_region()
    all_cust = all_customers_with_spend()

    c1, c2, c3 = st.columns(3)
    with c1:
        kpi_card("Total Customers", str(int(by_segment["Customers"].sum())), "primary")
    with c2:
        kpi_card("Top Customer", top_cust.iloc[0]["Customer"] if not top_cust.empty else "—", "jade")
    with c3:
        kpi_card("Customers With Orders", str(int((all_cust["Orders"] > 0).sum())), "amber")

    st.markdown("<div style='height:20px'></div>", unsafe_allow_html=True)

    col1, col2 = st.columns((1.3, 1))
    with col1:
        panel_start("Top Customers by Spend", "Top 10 in the selected filter")
        if top_cust.empty:
            st.info("No customer spend in this filter.")
        else:
            fig = px.bar(top_cust.sort_values("TotalSpent"), x="TotalSpent", y="Customer", orientation="h",
                         color="Segment", color_discrete_sequence=CHART_SEQUENCE)
            fig.update_layout(height=400, margin=dict(l=10, r=10, t=10, b=10))
            st.plotly_chart(fig, width='stretch')
        panel_end()
    with col2:
        panel_start("Customers by Segment", "Consumer, Corporate, Home Office")
        fig = px.pie(by_segment, values="Customers", names="Segment", hole=0.5, color_discrete_sequence=CHART_SEQUENCE)
        fig.update_traces(textinfo="percent+label")
        fig.update_layout(height=400, margin=dict(l=10, r=10, t=10, b=10), showlegend=False)
        st.plotly_chart(fig, width='stretch')
        panel_end()

    panel_start("Customers by Region", "Geographic distribution of your customer base")
    fig = px.bar(by_region, x="Region", y="Customers", color="Region", color_discrete_sequence=CHART_SEQUENCE)
    fig.update_layout(height=320, margin=dict(l=10, r=10, t=10, b=10), showlegend=False)
    st.plotly_chart(fig, width='stretch')
    panel_end()

    panel_start("Full Customer List", "Every customer with lifetime spend and order count")
    st.dataframe(all_cust.style.format({"TotalSpent": lambda v: fmt_currency(v)}), width='stretch', hide_index=True)
    st.download_button("↓ Download customers (CSV)", all_cust.to_csv(index=False).encode("utf-8"),
                        "customers.csv", "text/csv")
    panel_end()

# ---------------------------------------------------------------------------
# SALES
# ---------------------------------------------------------------------------
with tab_sales:
    trend_s = daily_revenue(category, start_date, end_date, region)
    pay_method = payment_method_mix(start_date, end_date)
    pay_status = payment_status_mix(start_date, end_date)
    delivery_status = delivery_status_mix(start_date, end_date)

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        kpi_card("Orders", fmt_number(kpis["orders"]), "primary")
    with c2:
        kpi_card("Net Revenue", fmt_currency(kpis["net_revenue"]), "jade")
    with c3:
        avg_order = kpis["net_revenue"] / kpis["orders"] if kpis["orders"] else 0
        kpi_card("Avg. Order Value", fmt_currency(avg_order), "teal")
    with c4:
        kpi_card("Discounts Given", fmt_currency(kpis["discounts"]), "amber")

    st.markdown("<div style='height:20px'></div>", unsafe_allow_html=True)

    panel_start("Daily Revenue Trend", "Track momentum across the selected period")
    if trend_s.empty:
        st.info("No orders in this filter.")
    else:
        fig = px.line(trend_s, x="Date", y="Revenue", markers=True, color_discrete_sequence=[CHART_SEQUENCE[0]])
        fig.update_layout(height=360, margin=dict(l=10, r=10, t=10, b=10), plot_bgcolor="white", paper_bgcolor="white")
        st.plotly_chart(fig, width='stretch')
    panel_end()

    col1, col2 = st.columns(2)
    with col1:
        panel_start("Payment Method Mix", "How customers are paying")
        if pay_method.empty:
            st.info("No data.")
        else:
            fig = px.pie(pay_method, values="Orders", names="PaymentMethod", hole=0.5, color_discrete_sequence=CHART_SEQUENCE)
            fig.update_traces(textinfo="percent+label")
            fig.update_layout(height=320, margin=dict(l=10, r=10, t=10, b=10), showlegend=False)
            st.plotly_chart(fig, width='stretch')
        panel_end()
    with col2:
        panel_start("Payment Status", "Paid vs. pending across orders")
        if pay_status.empty:
            st.info("No data.")
        else:
            fig = px.pie(pay_status, values="Orders", names="PaymentStatus", hole=0.5,
                         color_discrete_sequence=[CHART_SEQUENCE[4], CHART_SEQUENCE[2], CHART_SEQUENCE[5]])
            fig.update_traces(textinfo="percent+label")
            fig.update_layout(height=320, margin=dict(l=10, r=10, t=10, b=10), showlegend=False)
            st.plotly_chart(fig, width='stretch')
        panel_end()

    panel_start("Delivery Status", "Where orders currently stand in fulfillment")
    if delivery_status.empty:
        st.info("No data.")
    else:
        fig = px.bar(delivery_status, x="DeliveryStatus", y="Orders", color="DeliveryStatus",
                     color_discrete_sequence=CHART_SEQUENCE)
        fig.update_layout(height=300, margin=dict(l=10, r=10, t=10, b=10), showlegend=False)
        st.plotly_chart(fig, width='stretch')
    panel_end()

    panel_start("Order Feed", "Most recent orders in this filter")
    feed = order_feed(start_date, end_date, limit=200)
    st.dataframe(feed.style.format({"LineRevenue": lambda v: fmt_currency(v)}), width='stretch', hide_index=True)
    st.download_button("↓ Download orders (CSV)", feed.to_csv(index=False).encode("utf-8"), "orders.csv", "text/csv")
    panel_end()

# ---------------------------------------------------------------------------
# INVENTORY
# ---------------------------------------------------------------------------
with tab_inventory:
    inv = inventory_snapshot(category)
    inv_value = inventory_value_by_category()
    critical = inv[inv["StockQuantity"] < STOCK_CRITICAL]
    low = inv[(inv["StockQuantity"] >= STOCK_CRITICAL) & (inv["StockQuantity"] < STOCK_LOW)]
    healthy = inv[inv["StockQuantity"] >= STOCK_LOW]

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        kpi_card("Total Units in Stock", f"{int(inv['StockQuantity'].sum()):,}", "primary")
    with c2:
        kpi_card("Critical Stock Items", str(len(critical)), "coral")
    with c3:
        kpi_card("Low Stock Items", str(len(low)), "amber")
    with c4:
        kpi_card("Healthy Stock Items", str(len(healthy)), "jade")

    st.markdown("<div style='height:20px'></div>", unsafe_allow_html=True)

    col1, col2 = st.columns((1, 1.3))
    with col1:
        panel_start(
            "Inventory Health",
            f"""<span style="color:{COLORS['jade']};">●</span> Healthy ≥{STOCK_LOW} &nbsp;·&nbsp;
                <span style="color:{COLORS['amber']};">●</span> Low {STOCK_CRITICAL}-{STOCK_LOW-1} &nbsp;·&nbsp;
                <span style="color:{COLORS['coral']};">●</span> Critical &lt;{STOCK_CRITICAL}""",
        )
        health_df = pd.DataFrame({"Status": ["In Stock", "Low Stock", "Critical Stock"],
                                   "Products": [len(healthy), len(low), len(critical)]})
        fig = px.pie(health_df, values="Products", names="Status", hole=0.6, color="Status",
                     color_discrete_map={"In Stock": COLORS["jade"], "Low Stock": COLORS["amber"], "Critical Stock": COLORS["coral"]})
        fig.update_traces(textinfo="percent+label", textposition="inside")
        fig.update_layout(height=340, margin=dict(l=10, r=10, t=10, b=10), showlegend=False)
        st.plotly_chart(fig, width='stretch')
        panel_end()
    with col2:
        panel_start("Inventory Value by Category", "Cost-price value of stock currently held")
        if inv_value.empty:
            st.info("No data.")
        else:
            fig = px.bar(inv_value.sort_values("StockValue"), x="StockValue", y="Category", orientation="h",
                         color="Category", color_discrete_sequence=CHART_SEQUENCE)
            fig.update_layout(height=340, margin=dict(l=10, r=10, t=10, b=10), showlegend=False)
            st.plotly_chart(fig, width='stretch')
        panel_end()

    panel_start("Restock Priority List", "Lowest-stock products first — act on Critical before Low stock items")
    if inv.empty:
        st.info("No products for this filter.")
    else:
        def status_label(qty):
            if qty < STOCK_CRITICAL:
                return "Critical"
            elif qty < STOCK_LOW:
                return "Low"
            return "Healthy"

        def status_style(val):
            badge_colors = {
                "Critical": (COLORS["coral_soft"], COLORS["coral"]),
                "Low": (COLORS["amber_soft"], COLORS["amber"]),
                "Healthy": (COLORS["jade_soft"], COLORS["jade"]),
            }
            bg, fg = badge_colors.get(val, (COLORS["surface"], COLORS["text"]))
            return f"background-color:{bg}; color:{fg}; font-weight:600; border-radius:6px;"

        display = inv.copy()
        display["Status"] = display["StockQuantity"].apply(status_label)
        st.dataframe(
            display[["Product", "Category", "Brand", "StockQuantity", "Status", "Price", "Rating"]]
            .style.format({"Price": lambda v: fmt_currency(v), "Rating": "{:.1f}"})
            .map(status_style, subset=["Status"]),
            width='stretch', hide_index=True,
        )
        st.download_button("↓ Download inventory (CSV)", inv.to_csv(index=False).encode("utf-8"),
                            "inventory.csv", "text/csv")
    panel_end()

    if not critical.empty:
        worst = critical.iloc[0]
        insight_card("risk", f"Restock “{worst['Product']}” immediately",
                     f"Only {int(worst['StockQuantity'])} units remain. This is the highest-priority reorder right now.")

# ---------------------------------------------------------------------------
# AI RECOMMENDATIONS
# ---------------------------------------------------------------------------
with tab_ai:
    recs = build_recommendations(category, start_date, end_date, region)
    if not recs:
        st.info("Not enough data in this filter to generate recommendations. Try widening the date range or category.")
    else:
        order = {"risk": 0, "watch": 1, "opportunity": 2, "info": 3}
        recs_sorted = sorted(recs, key=lambda r: order.get(r["kind"], 9))
        counts = {"risk": 0, "watch": 0, "opportunity": 0, "info": 0}
        for r in recs:
            counts[r["kind"]] = counts.get(r["kind"], 0) + 1

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("▼ Risks", counts["risk"])
        c2.metric("◉ Watchlist", counts["watch"])
        c3.metric("▲ Opportunities", counts["opportunity"])
        c4.metric("○ Informational", counts["info"])

        st.markdown("<div style='height:10px'></div>", unsafe_allow_html=True)

        panel_start("Recommendation Feed", "Ordered by priority — risks first")
        for r in recs_sorted:
            insight_card(r["kind"], r["title"], r["body"])
        panel_end()

        st.caption("These recommendations are generated by transparent, rule-based analysis of your current "
                   "filters — every one traces back to a specific SQL query, not a black box.")

# ---------------------------------------------------------------------------
# EXECUTIVE SUMMARY
# ---------------------------------------------------------------------------
with tab_summary:
    ratings_all = top_rated_products(category, limit=1000)
    delivery_all = delivery_status_mix(start_date, end_date)
    inv_all = inventory_snapshot(category)

    avg_rating = ratings_all["Rating"].mean() if not ratings_all.empty else 0
    total_orders_all = delivery_all["Orders"].sum() if not delivery_all.empty else 0
    delivered_all = delivery_all[delivery_all["DeliveryStatus"].str.lower() == "delivered"]["Orders"].sum() if not delivery_all.empty else 0
    delivered_pct = (delivered_all / total_orders_all * 100) if total_orders_all else 0
    low_stock_pct = (inv_all["StockQuantity"] < STOCK_LOW).sum() / len(inv_all) * 100 if not inv_all.empty else 0

    health = business_health_score(kpis, avg_rating, delivered_pct, low_stock_pct)

    col1, col2 = st.columns((1, 1.6))
    with col1:
        panel_start("Business Health Score", "Composite of margin, satisfaction, fulfillment, inventory")
        fig = go.Figure(go.Indicator(
            mode="gauge+number", value=health["score"],
            number={"suffix": " / 100", "font": {"size": 32, "family": "JetBrains Mono"}},
            gauge={"axis": {"range": [0, 100]}, "bar": {"color": COLORS["primary"]}, "bgcolor": "white",
                   "steps": [{"range": [0, 45], "color": COLORS["coral_soft"]},
                             {"range": [45, 65], "color": COLORS["amber_soft"]},
                             {"range": [65, 100], "color": COLORS["jade_soft"]}]},
        ))
        fig.update_layout(height=260, margin=dict(l=20, r=20, t=20, b=10))
        st.plotly_chart(fig, width='stretch')
        st.markdown(f"<div style='text-align:center; font-weight:700; font-family:Sora,sans-serif; font-size:1.1rem;'>"
                    f"Status: {health['label']}</div>", unsafe_allow_html=True)
        panel_end()
    with col2:
        panel_start("Score Components", "What's driving the composite score")
        for name, val in health["components"].items():
            st.markdown(f"**{name}** — {val:.1f}/100")
            st.progress(min(1.0, max(0.0, val / 100)))
        panel_end()

    c1, c2, c3, c4, c5 = st.columns(5)
    with c1:
        kpi_card("Net Revenue", fmt_currency(kpis["net_revenue"]), "primary")
    with c2:
        kpi_card("Profit", fmt_currency(kpis["profit"]), "jade")
    with c3:
        kpi_card("Margin", f"{kpis['margin_pct']:.1f}%", "teal")
    with c4:
        kpi_card("Avg. Rating", f"{avg_rating:.2f}/5", "amber")
    with c5:
        kpi_card("Delivered", f"{delivered_pct:.0f}%", "coral")

    st.markdown("<div style='height:16px'></div>", unsafe_allow_html=True)

    panel_start("Narrative Summary", "Auto-written from the numbers above")
    recs_sum = build_recommendations(category, start_date, end_date, region)
    risk_count = sum(1 for r in recs_sum if r["kind"] == "risk")
    opp_count = sum(1 for r in recs_sum if r["kind"] == "opportunity")
    st.markdown(f"""
Over the selected period, the business generated **{fmt_currency(kpis['net_revenue'])}** in net revenue
at a **{kpis['margin_pct']:.1f}%** margin, producing **{fmt_currency(kpis['profit'])}** in profit.
Average product rating stands at **{avg_rating:.2f}/5**, and **{delivered_pct:.0f}%** of orders have completed delivery.

The AI engine flagged **{risk_count} risk item(s)** requiring near-term action and **{opp_count} opportunity area(s)**
worth additional investment — see the **AI Recommendations** tab for the full breakdown.

**Priorities for the next review cycle:**
- Resolve any critical stock items before they cause lost sales.
- Reinforce marketing spend behind the top revenue product and category.
- Keep an eye on payment and delivery completion rates as volume grows.
- Maintain average rating at or above **4.5** through quality and service consistency.
""")
    panel_end()
    st.caption("Generated automatically from live SQLite data — refresh the page after new orders are recorded.")

# =====================================================================================
# FOOTER
# =====================================================================================
st.markdown("---")
st.caption("Developed by C. Rama Subbu Lakshmi · Retail Business Intelligence Dashboard")