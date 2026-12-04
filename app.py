import streamlit as st
import random, os, glob, urllib.parse, base64, time, re, sqlite3, hashlib, secrets, datetime
from PIL import Image
import streamlit.components.v1 as components
import pandas as pd
st.set_page_config(page_title="SmartWardrobe - Premium Golden Logo", page_icon="👗", layout="wide")
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
IMAGE_DIR = os.path.join(BASE_DIR, "images")
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
BRANDING_DIR = os.path.join(ASSETS_DIR, "branding")
HERO_DIR = os.path.join(ASSETS_DIR, "hero")
os.makedirs(ASSETS_DIR, exist_ok=True)
os.makedirs(BRANDING_DIR, exist_ok=True)
os.makedirs(HERO_DIR, exist_ok=True)
LOGO_LIGHT = os.path.join(BRANDING_DIR, "smartwardrobe-logo-light.png")
LOGO_DARK = os.path.join(BRANDING_DIR, "smartwardrobe-logo-dark.png")
HERO_LIGHT_SRC = os.path.join(HERO_DIR, "light_hero.png")
HERO_DARK_SRC = os.path.join(HERO_DIR, "dark_hero.png")
def get_logo_base64(is_dark):
    try:
        target = LOGO_DARK if is_dark else LOGO_LIGHT
        if not os.path.exists(target):
            target = LOGO_LIGHT if os.path.exists(LOGO_LIGHT) else LOGO_DARK
        if os.path.exists(target) and os.path.getsize(target) > 100:
            with open(target, "rb") as f:
                b64 = base64.b64encode(f.read()).decode()
                return f"data:image/png;base64,{b64}"
    except: pass
    return None
def render_sidebar_logo(is_dark_mode):
    data_uri = get_logo_base64(is_dark_mode)
    bg = "#000000" if is_dark_mode else "#FFFFFF"
    border = "#D4AF5A" if is_dark_mode else "#E8D5B5"
    if data_uri:
        html = "<div style=\"display:flex; flex-direction:column; align-items:center; justify-content:center; padding:6px; margin:0 0 8px 0; border-radius:10px; border:1.2px solid " + border + "; background:" + bg + "; box-shadow:0 2px 10px rgba(212,175,55,0.12); animation: softFadeIn 0.6s ease-out;\"><img src=\"" + data_uri + "\" style=\"max-width:95px; width:95px; height:auto; object-fit:contain; animation: aestheticFloat 3s ease-in-out infinite;\" alt=\"SmartWardrobe\" /></div>"
        st.sidebar.markdown(html, unsafe_allow_html=True)
HERO_BANNER_CSS = """
@import url('https://fonts.cdnfonts.com/css/nautilus-pompilius');
.hero-banner-wrapper { width: 100%; border-radius: 16px; overflow: hidden; margin: 0 0 16px 0; border: 1.5px solid; display: block; animation: softFadeIn 0.8s ease-out; }
.hero-banner-light { border-color: #E8D5B5; background: #FFFEF9; }
.hero-banner-dark { border-color: #D4AF5A; background: #0A0502; box-shadow: 0 8px 24px rgba(0,0,0,0.4), 0 0 20px rgba(212,175,90,0.15); }
.hero-banner-wrapper img { width: 100% !important; height: auto !important; display: block; object-fit: contain !important; object-position: center !important; }
"""
def render_hero_banner(is_dark_mode):
    hero_path = HERO_DARK_SRC if is_dark_mode else HERO_LIGHT_SRC
    wrapper_class = "hero-banner-dark" if is_dark_mode else "hero-banner-light"
    actual_path = hero_path
    if not os.path.exists(actual_path):
        for ext in [".png",".jpg",".jpeg",".webp"]:
            test = hero_path.replace(".png", ext)
            if os.path.exists(test): actual_path = test; break
    if os.path.exists(actual_path):
        st.markdown('<div class="hero-banner-wrapper ' + wrapper_class + '">', unsafe_allow_html=True)
        st.image(actual_path, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)
DB_PATH = os.path.join(BASE_DIR, "smartwardrobe_auth.db")
SUPER_ADMIN_EMAIL = "aditi@smartwardrobe.local"
SUPER_ADMIN_ID = "ADITI_SUPER_001"
def get_conn():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn
def hash_password(password, salt): return hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), 100000).hex()
def verify_password(password, salt, hash_val): return hash_password(password, salt) == hash_val
def init_db():
    conn = get_conn(); cur = conn.cursor()
    cur.execute("""CREATE TABLE IF NOT EXISTS users (id TEXT PRIMARY KEY, email TEXT UNIQUE NOT NULL, username TEXT NOT NULL, password_hash TEXT NOT NULL, salt TEXT NOT NULL, role TEXT NOT NULL CHECK(role IN ('User','Admin','SuperAdmin')), is_active INTEGER DEFAULT 1, created_at TEXT NOT NULL)""")
    cur.execute("""CREATE TABLE IF NOT EXISTS admin_logs (id INTEGER PRIMARY KEY AUTOINCREMENT, actor_id TEXT NOT NULL, actor_email TEXT NOT NULL, action TEXT NOT NULL, target_id TEXT, details TEXT, timestamp TEXT NOT NULL)""")
    conn.commit(); cur.execute("SELECT * FROM users WHERE email=?", (SUPER_ADMIN_EMAIL,))
    if not cur.fetchone():
        salt = secrets.token_hex(16); pwd_hash = hash_password("Aditi@123", salt)
        cur.execute("INSERT INTO users (id,email,username,password_hash,salt,role,is_active,created_at) VALUES (?,?,?,?,?,?,?,?)", (SUPER_ADMIN_ID, SUPER_ADMIN_EMAIL, "Aditi", pwd_hash, salt, "SuperAdmin", 1, datetime.datetime.now().isoformat())); conn.commit()
    conn.close()
def create_user(email, username, password, role="User"):
    if role!= "User": role = "User"
    conn = get_conn(); cur = conn.cursor(); cur.execute("SELECT * FROM users WHERE email=?", (email,))
    if cur.fetchone(): conn.close(); return False, "Email already exists"
    salt = secrets.token_hex(16); pwd_hash = hash_password(password, salt); uid = secrets.token_hex(8)
    cur.execute("INSERT INTO users (id,email,username,password_hash,salt,role,is_active,created_at) VALUES (?,?,?,?,?,?,?,?)", (uid, email, username, pwd_hash, salt, role, 1, datetime.datetime.now().isoformat())); conn.commit(); conn.close(); return True, "User created"
def authenticate(email, password):
    conn = get_conn(); cur = conn.cursor(); cur.execute("SELECT * FROM users WHERE email=? AND is_active=1", (email,)); row = cur.fetchone(); conn.close()
    if not row: return None
    if verify_password(password, row["salt"], row["password_hash"]): return dict(row)
    return None
def get_all_users():
    conn = get_conn(); cur = conn.cursor(); cur.execute("SELECT id,email,username,role,is_active,created_at FROM users ORDER BY created_at DESC"); rows = cur.fetchall(); conn.close(); return [dict(r) for r in rows]
def update_role(actor, target_id, new_role):
    if target_id == SUPER_ADMIN_ID: return False, "Cannot modify Super Admin Aditi - Protected"
    if new_role == "SuperAdmin": return False, "Cannot promote to Super Admin"
    if actor["role"]!= "SuperAdmin": return False, "Only Super Admin can change roles"
    conn = get_conn(); cur = conn.cursor(); cur.execute("SELECT * FROM users WHERE id=?", (target_id,))
    if not cur.fetchone(): conn.close(); return False, "User not found"
    cur.execute("UPDATE users SET role=? WHERE id=?", (new_role, target_id)); conn.commit(); conn.close()
    log_action(actor["id"], actor["email"], f"ROLE_CHANGE to {new_role}", target_id, f"Changed {target_id} to {new_role}"); return True, "Role updated"
def log_action(actor_id, actor_email, action, target_id=None, details=None):
    conn = get_conn(); cur = conn.cursor(); cur.execute("INSERT INTO admin_logs (actor_id,actor_email,action,target_id,details,timestamp) VALUES (?,?,?,?,?,?)", (actor_id, actor_email, action, target_id, details, datetime.datetime.now().isoformat())); conn.commit(); conn.close()
def get_logs(limit=100):
    conn = get_conn(); cur = conn.cursor(); cur.execute("SELECT * FROM admin_logs ORDER BY timestamp DESC LIMIT ?", (limit,)); rows = cur.fetchall(); conn.close(); return [dict(r) for r in rows]
def is_super_admin(): return st.session_state.get('user_role') == "SuperAdmin" and st.session_state.get('user_id') == SUPER_ADMIN_ID
def is_admin(): return st.session_state.get('user_role') in ["Admin","SuperAdmin"]
def can_access_admin_dashboard(): return is_admin()
def require_admin():
    if not is_admin(): st.error("Admin access required - Protected"); st.stop()
def render_admin_table(df, is_dark_mode):
    if df is None or df.empty:
        st.info("No data"); return
    cols = list(df.columns)
    if is_dark_mode:
        table_bg = "#2E2E2E"; header_bg = "#3A3320"; header_color = "#FFD700"; cell_bg = "#2E2E2E"; cell_color = "#F5D98B"; border_color = "#D4AF5A"; border_bottom = "#3A3A3A"
    else:
        table_bg = "#FFFFFF"; header_bg = "#FFF8E1"; header_color = "#000000"; cell_bg = "#FFFFFF"; cell_color = "#000000"; border_color = "#E8D5B5"; border_bottom = "#EEEEEE"
    html = '<div style="background:' + table_bg + '; border:1.8px solid ' + border_color + '; border-radius:12px; overflow:hidden; margin:8px 0;"><div style="overflow-x:auto;"><table style="width:100%; border-collapse:collapse; background:' + table_bg + ';"><thead><tr>'
    for c in cols: html += '<th style="background:' + header_bg + '; color:' + header_color + '; padding:11px; border-bottom:1.5px solid ' + border_color + '; text-align:left;">' + c + '</th>'
    html += '</tr></thead><tbody>'
    for _, row in df.iterrows():
        html += '<tr>'
        for v in row:
            txt = str(v).replace("&","&amp;").replace("<","&lt;").replace(">","&gt;")
            html += '<td style="background:' + cell_bg + '; color:' + cell_color + '; padding:10px; border-bottom:1px solid ' + border_bottom + ';">' + txt + '</td>'
        html += '</tr>'
    html += '</tbody></table></div></div>'
    st.markdown(html, unsafe_allow_html=True)
def render_gray_box(is_dark_mode, username, email, role, uid):
    bg = "#2E2E2E" if is_dark_mode else "#FFFFFF"; border = "#D4AF5A" if is_dark_mode else "#E8D5B5"; txt = "#F5D98B" if is_dark_mode else "#000000"; gold = "#FFD700" if is_dark_mode else "#000000"
    html = f'<div style="background:{bg}; border:1.8px solid {border}; border-radius:12px; padding:14px; margin-bottom:12px; box-shadow:0 0 12px rgba(212,175,90,0.25);"><p style="color:{txt}; margin:0; font-size:14px;"><b style="color:{gold};">{username}</b> - <span style="color:{txt};">{email}</span> - Role: <code style="background:{"#3A3320" if is_dark_mode else "#FFF8E1"}; color:{gold}; border:1px solid {border}; padding:2px 6px; border-radius:4px;">{role}</code> - ID: {uid}</p></div>'
    st.markdown(html, unsafe_allow_html=True)
def render_wardrobe_gray_box(is_dark_mode, title, count):
    bg = "#2E2E2E" if is_dark_mode else "#FFFFFF"; border = "#D4AF5A" if is_dark_mode else "#E8D5B5"; txt = "#F5D98B" if is_dark_mode else "#000000"
    html = f'<div style="background:{bg}; border:1.8px solid {border}; border-radius:12px; padding:12px; margin-bottom:8px;"><p style="color:{txt}; margin:0;"><b style="color:{"#FFD700" if is_dark_mode else "#000"};">{title}</b>: {count} items</p></div>'
    st.markdown(html, unsafe_allow_html=True)
init_db()
if 'theme' not in st.session_state: st.session_state.theme = "light"
def toggle_theme(): st.session_state.theme = "dark" if st.session_state.theme == "light" else "light"
theme = st.session_state.theme; is_dark = theme == "dark"
components.html("<script>localStorage.setItem('smartwardrobe_theme','" + theme + "');</script>", height=0)
c_title, c_toggle = st.columns([8, 2])
with c_toggle: st.button("Light Mode" if is_dark else "Dark Mode", on_click=toggle_theme, key="theme_toggle_top", use_container_width=True)
final_asset_path = os.path.join(BRANDING_DIR, "splash.mp4")
if not os.path.exists(final_asset_path):
    final_asset_path = os.path.join(ASSETS_DIR, "splash.mp4")
    if not os.path.exists(final_asset_path):
        alt_path = os.path.join(BASE_DIR, "splash.mp4")
        if os.path.exists(alt_path): final_asset_path = alt_path
if 'splash_done' not in st.session_state: st.session_state.splash_done = False
if not st.session_state.splash_done:
    st.session_state.splash_done = True; splash_placeholder = st.empty(); use_video = False; video_data_uri = ""
    if os.path.exists(final_asset_path):
        try:
            size_mb = os.path.getsize(final_asset_path) / (1024*1024)
            if size_mb < 12:
                with open(final_asset_path, "rb") as f: b64 = base64.b64encode(f.read()).decode(); video_data_uri = "data:video/mp4;base64," + b64; use_video = True
        except: use_video = False
    with splash_placeholder.container():
        if use_video and video_data_uri:
            splash_html = "<div style=\"position:fixed; top:0; left:0; width:100vw; height:100vh; background:#000; z-index:9999999; display:flex; align-items:center; justify-content:center; overflow:hidden;\"><video autoplay muted playsinline style=\"width:100vw; height:100vh; object-fit:contain; background:#000;\"><source src=\"" + video_data_uri + "\" type=\"video/mp4\"></video></div>"
            components.html(splash_html, height=700, scrolling=False); time.sleep(3.8)
        else:
            fallback_html = """<div style="position:fixed; top:0; left:0; width:100vw; height:100vh; background:#000; z-index:9999999; display:flex; flex-direction:column; align-items:center; justify-content:center;"><div style="width:120px; height:160px; border:3px solid #D4AF37; border-radius:50px; display:flex; align-items:center; justify-content:center; background: radial-gradient(ellipse at center, #1a1a1a 0%, #000 100%); box-shadow: 0 0 40px rgba(212,175,55,0.6);"><div style="font-family:serif; font-size:70px; color:#D4AF37; font-weight:bold; line-height:0.8; text-align:center; text-shadow: 0 0 15px #D4AF37;">S<br><span style="margin-left:15px;">W</span><div style="font-size:12px; margin-top:-5px;">*</div></div></div></div>"""
            components.html(fallback_html, height=700, scrolling=False); time.sleep(3.5)
    splash_placeholder.empty(); st.rerun()
if 'authenticated' not in st.session_state: st.session_state.authenticated = False
if 'user_role' not in st.session_state: st.session_state.user_role = None
if 'user_id' not in st.session_state: st.session_state.user_id = None
if 'user_email' not in st.session_state: st.session_state.user_email = None
if 'user_name' not in st.session_state: st.session_state.user_name = None
def render_auth_gate():
    if st.session_state.authenticated: return True
    st.markdown("<h2 style='text-align:center;'>SmartWardrobe - Secure Login</h2>", unsafe_allow_html=True)
    tab_login, tab_signup = st.tabs(["Login", "Signup - User Only"])
    with tab_login:
        email = st.text_input("Email", key="login_email"); pwd = st.text_input("Password", type="password", key="login_pwd")
        if st.button("Login", type="primary", use_container_width=True, key="btn_login"):
            user = authenticate(email, pwd)
            if user:
                st.session_state.authenticated = True; st.session_state.user_role = user["role"]; st.session_state.user_email = user["email"]; st.session_state.user_id = user["id"]; st.session_state.user_name = user["username"]
                st.success(f"Welcome {user['username']} - {user['role']}"); st.rerun()
            else: st.error("Invalid credentials or disabled")
    with tab_signup:
        new_email = st.text_input("New Email", key="signup_email"); new_user = st.text_input("Username", key="signup_user"); new_pwd = st.text_input("New Password", type="password", key="signup_pwd"); confirm = st.text_input("Confirm Password", type="password", key="signup_confirm")
        if st.button("Create Account - User Role Only", use_container_width=True, key="btn_signup"):
            if not new_email or not new_user or not new_pwd: st.error("All fields required")
            elif new_pwd!= confirm: st.error("Passwords mismatch")
            elif len(new_pwd) < 6: st.error("Min 6 chars")
            else:
                ok, msg = create_user(new_email, new_user, new_pwd, "User")
                if ok: st.success("Account created - Login now - Role User")
                else: st.error(msg)
    return False
if not render_auth_gate(): st.stop()
render_sidebar_logo(is_dark)
st.sidebar.markdown(f"**Logged in:** {st.session_state.user_name} - {st.session_state.user_role}")
if st.sidebar.button(f"Logout {st.session_state.user_email}", key="logout_btn", use_container_width=True):
    st.session_state.authenticated = False; st.session_state.user_role = None; st.session_state.user_id = None; st.session_state.user_email = None; st.session_state.user_name = None; st.rerun()
light_base_css = """
@import url('https://fonts.googleapis.com/css2?family=Great+Vibes&family=Inter:wght@400;600&family=Playfair+Display:wght@700&display=swap');
@import url('https://fonts.cdnfonts.com/css/nautilus-pompilius');
.orange-box { background:#FFF3E0; border-radius:12px; padding:15px; border-left:5px solid #FF9800; min-height:170px; box-shadow:0 2px 8px rgba(0,0,0,0.1); animation: softFadeIn 0.8s ease-out; }
.pink-box { background:#FCE4EC; border-radius:12px; padding:15px; border-left:5px solid #E91E63; min-height:170px; animation: softFadeIn 0.9s ease-out; }
.yellow-box { background:#FFF9C4; border-radius:12px; padding:15px; border-left:5px solid #FFC107; min-height:170px; animation: softFadeIn 1.0s ease-out; }
.purple-box { background:#F3E5F5; border-radius:12px; padding:15px; border-left:5px solid #9C27B0; min-height:170px; border:2px solid #9C27B0; animation: softFadeIn 1.1s ease-out; }
.dress-card { background:white; border-radius:12px; padding:15px; box-shadow:0 4px 12px rgba(0,0,0,0.15); text-align:center; margin-bottom:15px; border:1px solid #eee; }
.skin-circle { width:50px; height:50px; border-radius:50%; border:3px solid #FFD700; display:inline-block; }
.color-badge { display:inline-block; padding:4px 8px; border-radius:15px; color:white; font-size:11px; font-weight:bold; margin:2px; animation: badgePop 0.6s ease-out backwards; }
.kurti-box { background:white; border-radius:12px; border:2px solid #FFD700; padding:8px; text-align:center; }
.poster-box { background:#FFFEF9; border:1px solid #E8D5B5; border-radius:16px; padding:18px; box-shadow:0 4px 20px rgba(0,0,0,0.06); text-align:center; animation: posterGlow 4s ease-in-out infinite; }
.poster-img-small { animation: aestheticFloat 3s ease-in-out infinite; }
.poster-img-small img { max-height:150px!important; width:auto!important; object-fit:contain; border-radius:12px; margin:auto; display:block; border:1px solid #F0E6D3; background:white; padding:5px; }
.poster-item { background:#FFFEF9; border:1px solid #F0E6D3; border-radius:12px; padding:14px; margin-bottom:12px; font-size:13.5px; line-height:1.8; text-align:left; color:#000; font-family:'Inter', sans-serif; animation: softFadeIn 0.8s ease-out backwards; }
.poster-title { font-family:'Times New Roman', serif; font-size:22px; letter-spacing:5px; margin:0; font-weight:700; color:#000; animation: shimmerText 3s ease-in-out infinite; }
.poster-subtitle { font-family:'Great Vibes', cursive; color:#000; margin:4px 0; font-size:22px; animation: fadeInHandwriting 1.2s ease-out; }
.beige-heart { color:#D8CAB8; font-size:18px; display:inline-block; animation: beigePulse 2s ease-in-out infinite; }
.wishlist-logo-btn { display:inline-flex; align-items:center; gap:8px; background:white; border:1.5px solid #E0E0E0; border-radius:20px; padding:8px 16px; text-decoration:none; font-size:13px; font-weight:700; color:#000; margin:4px; box-shadow:0 2px 6px rgba(0,0,0,0.08); animation: logoBounce 2s ease-in-out infinite; transition: all 0.3s ease; }
div[data-testid="stSelectbox"] > div > div { border: 1.8px solid #E8D5B5!important; border-radius: 12px!important; overflow: hidden; background: white; }
div[data-baseweb="select"] > div { background: #FFFFFF!important; border-radius: 12px!important; }
div[data-baseweb="select"] > div > div:last-child { background: #FFF8E1!important; border-left: 2px solid #D4AF5A!important; border-radius: 0 10px 10px 0!important; min-width: 48px!important; width: 48px!important; display: flex; align-items: center; justify-content: center; }
div[data-baseweb="select"] svg { fill: #D4AF5A!important; width: 20px!important; height: 20px!important; }
@keyframes softFadeIn { from{opacity:0; transform:translateY(14px)} to{opacity:1; transform:translateY(0)} }
@keyframes aestheticFloat { 0%,100%{transform:translateY(0px)} 50%{transform:translateY(-6px)} }
@keyframes beigePulse { 0%,100%{transform:scale(1); opacity:0.9} 50%{transform:scale(1.25); opacity:1; text-shadow:0 0 8px #D8CAB8} }
@keyframes shimmerText { 0%,100%{text-shadow:0 0 0px rgba(0,0,0,0)} 50%{text-shadow:0 0 12px rgba(216,202,184,0.6)} }
@keyframes posterGlow { 0%,100%{box-shadow:0 4px 20px rgba(0,0,0,0.06)} 50%{box-shadow:0 8px 30px rgba(216,202,184,0.35)} }
@keyframes fadeInHandwriting { from{opacity:0; transform:translateY(10px) scale(0.95)} to{opacity:1; transform:translateY(0) scale(1)} }
@keyframes logoBounce { 0%,100%{transform:translateY(0)} 50%{transform:translateY(-3px)} }
@keyframes badgePop { from{transform:scale(0)} to{transform:scale(1)} }
@keyframes typing { from{width:0} to{width:100%} }
@keyframes blink { from,to{border-color:transparent} 50%{border-color:#FFD700} }
@keyframes liquidMorph { 0%{border-radius: 60% 40% 30% 70% / 60% 30% 70% 40%;} 50%{border-radius: 30% 60% 70% 40% / 50% 60% 30% 60%;} 100%{border-radius: 60% 40% 30% 70% / 60% 30% 70% 40%;} }
@keyframes waveIn { from{opacity:0; transform:translateY(30px)} to{opacity:1; transform:translateY(0)} }
@keyframes skinPulse { 0%,100%{transform:scale(1)} 50%{transform:scale(1.08)} }
h1 { font-family: 'Nautilus Pompilius', cursive !important; font-weight: 400 !important; overflow:hidden !important; white-space:nowrap !important; border-right: 3px solid #FFD700 !important; animation: typing 3.5s steps(40, end), blink 0.8s step-end infinite !important; display: inline-block !important; max-width: 100% !important; letter-spacing: 1px !important; }
div.stButton > button[kind="primary"] { border-radius: 12px!important; animation: liquidMorph 4s ease-in-out infinite!important; background: linear-gradient(135deg, #FFD700, #FF8C00)!important; color: black!important; font-weight:bold!important; }
.dress-card { transition: transform 0.6s cubic-bezier(0.175, 0.885, 0.32, 1.275)!important; animation: waveIn 0.6s ease-out; }
.dress-card:hover { transform: perspective(1000px) rotateY(10deg) scale(1.03)!important; box-shadow: 0 15px 30px rgba(0,0,0,0.2)!important; border-color:#FFD700!important; }
.skin-circle { animation: skinPulse 2.5s infinite; }
"""
dark_override_css = """
.stApp { background: linear-gradient(180deg, #080808 0%, #111111 100%)!important; }
[data-testid="stSidebar"] { background: #0F0E0B!important; border-right: 2px solid #D4AF5A!important; }
[data-testid="stSidebar"] h1, [data-testid="stSidebar"] h2, [data-testid="stSidebar"] h3,
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] strong,
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] b,
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] span,
[data-testid="stSidebar"] div[data-testid="stWidgetLabel"] p,
[data-testid="stSidebar"] label p,
[data-testid="stSidebar"] [data-testid="stWidgetLabel"] { color: #F5D98B!important; font-weight: 600!important; }
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p, .stCaption, small { color: #F5D98B!important; font-weight: 600!important; }
[data-testid="stSidebar"] [data-testid="stTextInput"] > div > div,
[data-testid="stSidebar"] div[data-baseweb="base-input"],
[data-testid="stSidebar"] input { border: 2px solid #D4AF5A!important; background: #2E2E2E!important; color: #F5D98B!important; }
[data-testid="stSidebar"] div[data-baseweb="select"] > div { border: 2px solid #D4AF5A!important; background: #2E2E2E!important; color: #F5D98B!important; border-radius: 12px!important; overflow: hidden; }
[data-testid="stTextInput"] > div > div, div[data-baseweb="base-input"], div[data-baseweb="input"] > div, input { border: 1.8px solid #D4AF5A!important; background: #2E2E2E!important; color: #F5D98B!important; box-shadow: 0 0 0 1px #D4AF5A inset, 0 0 12px rgba(212,175,90,0.25)!important; }
[data-testid="stSelectbox"] > div > div, div[data-baseweb="select"] > div { border: 1.8px solid #D4AF5A!important; background: #2E2E2E!important; color: #F5D98B!important; border-radius: 12px!important; overflow: hidden; }
.stApp div.stButton > button[kind="secondary"] { background: #2E2E2E!important; color: #F5D98B!important; border: 1.8px solid #D4AF5A!important; border-radius: 10px!important; box-shadow: 0 0 12px rgba(212,175,90,0.35), 0 2px 8px rgba(0,0,0,0.4)!important; }
.stApp div.stButton > button[kind="secondary"] p, .stApp div.stButton > button[kind="secondary"] span { color: #F5D98B!important; font-weight: 600!important; }
div[data-testid="stColumn"] div.stButton > button { background: #2E2E2E!important; color: #F5D98B!important; border: 1.8px solid #D4AF5A!important; }
div[data-testid="stColumn"] div.stButton > button p { color: #F5D98B!important; }
div[data-testid="stContainer"] { background: #2E2E2E!important; border: 1.8px solid #D4AF5A!important; border-radius:12px!important; }
div[data-testid="stVerticalBlockBorderWrapper"] { background: #2E2E2E!important; border: 1.8px solid #D4AF5A!important; border-radius:12px!important; }
.kurti-box { background: #2E2E2E!important; border: 2.5px solid #D4AF5A!important; box-shadow: 0 0 14px rgba(212,175,90,0.35)!important; }
.kurti-box svg text { fill: #F5D98B!important; }
[data-testid="stTabs"] button, [data-baseweb="tab-list"] button { color: #F5D98B!important; }
div[data-baseweb="tab-list"] { background: #0F0E0B!important; border-bottom: 1.5px solid #D4AF5A!important; }
.stApp h2, .stApp h3, .stApp h4, .stApp h5, .stApp [data-testid="stMarkdownContainer"] p, .stApp [data-testid="stMarkdownContainer"] strong, .stApp [data-testid="stMarkdownContainer"] b { color: #F5D98B!important; }
.dress-card { background: #1E1E1E!important; border: 1px solid #D4AF5A!important; border-top: 2px solid #D4AF5A!important; }
.dress-card b, .dress-card p, .dress-card span { color: #F5D98B!important; }
.orange-box,.pink-box,.yellow-box,.purple-box { background: #15120D!important; border: 1.5px solid #D4AF5A!important; color: #F5D98B!important; }
.wishlist-logo-btn { background: #2E2E2E!important; border: 1.8px solid #D4AF5A!important; color: #F5D98B!important; box-shadow: 0 0 12px rgba(212,175,90,0.35), 0 2px 8px rgba(0,0,0,0.4)!important; }
.wishlist-logo-btn img { background: white; border-radius: 4px; padding: 2px; }
.poster-box { background: #2E2E2E!important; border: 1.8px solid #D4AF5A!important; box-shadow: 0 0 20px rgba(212,175,90,0.25)!important; }
.poster-title { color: #FFD700!important; }
.poster-subtitle { color: #F5D98B!important; }
.poster-item { background: #2E2E2E!important; border: 1.8px solid #D4AF5A!important; color: #F5D98B!important; }
.poster-item b, .poster-item strong, .poster-item div, .poster-item span, .poster-item p, .poster-item small { color: #F5D98B!important; }
.poster-item div { background: #2E2E2E!important; background-image: none!important; border-color: #D4AF5A!important; color: #F5D98B!important; }
.poster-item div[style*="background:#FFFEF9"], .poster-item div[style*="background:#FFF3E0"], .poster-item div[style*="background:#FFF8E1"], .poster-item div[style*="background: linear-gradient"] { background: #2E2E2E!important; background-image: none!important; border: 1px solid #D4AF5A!important; color: #F5D98B!important; }
.poster-item div[style*="border-left:4px solid #FFD700"] { background: #3A3A3A!important; border-left: 4px solid #FFD700!important; }
.poster-img-small img { background: #2E2E2E!important; border: 1.5px solid #D4AF5A!important; }
.beige-heart { color: #FFD700!important; }
.stApp h1 { color: #D4AF5A!important; font-family: 'Nautilus Pompilius' !important; }
[data-testid="stSidebar"] div[data-baseweb="select"] > div > div:last-child,
div[data-testid="stSelectbox"] div[data-baseweb="select"] > div > div:last-child,
div[data-baseweb="select"] > div > div:last-child {
  background: linear-gradient(135deg, #D4AF5A 0%, #FFD700 100%)!important;
  background-color: #FFD700!important;
  border-left: 3px solid #FFD700!important;
  border-radius: 0 12px 12px 0!important;
  min-width: 56px!important; width: 56px!important;
  display: flex!important; align-items: center!important; justify-content: center!important;
  box-shadow: 0 0 18px rgba(255,215,0,0.75), inset 0 0 8px rgba(255,255,255,0.3)!important;
}
[data-testid="stSidebar"] div[data-baseweb="select"] > div > div:last-child svg,
div[data-testid="stSelectbox"] div[data-baseweb="select"] > div > div:last-child svg,
div[data-baseweb="select"] > div > div:last-child svg {
  fill: #000000!important; stroke: #000000!important; width: 26px!important; height: 26px!important; color: #000!important;
}
"""
if is_dark: final_css = "<style>\n" + light_base_css + "\n" + HERO_BANNER_CSS + "\n" + dark_override_css + "\n</style>"
else: final_css = "<style>\n" + light_base_css + "\n" + HERO_BANNER_CSS + "\n</style>"
st.markdown(final_css, unsafe_allow_html=True)
if 'wishlist' not in st.session_state: st.session_state.wishlist = []
if 'sel_body' not in st.session_state: st.session_state.sel_body = "Pear"
if 'sel_skin' not in st.session_state: st.session_state.sel_skin = "Wheatish"
if 'sel_under' not in st.session_state: st.session_state.sel_under = "Warm"
if 'complete_look' not in st.session_state: st.session_state.complete_look = {"dress": None, "jewellery": None, "footwear": None, "color": None, "dress_img": None, "jewellery_img": None, "footwear_img": None}
if 'show_poster' not in st.session_state: st.session_state.show_poster = False
WOMEN_JEWEL_15 = ["WJ01 - Gold Layered Chain with Evil Eye Pendant - Trending","WJ02 - Chunky Gold Hoops + Pearl Drop Earrings Set","WJ03 - Antique Gold Jhumka with Green Stones - Statement","WJ04 - Diamond Look Choker + Maang Tikka Set","WJ05 - Baroque Pearl Necklace + Studs - Celebrity Style","WJ06 - Oxidized Silver Afghani Choker with Mirror Work","WJ07 - Gold Dainty Mangalsutra Bracelet + Chain Stack","WJ08 - Kundan Polki Statement Studs - Wedding Special","WJ09 - Gold Plated Chunky Bangles + Bangle Stack - Festive","WJ10 - Long Layered Coin Necklace + Shell Earrings - Boho","WJ11 - Rose Gold Minimalist Chain + Heart Pendant - NEW","WJ12 - Silver Oxidized Anklet + Toe Ring Set - NEW","WJ13 - Diamond Studded Nose Pin + Earchain - NEW TREND","WJ14 - Temple Gold Long Haram Necklace - NEW","WJ15 - Pearl Choker with Green Kundan Pendant - NEW VIRAL"]
MEN_JEWEL_15 = ["MJ01 - Brown Leather Watch Men","MJ02 - Black Leather Watch","MJ03 - Gold Chain Men","MJ04 - Silver Bracelet Men","MJ05 - Leather Bracelet Brown","MJ06 - Black Sunglasses Men","MJ07 - Brown Sunglasses","MJ08 - Leather Wallet + Belt Combo","MJ09 - Brooch for Sherwani","MJ10 - Beaded Bracelet Men","MJ11 - Silver Chain with Lion Pendant - NEW","MJ12 - Black Metal Smartwatch + Leather Strap - NEW","MJ13 - Gold Stud Earring for Men - NEW TREND","MJ14 - Sunglasses Chain + Leather Lanyard - NEW","MJ15 - Tie + Pocket Square + Cufflink Set - Formal NEW"]
WOMEN_FOOT_15 = ["WF01 - Brown Leather H-Sandal (European style)","WF02 - Beige Straw Mojari","WF03 - White Sneakers Women","WF04 - Black Heels","WF05 - Brown Kolhapuri Chappal","WF06 - Beige Block Heels","WF07 - White Juttis","WF08 - Tan Leather Flats","WF09 - Black Leather Loafers Women","WF10 - Gold Embroidered Mojari","WF11 - White Strappy Heels with Bow - NEW PARTY","WF12 - Black Ankle Boots - NEW WESTERN","WF13 - Transparent Heels with Pearl Work - NEW VIRAL","WF14 - Pastel Pink Sneakers with Glitter - NEW","WF15 - Silver Kolhapuri Wedges - NEW FUSION"]
MEN_FOOT_15 = ["MF01 - Brown Leather Loafer Men","MF02 - Black Formal Shoes","MF03 - Beige Mojari Men","MF04 - Brown Kolhapuri Chappal Men","MF05 - White Sneakers Men","MF06 - Black Leather Sandal","MF07 - Tan Suede Loafers","MF08 - Brown Formal Brogue Shoes","MF09 - Black Mojari with Embroidery","MF10 - White Kolhapuri Chappal","MF11 - Brown Chelsea Boots - NEW TREND","MF12 - Black Slides + Socks Style - NEW CASUAL","MF13 - White Leather High-Top Sneakers - NEW","MF14 - Tan Leather Kolhapuri with Gold Zari - NEW","MF15 - Black Formal Double Monk Shoes - NEW FORMAL"]
FINAL_MAPPING_DATA = {
"dress": {
"WhatsApp Image 2026-10-05 at 4.21.41 PM (1).jpeg": "WI01 - Navy Blue Drape Skirt + Multi Corset",
"WhatsApp Image 2026-10-05 at 4.21.41 PM.jpeg": "WI02 - Orange Jacket + Tasky Blue Lehenga",
"WhatsApp Image 2026-10-05 at 4.21.40 PM (2).jpeg": "WI03 - Magenta Brocade Co-ord + Palazzo",
"WhatsApp Image 2026-10-05 at 4.21.40 PM (1).jpeg": "WI04 - Beige Drape + Gold Sequin Off Shoulder",
"WhatsApp Image 2026-10-05 at 4.21.40 PM.jpeg": "WI05 - Blue Corset with Dhoti Drape Saree",
"WhatsApp Image 2026-10-05 at 4.21.39 PM (2).jpeg": "WI06 - Bright Orange Dhoti Corset",
"WhatsApp Image 2026-10-05 at 4.21.39 PM (1).jpeg": "WI07 - Beige Ruffle Organza Saree Gown",
"WhatsApp Image 2026-10-05 at 4.21.39 PM.jpeg": "WI08 - Blush Pink Draped Embroidered Jacket",
"WhatsApp Image 2026-10-05 at 4.21.38 PM (1).jpeg": "WI09 - Rust Orange Corset + Ombre Palazzo",
"WhatsApp Image 2026-10-05 at 4.21.38 PM.jpeg": "WI10 - Olive Green Long Jacket + Purple Crop",
"WhatsApp Image 2026-10-05 at 4.21.37 PM (2).jpeg": "WI11 - Dusty Pink Saree Jumpsuit",
"WhatsApp Image 2026-10-05 at 4.21.37 PM (1).jpeg": "WI12 - Dusty Blue Halter Cape + Palazzo",
"WhatsApp Image 2026-10-05 at 4.21.36 PM (2).jpeg": "WI13 - Sage Green Tissue Saree Drape",
"WhatsApp Image 2026-10-05 at 4.21.37 PM.jpeg": "WI14 - Lime Yellow Drape Skirt + Cape",
"WhatsApp Image 2026-10-05 at 4.21.36 PM (1).jpeg": "WI15 - Ivory White Cape Gown + Sharara",
"WhatsApp Image 2026-10-05 at 4.21.36 PM.jpeg": "WI16 - Off-White Embroidered Peplum + Palazzo",
"WhatsApp Image 2026-10-05 at 4.21.35 PM (2).jpeg": "WI17 - Beige Corset + Palazzo",
"WhatsApp Image 2026-10-05 at 4.21.35 PM (1).jpeg": "WI18 - Pink Printed One Shoulder + Palazzo",
"WhatsApp Image 2026-10-05 at 4.21.35 PM.jpeg": "WI19 - White-Green Ombre Sequin Palazzo",
"WhatsApp Image 2026-10-05 at 4.21.34 PM.jpeg": "WI20 - Beige Mirror Work Kurta",
"WhatsApp Image 2026-10-05 at 4.23.50 PM.jpeg": "WT01 - Red Banarasi Silk Saree with Gold Zari",
"WhatsApp Image 2026-10-05 at 4.23.49 PM (1).jpeg": "WT02 - GREEN PAITHANI NAVARI SAREE - Nauvari Kasta with Gold Border & Peacock Pallu",
"WhatsApp Image 2026-10-05 at 4.23.49 PM.jpeg": "WT03 - Royal Blue Silk Saree with Gold Pallu",
"WhatsApp Image 2026-10-05 at 4.23.48 PM (2).jpeg": "WT04 - Green Kanjivaram Saree",
"WhatsApp Image 2026-10-05 at 4.23.48 PM (1).jpeg": "WT05 - Pink Bandhani Saree",
"WhatsApp Image 2026-10-05 at 4.23.48 PM.jpeg": "WT06 - White Chikankari Saree",
"WhatsApp Image 2026-10-05 at 4.23.47 PM (2).jpeg": "WT07 - RED GUNGROO SAREE - Red Net Saree with White Gungroo + Pearl Latkan Border",
"WhatsApp Image 2026-10-05 at 4.23.47 PM (1).jpeg": "WT08 - Lavender Embroidered Lehenga with Dupatta",
"WhatsApp Image 2026-10-05 at 4.23.47 PM.jpeg": "WT09 - Red Bridal Lehenga Gold Work",
"WhatsApp Image 2026-10-05 at 4.23.46 PM (1).jpeg": "WT10 - Peach Pastel Lehenga",
"WhatsApp Image 2026-10-05 at 4.23.46 PM.jpeg": "WT11 - Mint Green Lehenga",
"WhatsApp Image 2026-10-05 at 4.23.45 PM (2).jpeg": "WT12 - Black Velvet Lehenga",
"WhatsApp Image 2026-10-05 at 4.23.45 PM (1).jpeg": "WT13 - Cream Anarkali Suit Gold Embroidery",
"WhatsApp Image 2026-10-05 at 4.23.45 PM.jpeg": "WT14 - Navy Blue Anarkali Suit",
"WhatsApp Image 2026-10-05 at 4.23.44 PM.jpeg": "WT15 - Mustard Yellow Anarkali",
"WhatsApp Image 2026-10-05 at 4.23.42 PM (2).jpeg": "WT16 - Rani Pink Sharara Set",
"WhatsApp Image 2026-10-05 at 4.23.42 PM (1).jpeg": "WT17 - Ivory White Sharara with Gota Work",
"WhatsApp Image 2026-10-05 at 4.23.42 PM.jpeg": "WT18 - Red Salwar Kameez Punjabi Style",
"WhatsApp Image 2026-10-05 at 4.23.41 PM.jpeg": "WT19 - Bottle Green Anarkali with Dupatta",
"WhatsApp Image 2026-10-05 at 4.23.34 PM.jpeg": "WT20 - Beige Net Saree with Sequins",
"WhatsApp Image 2026-10-05 at 4.24.51 PM.jpeg": "WW01 - Grey Glitter Bodycon Dress with Slit - Birthday Party Viral",
"WhatsApp Image 2026-10-05 at 4.24.50 PM (1).jpeg": "WW02 - Pink Glitter Bodycon Dress with Sweetheart Neck - Barbie Trend",
"WhatsApp Image 2026-10-05 at 4.24.50 PM.jpeg": "WW03 - Black Bodycon Dress - Classic Party Wear - Bodycon Fit",
"WhatsApp Image 2026-10-05 at 4.24.49 PM (2).jpeg": "WW04 - Brown Bodycon Dress with Cowl Neck - Old Money Style",
"WhatsApp Image 2026-10-05 at 4.24.49 PM (1).jpeg": "WW05 - Red Bodycon Dress with Back Slit - Valentine Special",
"WhatsApp Image 2026-10-05 at 4.24.49 PM.jpeg": "WW06 - Tan Top with Denim Shorts + Overshirt - Summer Y2K Style",
"WhatsApp Image 2026-10-05 at 4.24.48 PM (1).jpeg": "WW07 - White Crop Top with Denim Mini Skirt - Gen-Z Viral",
"WhatsApp Image 2026-10-05 at 4.24.48 PM.jpeg": "WW08 - Denim Shorts with White Tank Top + Shirt Layer - Layered Chic",
"WhatsApp Image 2026-10-05 at 4.24.47 PM (2).jpeg": "WW09 - White Crop Top + Wide Leg Blue Jeans - Clean Girl Aesthetic",
"WhatsApp Image 2026-10-05 at 4.24.47 PM (1).jpeg": "WW10 - Black Crop Top with Denim Long Skirt + Slit - Street Style",
"WhatsApp Image 2026-10-05 at 4.24.47 PM.jpeg": "WW11 - Beige Tube Top + High Waist Cargo Pants - Model Off Duty",
"WhatsApp Image 2026-10-05 at 4.24.46 PM (1).jpeg": "WW12 - White Linen Co-ord Set - Crop Shirt + Wide Pants - Pinterest Viral",
"WhatsApp Image 2026-10-05 at 4.24.46 PM.jpeg": "WW13 - Black Leather Mini Skirt + White Graphic Crop Top - Hot Girl",
"WhatsApp Image 2026-10-05 at 4.24.45 PM (2).jpeg": "WW14 - Brown Ribbed Tank + Beige Wide Leg Jeans - Aesthetic",
"WhatsApp Image 2026-10-05 at 4.24.45 PM (1).jpeg": "WW15 - White Shirt Dress with Tan Belt - Office Chic",
"WhatsApp Image 2026-10-05 at 4.24.45 PM.jpeg": "WW16 - Pink Oversized Shirt + Denim Shorts - Korean Style",
"WhatsApp Image 2026-10-05 at 4.24.44 PM (1).jpeg": "WW17 - Black Slip Dress + White Shirt Layer - Coquette Trend",
"WhatsApp Image 2026-10-05 at 4.24.44 PM.jpeg": "WW18 - Denim Bustier Top + High Waist Mom Jeans - Y2K Comeback",
"WhatsApp Image 2026-10-05 at 4.24.43 PM (1).jpeg": "WW19 - Off-Shoulder Ruffle Top + White Wide Leg Pants - Soft Girl",
"WhatsApp Image 2026-10-05 at 4.24.43 PM.jpeg": "WW20 - Black Cargo Pants + White Corset + Chunky Sneakers - Trending",
"WhatsApp Image 2026-10-05 at 4.27.11 PM (1).jpeg": "MT01 - Cream Kurta Pajama Simple",
"WhatsApp Image 2026-10-05 at 4.27.11 PM.jpeg": "MT02 - White Kurta Pajama Chikankari",
"WhatsApp Image 2026-10-05 at 4.27.10 PM (1).jpeg": "MT03 - Black Kurta Pajama",
"WhatsApp Image 2026-10-05 at 4.27.10 PM.jpeg": "MT04 - Navy Blue Kurta Pajama",
"WhatsApp Image 2026-10-05 at 4.27.09 PM (1).jpeg": "MT05 - Maroon Kurta Pajama",
"WhatsApp Image 2026-10-05 at 4.27.09 PM.jpeg": "MT06 - Mustard Yellow Kurta Pajama",
"WhatsApp Image 2026-10-05 at 4.27.08 PM (1).jpeg": "MT07 - Olive Green Kurta Pajama",
"WhatsApp Image 2026-10-05 at 4.27.08 PM.jpeg": "MT08 - Red Kurta with White Pajama",
"WhatsApp Image 2026-10-05 at 4.27.07 PM (1).jpeg": "MT09 - Beige Sherwani with Churidar",
"WhatsApp Image 2026-10-05 at 4.27.07 PM.jpeg": "MT10 - Black Sherwani Gold Buttons",
"WhatsApp Image 2026-10-05 at 4.27.06 PM.jpeg": "MT11 - Cream Bandhgala Suit",
"WhatsApp Image 2026-10-05 at 4.27.05 PM (1).jpeg": "MT12 - Navy Blue Bandhgala",
"WhatsApp Image 2026-10-05 at 4.27.05 PM.jpeg": "MT13 - Maroon Velvet Sherwani",
"WhatsApp Image 2026-10-05 at 4.27.04 PM (1).jpeg": "MT14 - White Kurta + Dhoti",
"WhatsApp Image 2026-10-05 at 4.27.04 PM.jpeg": "MT15 - Red Kurta + White Dhoti",
"WhatsApp Image 2026-10-05 at 4.27.03 PM.jpeg": "MT16 - Black Kurta + White Pajama Festival",
"WhatsApp Image 2026-10-05 at 4.27.02 PM (1).jpeg": "MT17 - Green Pathani Suit",
"WhatsApp Image 2026-10-05 at 4.27.02 PM.jpeg": "MT18 - Grey Kurta Pajama Formal",
"WhatsApp Image 2026-10-05 at 4.27.01 PM.jpeg": "MT19 - Light Blue Kurta Pajama",
"WhatsApp Image 2026-10-05 at 4.27.00 PM.jpeg": "MT20 - Brown Kurta Pajama",
"WhatsApp Image 2026-10-05 at 4.26.25 PM.jpeg": "MI01 - Navy Blue Jodhpuri Bandhgala Suit",
"WhatsApp Image 2026-10-05 at 4.26.26 PM.jpeg": "MI02 - Black Formal Blazer Suit",
"WhatsApp Image 2026-10-05 at 4.26.24 PM (1).jpeg": "MI03 - Cream Jodhpuri Suit",
"WhatsApp Image 2026-10-05 at 4.26.24 PM.jpeg": "MI04 - Charcoal Grey Bandhgala Suit",
"WhatsApp Image 2026-10-05 at 4.26.23 PM (1).jpeg": "MI05 - Olive Green Bandhgala Blazer Suit",
"WhatsApp Image 2026-10-05 at 4.26.23 PM.jpeg": "MI06 - Beige Linen Formal Suit",
"WhatsApp Image 2026-10-05 at 4.26.22 PM (2).jpeg": "MI07 - Maroon Velvet Bandhgala Suit",
"WhatsApp Image 2026-10-05 at 4.26.22 PM (1).jpeg": "MI08 - White Bandhgala Suit with Gold Buttons",
"WhatsApp Image 2026-10-05 at 4.26.22 PM.jpeg": "MI09 - Teal Blue Indo-Western Suit",
"WhatsApp Image 2026-10-05 at 4.26.21 PM (1).jpeg": "MI10 - Brown Tweed Bandhgala Suit",
"WhatsApp Image 2026-10-05 at 4.26.21 PM.jpeg": "MI11 - Wine Red Velvet Blazer Suit",
"WhatsApp Image 2026-10-05 at 4.26.20 PM (2).jpeg": "MI12 - Off-White Jodhpuri Suit with Pocket Square",
"WhatsApp Image 2026-10-05 at 4.26.20 PM (1).jpeg": "MI13 - Forest Green Bandhgala Suit",
"WhatsApp Image 2026-10-05 at 4.26.20 PM.jpeg": "MI14 - Grey Double-Breasted Bandhgala Suit",
"WhatsApp Image 2026-10-05 at 4.26.19 PM (1).jpeg": "MI15 - Midnight Blue Tuxedo Bandhgala Suit",
"WhatsApp Image 2026-10-05 at 4.26.19 PM.jpeg": "MI16 - Sage Green Linen Bandhgala Suit",
"WhatsApp Image 2026-10-05 at 4.26.18 PM (2).jpeg": "MI17 - Ivory White Indo-Western Suit",
"WhatsApp Image 2026-10-05 at 4.26.18 PM (1).jpeg": "MI18 - Tan Brown Formal Suit",
"WhatsApp Image 2026-10-05 at 4.26.18 PM.jpeg": "MI19 - Burgundy Blazer Suit",
"WhatsApp Image 2026-10-05 at 4.26.17 PM.jpeg": "MI20 - Light Grey Formal Bandhgala Suit",
"WhatsApp Image 2026-10-05 at 4.25.50 PM.jpeg": "MW01 - Black Linen Shirt + Wide Pants Men",
"WhatsApp Image 2026-10-05 at 4.25.49 PM (2).jpeg": "MW02 - White Linen Shirt + Beige Pants",
"WhatsApp Image 2026-10-05 at 4.25.49 PM (1).jpeg": "MW03 - Beige Co-ord Set Men",
"WhatsApp Image 2026-10-05 at 4.25.49 PM.jpeg": "MW04 - Black Co-ord Set Men",
"WhatsApp Image 2026-10-05 at 4.25.48 PM (1).jpeg": "MW05 - White T-shirt + Blue Jeans Men",
"WhatsApp Image 2026-10-05 at 4.25.48 PM.jpeg": "MW06 - Black Shirt + Black Trousers",
"WhatsApp Image 2026-10-05 at 4.25.47 PM (2).jpeg": "MW07 - Blue Denim Shirt + Black Jeans",
"WhatsApp Image 2026-10-05 at 4.25.47 PM (1).jpeg": "MW08 - White Formal Shirt + Grey Pants",
"WhatsApp Image 2026-10-05 at 4.25.47 PM.jpeg": "MW09 - Brown Shirt + White Pants",
"WhatsApp Image 2026-10-05 at 4.25.46 PM (1).jpeg": "MW10 - Striped Shirt + Blue Jeans",
"WhatsApp Image 2026-10-05 at 4.25.46 PM.jpeg": "MW11 - Black Blazer + Pant Formal",
"WhatsApp Image 2026-10-05 at 4.25.45 PM (1).jpeg": "MW12 - Grey Suit Set Men",
"WhatsApp Image 2026-10-05 at 4.25.44 PM (1).jpeg": "MW14 - White Polo + Beige Chinos",
"WhatsApp Image 2026-10-05 at 4.25.45 PM.jpeg": "MW13 - Oversized Shirt + Cargo Pants",
"WhatsApp Image 2026-10-05 at 4.25.44 PM.jpeg": "MW15 - Black Tank + White Pants Beach",
"WhatsApp Image 2026-10-05 at 4.25.43 PM (1).jpeg": "MW16 - Linen Shorts + Shirt Set",
"WhatsApp Image 2026-10-05 at 4.25.43 PM.jpeg": "MW17 - White Kurta Shirt + Jeans",
"WhatsApp Image 2026-10-05 at 4.25.42 PM (1).jpeg": "MW18 - Brown Jacket + Jeans",
"WhatsApp Image 2026-10-05 at 4.25.42 PM.jpeg": "MW19 - Grey Hoodie + Black Joggers",
"WhatsApp Image 2026-10-05 at 4.25.41 PM.jpeg": "MW20 - Formal White Shirt + Black Formal Pant"
},
"jewellery": {
"WhatsApp Image 2026-10-05 at 4.33.09 PM (1).jpeg": "MJ01 - Brown Leather Watch Men",
"WhatsApp Image 2026-10-05 at 4.33.09 PM.jpeg": "MJ02 - Black Leather Watch",
"WhatsApp Image 2026-10-05 at 4.33.08 PM (1).jpeg": "MJ03 - Gold Chain Men",
"WhatsApp Image 2026-10-05 at 4.33.08 PM.jpeg": "MJ04 - Silver Bracelet Men",
"WhatsApp Image 2026-10-05 at 4.33.07 PM (1).jpeg": "MJ05 - Leather Bracelet Brown",
"WhatsApp Image 2026-10-05 at 4.33.07 PM.jpeg": "MJ06 - Black Sunglasses Men",
"WhatsApp Image 2026-10-05 at 4.33.06 PM (2).jpeg": "MJ07 - Brown Sunglasses",
"WhatsApp Image 2026-10-05 at 4.33.06 PM (1).jpeg": "MJ08 - Leather Wallet + Belt Combo",
"WhatsApp Image 2026-10-05 at 4.33.06 PM.jpeg": "MJ09 - Brooch for Sherwani",
"WhatsApp Image 2026-10-05 at 4.33.05 PM (1).jpeg": "MJ10 - Beaded Bracelet Men",
"WhatsApp Image 2026-10-05 at 4.33.05 PM.jpeg": "MJ11 - Silver Chain with Lion Pendant - NEW",
"WhatsApp Image 2026-10-05 at 4.33.04 PM (1).jpeg": "MJ12 - Black Metal Smartwatch + Leather Strap - NEW",
"WhatsApp Image 2026-10-05 at 4.33.04 PM.jpeg": "MJ13 - Gold Stud Earring for Men - NEW TREND",
"WhatsApp Image 2026-10-05 at 4.33.03 PM (1).jpeg": "MJ14 - Sunglasses Chain + Leather Lanyard - NEW",
"WhatsApp Image 2026-10-05 at 4.33.03 PM.jpeg": "MJ15 - Tie + Pocket Square + Cufflink Set - Formal NEW",
"WhatsApp Image 2026-10-05 at 4.33.30 PM (2).jpeg": "WJ01 - Gold Layered Chain with Evil Eye Pendant - Trending",
"WhatsApp Image 2026-10-05 at 4.33.30 PM (1).jpeg": "WJ02 - Chunky Gold Hoops + Pearl Drop Earrings Set",
"WhatsApp Image 2026-10-05 at 4.33.30 PM.jpeg": "WJ03 - Antique Gold Jhumka with Green Stones - Statement",
"WhatsApp Image 2026-10-05 at 4.33.29 PM (3).jpeg": "WJ04 - Diamond Look Choker + Maang Tikka Set",
"WhatsApp Image 2026-10-05 at 4.33.29 PM (2).jpeg": "WJ05 - Baroque Pearl Necklace + Studs - Celebrity Style",
"WhatsApp Image 2026-10-05 at 4.33.29 PM (1).jpeg": "WJ06 - Oxidized Silver Afghani Choker with Mirror Work",
"WhatsApp Image 2026-10-05 at 4.33.29 PM.jpeg": "WJ07 - Gold Dainty Mangalsutra Bracelet + Chain Stack",
"WhatsApp Image 2026-10-05 at 4.33.28 PM (2).jpeg": "WJ08 - Kundan Polki Statement Studs - Wedding Special",
"WhatsApp Image 2026-10-05 at 4.33.28 PM (1).jpeg": "WJ09 - Gold Plated Chunky Bangles + Bangle Stack - Festive",
"WhatsApp Image 2026-10-05 at 4.33.28 PM.jpeg": "WJ10 - Long Layered Coin Necklace + Shell Earrings - Boho",
"WhatsApp Image 2026-10-05 at 4.33.27 PM (2).jpeg": "WJ11 - Rose Gold Minimalist Chain + Heart Pendant - NEW",
"WhatsApp Image 2026-10-05 at 4.33.27 PM (1).jpeg": "WJ12 - Silver Oxidized Anklet + Toe Ring Set - NEW",
"WhatsApp Image 2026-10-05 at 4.33.27 PM.jpeg": "WJ13 - Diamond Studded Nose Pin + Earchain - NEW TREND",
"WhatsApp Image 2026-10-05 at 4.33.26 PM (1).jpeg": "WJ14 - Temple Gold Long Haram Necklace - NEW",
"WhatsApp Image 2026-10-05 at 4.33.26 PM.jpeg": "WJ15 - Pearl Choker with Green Kundan Pendant - NEW VIRAL"
},
"footwear": {
"WhatsApp Image 2026-10-05 at 4.31.12 PM (1).jpeg": "MF01 - Brown Leather Loafer Men",
"WhatsApp Image 2026-10-05 at 4.31.12 PM.jpeg": "MF02 - Black Formal Shoes",
"WhatsApp Image 2026-10-05 at 4.31.11 PM (1).jpeg": "MF03 - Beige Mojari Men",
"WhatsApp Image 2026-10-05 at 4.31.11 PM.jpeg": "MF04 - Brown Kolhapuri Chappal Men",
"WhatsApp Image 2026-10-05 at 4.31.10 PM (2).jpeg": "MF05 - White Sneakers Men",
"WhatsApp Image 2026-10-05 at 4.31.10 PM (1).jpeg": "MF06 - Black Leather Sandal",
"WhatsApp Image 2026-10-05 at 4.31.10 PM.jpeg": "MF07 - Tan Suede Loafers",
"WhatsApp Image 2026-10-05 at 4.31.09 PM (2).jpeg": "MF08 - Brown Formal Brogue Shoes",
"WhatsApp Image 2026-10-05 at 4.31.09 PM (1).jpeg": "MF09 - Black Mojari with Embroidery",
"WhatsApp Image 2026-10-05 at 4.31.09 PM.jpeg": "MF10 - White Kolhapuri Chappal",
"WhatsApp Image 2026-10-05 at 4.31.08 PM (2).jpeg": "MF11 - Brown Chelsea Boots - NEW TREND",
"WhatsApp Image 2026-10-05 at 4.31.08 PM (1).jpeg": "MF12 - Black Slides + Socks Style - NEW CASUAL",
"WhatsApp Image 2026-10-05 at 4.31.08 PM.jpeg": "MF13 - White Leather High-Top Sneakers - NEW",
"WhatsApp Image 2026-10-05 at 4.31.07 PM (1).jpeg": "MF14 - Tan Leather Kolhapuri with Gold Zari - NEW",
"WhatsApp Image 2026-10-05 at 4.31.07 PM.jpeg": "MF15 - Black Formal Double Monk Shoes - NEW FORMAL",
"WhatsApp Image 2026-10-05 at 4.32.01 PM (1).jpeg": "WF01 - Brown Leather H-Sandal (European style)",
"WhatsApp Image 2026-10-05 at 4.32.01 PM.jpeg": "WF02 - Beige Straw Mojari",
"WhatsApp Image 2026-10-05 at 4.32.00 PM (1).jpeg": "WF03 - White Sneakers Women",
"WhatsApp Image 2026-10-05 at 4.32.00 PM.jpeg": "WF04 - Black Heels",
"WhatsApp Image 2026-10-05 at 4.31.59 PM (2).jpeg": "WF05 - Brown Kolhapuri Chappal",
"WhatsApp Image 2026-10-05 at 4.31.59 PM (1).jpeg": "WF06 - Beige Block Heels",
"WhatsApp Image 2026-10-05 at 4.31.59 PM.jpeg": "WF07 - White Juttis",
"WhatsApp Image 2026-10-05 at 4.31.58 PM (1).jpeg": "WF08 - Tan Leather Flats",
"WhatsApp Image 2026-10-05 at 4.31.58 PM.jpeg": "WF09 - Black Leather Loafers Women",
"WhatsApp Image 2026-10-05 at 4.31.57 PM (2).jpeg": "WF10 - Gold Embroidered Mojari",
"WhatsApp Image 2026-10-05 at 4.31.57 PM (1).jpeg": "WF11 - White Strappy Heels with Bow - NEW PARTY",
"WhatsApp Image 2026-10-05 at 4.31.57 PM.jpeg": "WF12 - Black Ankle Boots - NEW WESTERN",
"WhatsApp Image 2026-10-05 at 4.31.56 PM (1).jpeg": "WF13 - Transparent Heels with Pearl Work - NEW VIRAL",
"WhatsApp Image 2026-10-05 at 4.31.56 PM.jpeg": "WF14 - Pastel Pink Sneakers with Glitter - NEW",
"WhatsApp Image 2026-10-05 at 4.31.55 PM.jpeg": "WF15 - Silver Kolhapuri Wedges - NEW FUSION"
}
}
def build_professional_descriptions():
# ===== PART 1 END =====
# ===== PART 2 START - Part 1 chya pudhe paste kar =====
    descs = {}
    def make_desc(full_name):
        try:
            id_code = full_name.split(" - ")[0].strip() if " - " in full_name else full_name[:4]
            lname = full_name.lower()
            colors = ["rose gold","white","black","beige","navy","maroon","mustard","olive","cream","brown","grey","gray","lavender","peach","mint","yellow","orange","purple","wine","teal","charcoal","gold","silver","tan","red","blue","green","pink","dusty","rust","sage","lime","ivory","royal","bottle","rani","pastel"]
            found_color = next((c.title() for c in colors if c in lname), "Elegant")
            is_jewellery = id_code.startswith("WJ") or id_code.startswith("MJ")
            is_footwear = id_code.startswith("WF") or id_code.startswith("MF")
            if is_jewellery:
                if "watch" in lname:
                    if "brown" in lname: fabric = "Brown Genuine Leather Strap with Rose Gold Case, Quartz Movement"
                    elif "black" in lname: fabric = "Black Genuine Leather Strap with Black Alloy Case, Chronograph"
                    else: fabric = "Black Metal Smartwatch with Digital Display + Leather Strap"
                    design = "Round Dial, Minimalist Markers, Premium Buckle"; emb = "Quartz Movement, Water Resistant, Adjustable Strap"; style_cat = "Men's Luxury Watch" if id_code.startswith("MJ") else "Watch Style"; occ = "Office, Formal Meetings, Daily Wear, Gifting for Him"; styling = f"This {found_color} watch perfect for {occ}. Pair with formal shirts, blazers and leather shoes."; detailed = f"{id_code} - {full_name}. {found_color} premium timepiece in {fabric}."
                elif "sunglasses" in lname and "chain" in lname:
                    fabric = "Gold Plated Metal Chain + Genuine Leather Lanyard"; design = "Sunglasses Holder Chain, Dual Purpose"; emb = "Lobster Hook, Leather Braided Detail"; style_cat = "Men's Sunglasses Accessory - NEW"; occ = "Travel, Beach, Casual Outing, Trending Y2K"; styling = "Use as sunglasses chain or mask chain. Trending unisex accessory."; detailed = f"{id_code} - {full_name}. Trending {found_color} sunglasses chain in {fabric}."
                elif "chain" in lname or "necklace" in lname or "pendant" in lname or "haram" in lname or "choker" in lname:
                    if "rose gold" in lname and "heart" in lname:
                        fabric = "Rose Gold Plated Alloy with Cubic Zirconia Heart Pendant, 18 inch + 2 inch Extender"; design = "Minimalist Dainty Chain with Heart Pendant, Everyday Layering"; emb = "Heart Cut CZ Stone, Lobster Clasp, Anti-Tarnish Coating"; style_cat = "Women's Minimalist Jewellery - NEW"; occ = "Daily Wear, Date Night, Gifting for Her, College"; styling = "Layer with other gold chains or wear solo. Perfect for soft girl, clean girl aesthetic."; detailed = f"{id_code} - {full_name}. Rose Gold minimalist chain with heart pendant - NEW arrival, Instagram viral design."
                    elif "evil eye" in lname:
                        fabric = "Gold Plated Layered Chains (3 Layer) with Evil Eye Enamel Pendant"; design = "Layered Dainty Chains with Blue Evil Eye, Protection Symbol"; emb = "Blue Enamel Evil Eye, Adjustable Length"; style_cat = "Women's Trending Jewellery"; occ = "Casual, Festive, Protection Style, Daily Wear"; styling = "Trending evil eye layered look - wear with western top, dress."; detailed = f"{id_code} - {full_name}. Gold layered chain set with blue evil eye pendant."
                    elif "pearl" in lname and "choker" in lname:
                        fabric = "Freshwater Pearl Strand with Green Kundan Pendant + Gold Plating, 14 inch"; design = "Classic Pearl Choker with Kundan Center Stone, Traditional Clasp"; emb = "Green Kundan Stone, Pearl Beading, Traditional Motif"; style_cat = "Women's Festive Choker - NEW VIRAL"; occ = "Wedding, Festive, Bridal Functions, Sangeet"; styling = "Pairs beautifully with saree, lehenga, anarkali. Viral pearl choker look."; detailed = f"{id_code} - {full_name}. Freshwater pearls with green kundan center, bridal festive special."
                    elif "temple" in lname or "haram" in lname:
                        fabric = "Temple Antique Gold Plated Alloy with Lakshmi Motif, Long Haram 24 inch"; design = "Long Temple Haram Necklace, Traditional South Indian Design"; emb = "Lakshmi Coin Motif, Antique Gold Polish"; style_cat = "Women's Temple Jewellery - NEW"; occ = "Wedding, Temple, Traditional Functions, Paithani Saree"; styling = "Best with Paithani, Kanjivaram saree for traditional Maharashtrian temple look."; detailed = f"{id_code} - {full_name}. Temple antique gold long haram with Lakshmi coin motif."
                    elif "coin" in lname:
                        fabric = "Gold Plated Coins (10 Coins) with Natural Shell Earrings, Boho Layered, 20 inch"; design = "Long Layered Coin Necklace with Shell Drops, Boho Chic, Layered 20 inch"; emb = "Coin Detailing, Natural Shell Work, Boho"; style_cat = "Women's Boho Jewellery"; occ = "Travel, Brunch, Boho Festivals, Western Wear"; styling = "Perfect for boho western looks - pair with crop top, palazzo, skirt."; detailed = f"{id_code} - {full_name}. Gold plated coin layered necklace with natural shell earrings, boho festival style."
                    else:
                        fabric = f"{found_color} Gold Plated Alloy with Premium Stones"; design = f"{found_color} Chain / Necklace with Pendant Design"; emb = "Premium Stone Work, Polished Finish"; style_cat = "Women's Jewellery" if id_code.startswith("WJ") else "Men's Chain"; occ = "Party, Wedding, Daily Wear, Gifting"; styling = f"Suitable for {occ}. Layer or wear solo."; detailed = f"{id_code} - {full_name}. {found_color} premium jewellery in {fabric}."
                elif "jhumka" in lname or "hoops" in lname or "studs" in lname or "nose pin" in lname:
                    if "jhumka" in lname: fabric = "Antique Gold Plated with Green Kundan + White Pearl Drops"; design = "Traditional Jhumka with Green Stones, Statement"; emb = "Green Stones + White Pearls"
                    elif "hoops" in lname: fabric = "Chunky Gold Plated Hoops + Pearl Drops"; design = "Chunky Hoops with Pearl Drop, Trendy 2024"; emb = "Pearl Detailing, Hoop Closure"
                    elif "kundan" in lname: fabric = "Gold Plated Kundan Polki with Red & White Stones"; design = "Statement Studs, Wedding Special"; emb = "Kundan Work, Polki Stones"
                    else: fabric = "Gold Plated Alloy with AD Stones"; design = "Studs / Earrings Design"; emb = "Stone Work"
                    style_cat = "Women's Earrings - " + id_code; occ = "Wedding, Festive, Party"; styling = f"{full_name} for wedding festive party."; detailed = f"{id_code} - {full_name} in {fabric} with {design} and {emb}."
                elif "bangle" in lname or "bracelet" in lname or "anklet" in lname:
                    if "anklet" in lname: fabric = "Silver Oxidized Alloy with Ghungroo + Toe Ring Set"; design = "Oxidized Anklet with Toe Ring, Payal"; emb = "Oxidized Silver Polish, Ghungroo"
                    elif "bangle" in lname: fabric = "Gold Plated Chunky Bangles with Enamel & Stone Work, Set of 4"; design = "Chunky Bangle Stack, Festive"; emb = "Gold Plating, Stone Work"
                    else: fabric = "Genuine Leather / Beaded Bracelet"; design = "Casual Mens Bracelet"; emb = "Braided / Beaded Detail"
                    style_cat = "Bracelet / Anklet - " + id_code; occ = "Casual, Festive, Wedding"; styling = f"{full_name} for casual festive."; detailed = f"{id_code} - {full_name} in {fabric} with {design}."
                else:
                    fabric = f"{found_color} Premium Jewellery Material"; design = f"{full_name} Design"; emb = "Premium Finishing"; style_cat = "Jewellery - " + id_code; occ = "Festive, Party"; styling = f"{full_name} for festive party."; detailed = f"{id_code} - {full_name} premium jewellery with {fabric}."
            elif is_footwear:
                if "jutti" in lname or "mojari" in lname:
                    if "white" in lname: fabric = "White Genuine Leather Upper with Pink Floral Thread Embroidery, Leather Lining + Cushioned Sole"; design = "Traditional Punjabi Jutti with Floral Embroidery, Backless, Cushioned"; emb = "Floral Thread Embroidery, Handcrafted Jutti Work"; style_cat = "Women's Traditional Juttis"; occ = "Wedding, Festive, Mehendi, Haldi"; styling = "Pairs with anarkali, sharara, lehenga, chikankari kurta."; detailed = f"{id_code} - {full_name}. White genuine leather jutti with pink floral embroidery."
                    elif "gold" in lname: fabric = "Gold Zari Embroidered Beige Leather Upper with Sequin Work"; design = "Gold Embroidered Mojari with Zari, Traditional"; emb = "Gold Zari + Sequin Embroidery"; style_cat = "Women's Embroidered Mojari"; occ = "Wedding, Festive, Bridal"; styling = "Best with lehenga, sharara, anarkali."; detailed = f"{id_code} - {full_name}. Beige leather mojari with gold zari + sequin embroidery."
                    else: fabric = f"{found_color} Genuine Leather Upper with Traditional Embroidery"; design = f"{found_color} Mojari / Jutti with Embroidery"; emb = "Traditional Thread Work, Leather Sole"; style_cat = "Mojari"; occ = "Wedding, Festive, Kurta Pajama"; styling = f"Traditional {found_color} mojari for kurta sherwani."; detailed = f"{id_code} - {full_name}. {found_color} mojari handcrafted leather footwear."
                elif "heels" in lname or "sandal" in lname or "wedges" in lname:
                    if "transparent" in lname and "pearl" in lname:
                        fabric = "Transparent PVC Strap with White Pearl Work + Clear Block Heel 3 inch, Cushioned Insole"
                        design = "Transparent Heels with Pearl Embellishment, Viral Party Heels, Square Toe, Clear Heel"
                        emb = "White Pearl Work on Transparent Strap, Cushioned Sole, Clear Heel"
                        style_cat = "Women's Viral Party Heels - NEW VIRAL"
                        occ = "Party, Birthday, Cocktail, Date Night, Instagram Viral, Bridesmaid"
                        styling = "Viral transparent heels - pairs with bodycon dress, gown, party wear, birthday dress."
                        detailed = f"{id_code} - {full_name}. Transparent PVC strap heels with white pearl embellishment, clear block heel 3 inch, viral party heels."
                    elif "strappy" in lname and "bow" in lname: fabric = "White Faux Leather Strappy with Bow Detail + 4 inch Heel"; design = "White Strappy Heels with Front Bow, Party Wear"; emb = "Bow Embellishment, Ankle Strap"; style_cat = "Women's Party Heels - NEW PARTY"; occ = "Party, Birthday, Bridesmaid"; styling = "Cute bow heels - pairs with dress, skirt."; detailed = f"{id_code} - {full_name}. White strappy heels with bow detail, 4 inch stiletto."
                    elif "block" in lname: fabric = "Beige Faux Leather Block Heels with 2.5 inch Heel, Cushioned"; design = "Beige Block Heels, Comfortable Office + Party"; emb = "Block Heel Design, Comfortable Sole"; style_cat = "Women's Block Heels"; occ = "Office, Party, Daily"; styling = "Comfortable block heels for office to party."; detailed = f"{id_code} - {full_name}. Beige block heels with 2.5 inch block heel, cushioned."
                    elif "wedges" in lname: fabric = "Silver Leather Kolhapuri with Wedge Heel 2 inch, Handcrafted"; design = "Silver Kolhapuri Wedges - Fusion Traditional + Western"; emb = "Kolhapuri Braided Work + Wedge"; style_cat = "Women's Fusion Kolhapuri - NEW FUSION"; occ = "Festive, Fusion, Indo-Western"; styling = "Fusion silver wedges - best with indo-western palazzo, kurta."; detailed = f"{id_code} - {full_name}. Silver leather Kolhapuri wedges with wedge heel 2 inch."
                    elif "h-sandal" in lname: fabric = "Brown Genuine Leather H-Sandal with European Cut, Flat"; design = "Brown Leather H-Sandal, European Style, Flat Comfortable"; emb = "H-Shape Leather Strap, Hand-stitched"; style_cat = "Women's Leather H-Sandal"; occ = "Casual, Travel, Daily"; styling = "European H-sandal - pairs with shorts, dress."; detailed = f"{id_code} - {full_name}. Brown leather H-sandal European style."
                    else: fabric = f"{found_color} Faux Leather Heels / Sandals"; design = f"{found_color} Heels / Sandals Design"; emb = "Heel Detailing, Comfortable Sole"; style_cat = "Heels"; occ = "Party, Office"; styling = f"Versatile {found_color} heels for party office."; detailed = f"{id_code} - {full_name}. {found_color} heels in {fabric}."
                elif "sneakers" in lname:
                    if "glitter" in lname: fabric = "Pastel Pink Canvas with Silver Glitter Detail + White Rubber Sole"; design = "Pastel Pink Sneakers with Glitter, Gen-Z Viral"; emb = "Silver Glitter Work, Lace Closure"; style_cat = "Women's Glitter Sneakers - NEW"; occ = "Casual, College, Travel, Instagram"; styling = "Cute glitter sneakers - pairs with jeans, shorts, co-ord."; detailed = f"{id_code} - {full_name}. Pastel pink canvas sneakers with silver glitter detail."
                    else: fabric = f"{found_color} Synthetic Leather with Cushioned Sole"; design = f"{found_color} Sneakers, Clean Girl Aesthetic"; emb = "Laces, Rubber Sole"; style_cat = "Sneakers"; occ = "Casual, College, Travel"; styling = f"Casual {found_color} sneakers for daily."; detailed = f"{id_code} - {full_name}. {found_color} sneakers with cushioned sole."
                elif "loafers" in lname or "flats" in lname:
                    fabric = f"{found_color} Genuine Leather Flats / Loafers with Cushioned Insole"; design = f"{found_color} Flats / Loafers Design"; emb = "Ballet / Penny Design, Cushioned"; style_cat = "Flats / Loafers"; occ = "Office, Daily, Formal"; styling = f"Comfortable {found_color} flats/loafers for office."; detailed = f"{id_code} - {full_name}. {found_color} leather flats/loafers with cushioned insole."
                elif "chappal" in lname or "kolhapuri" in lname:
                    if "gold zari" in lname: fabric = "Tan Leather Kolhapuri with Gold Zari Weaving, Handcrafted - NEW"; design = "Tan Leather Kolhapuri with Gold Zari Border, Traditional"; emb = "Gold Zari Work, Handcrafted"; style_cat = "Men's Kolhapuri with Zari - NEW"; occ = "Wedding, Festive, Dhoti Kurta, Sherwani"; styling = "Gold zari Tan Kolhapuri - perfect for wedding kurta, dhoti."; detailed = f"{id_code} - {full_name}. Tan leather Kolhapuri with gold zari weaving, handcrafted wedding footwear."
                    else: fabric = "Genuine Leather Kolhapuri Chappal with Braided Straps"; design = "Traditional Kolhapuri Chappal, Flat Comfortable"; emb = "Braided Leather Work, Traditional Sole"; style_cat = "Kolhapuri Chappal"; occ = "Festive, Wedding, Kurta Pajama"; styling = f"Traditional {found_color} Kolhapuri chappal for kurta pajama."; detailed = f"{id_code} - {full_name}. {found_color} Kolhapuri chappal handcrafted genuine leather."
                elif "boots" in lname or "chelsea" in lname:
                    fabric = f"{found_color} Suede / Leather Boots with Elastic / Zip"; design = f"{found_color} Boots Design - {id_code}"; emb = "Elastic / Zip Detail, Cushioned"; style_cat = "Boots - " + id_code; occ = "Winter, Party, Western"; styling = f"Winter {found_color} boots for party western."; detailed = f"{id_code} - {full_name}. {found_color} boots with suede/leather."
                else:
                    fabric = "Premium Leather / Faux Leather with Cushioned Sole"; design = f"{found_color} Footwear - {full_name}"; emb = "Comfortable Sole, Premium Stitching"; style_cat = "Footwear - " + id_code; occ = "Casual, Festive"; styling = f"Versatile {found_color} footwear."; detailed = f"{id_code} - {full_name}. {found_color} footwear in {fabric}."
            else:
                if "paithani" in lname or "nauvari" in lname: fabric = "Pure Handloom Silk with Gold Zari Border & Peacock Pallu"; design = "Traditional Nauvari Kasta Draping with Gold Border, Paithani Motifs"; emb = "Gold Zari Weaving, Peacock Pallu, Resham Work"; style_cat = "Women's Traditional - Paithani Nauvari"; occ = "Wedding, Temple, Festive, Traditional Maharashtrian"; styling = f"{found_color} Paithani Nauvari saree - perfect for wedding temple festive."; detailed = f"{id_code} - {full_name}. Pure handloom silk saree with traditional gold zari border and peacock pallu."
                elif "gungroo" in lname: fabric = "Soft Net Fabric with White Gungroo + Pearl Latkan Border"; design = "Red Net Saree with White Gungroo Border, Pallu with Latkan"; emb = "White Gungroo Beads + Pearl Latkan Border"; style_cat = "Women's Traditional - Gungroo Saree"; occ = "Sangeet, Party, Festive, Birthday"; styling = "Trending gungroo saree - best with statement jewellery, transparent heels."; detailed = f"{id_code} - {full_name}. Soft net fabric with unique white gungroo border."
                elif "chikankari" in lname: fabric = "Pure Cotton with Lucknowi Chikankari Embroidery"; design = "White Chikankari Saree with Floral Embroidery"; emb = "Lucknowi Chikankari Hand Embroidery"; style_cat = "Women's Traditional - Chikankari"; occ = "Office, Brunch, Summer Festive"; styling = "Elegant white chikankari saree for office and brunch."; detailed = f"{id_code} - {full_name}. White Chikankari Saree - Lucknowi hand embroidery."
                elif "sharara" in lname: fabric = f"{found_color} Georgette Sharara Set with Gota Work"; design = "Sharara Set with Short Kurti + Wide Palazzo + Dupatta"; emb = "Gota Work, Thread Embroidery"; style_cat = "Women's Sharara Set"; occ = "Wedding, Mehendi, Sangeet, Festive"; styling = f"Trending {found_color} sharara set for mehendi sangeet."; detailed = f"{id_code} - {full_name}. Ivory white sharara set with gota work."
                elif "drape skirt" in lname and "corset" in lname: fabric = "Navy Blue Satin Drape Skirt + Multi Color Embroidered Corset Top"; design = "Drape Skirt with Corset, Indo-Western Fusion"; emb = "Multi Color Embroidery on Corset"; style_cat = "Women's Indo-Western - Drape + Corset"; occ = "Sangeet, Cocktail, Party, Brunch"; styling = "Fusion drape skirt + corset for sangeet cocktail."; detailed = f"{id_code} - {full_name}. Indo-western fusion outfit with drape skirt and embroidered corset."
                elif "off-shoulder" in lname and "ruffle" in lname: fabric = "Off-White Soft Cotton Blend with Ruffle Detailing + White Wide Leg Pants"; design = "Off-Shoulder Ruffle Top with Elastic + White Wide Leg Pants, Soft Girl"; emb = "Ruffle Work on Shoulder, Elastic Gathering"; style_cat = "Women's Western - Soft Girl"; occ = "Brunch, College, Date, Summer Casual"; styling = "Soft girl off-shoulder ruffle top + white wide leg pants - perfect for brunch college date."; detailed = f"{id_code} - {full_name}. Off-white soft cotton ruffle top with elastic off-shoulder + white wide leg pants."
                else:
                    if "blazer" in lname and "black" in lname: fabric = "Black Premium Wool Blend Blazer with Satin Lining, Structured Shoulders, 2 Button"; design = "Black Formal Blazer Suit with Notch Lapel, Formal Indo-Western Blazer Suit"; emb = "Notch Lapel, 2 Button Closure, Satin Lining, Structured Shoulders"; style_cat = "Men's Indo-Western - Black Formal Blazer Suit"; occ = "Wedding, Reception, Formal, Office Party, Interview"; styling = "Black formal blazer suit - perfect for wedding reception, formal office party, interview. Pair with black formal double monk shoes and brooch."; detailed = f"{id_code} - {full_name}. Black premium wool blend formal blazer suit with satin lining, structured shoulders, notch lapel, 2 button closure."
                    elif "olive green" in lname and "bandhgala" in lname: fabric = "Olive Green Premium Linen Blend Bandhgala Blazer Suit with Gold Buttons, Mandarin Collar"; design = "Olive Green Bandhgala Blazer Suit, Jodhpuri with Mandarin Collar, Formal Indo-Western"; emb = "Gold Buttons, Mandarin Collar, Linen Blend, Formal Stitching"; style_cat = "Men's Indo-Western - Olive Green Bandhgala Blazer Suit"; occ = "Wedding, Reception, Festive Formal, Office Party, Diwali"; styling = "Olive green bandhgala blazer suit - perfect for wedding reception, festive formal, office party Diwali. Pair with beige mojari and brooch for royal look."; detailed = f"{id_code} - {full_name}. Olive green premium linen blend bandhgala blazer suit with gold buttons, mandarin collar, formal indo-western."
                    elif "burgundy" in lname and "blazer" in lname: fabric = "Burgundy Premium Velvet Blend Blazer with Satin Lining, Single Button"; design = "Burgundy Blazer Suit, Indo-Western Formal, Notch Lapel"; emb = "Velvet Finish, Satin Lining, Single Button"; style_cat = "Men's Indo-Western - Burgundy Blazer Suit"; occ = "Wedding, Reception, Party, Festive Formal"; styling = "Burgundy blazer suit - perfect for wedding reception, party. Pair with black formal shoes."; detailed = f"{id_code} - {full_name}. Burgundy premium velvet blend blazer suit."
                    else: fabric = f"{found_color} Premium Dress Fabric - {id_code}"; design = f"{full_name} Designer Cut"; emb = "Premium Finishing"; style_cat = "Dress - " + id_code; occ = "Festive, Party, Wedding"; styling = f"{full_name} for festive party wedding."; detailed = f"{id_code} - {full_name}. {found_color} shade in {fabric}. {design} highlighted with {emb}."
            return {"id": id_code, "name": full_name, "color": found_color, "fabric": fabric, "design": design, "embroidery": emb, "style_cat": style_cat, "occasion_detail": occ, "detailed_desc": detailed, "styling": styling}
        except Exception as e:
            return {"id": full_name[:4], "name": full_name, "color": "Elegant", "fabric": f"Premium {full_name} Material", "design": f"{full_name} Designer Cut", "embroidery": "Premium Finishing", "style_cat": "Designer", "occasion_detail": "Festive, Party, Wedding", "detailed_desc": f"{full_name} - premium collection with designer finishing, perfect for festive party wedding as per image.", "styling": f"{full_name} - suitable for festive party wedding."}
    all_names = []
    for v in FINAL_MAPPING_DATA.values(): all_names.extend(list(v.values()))
    all_names.extend(WOMEN_JEWEL_15 + MEN_JEWEL_15 + WOMEN_FOOT_15 + MEN_FOOT_15)
    all_names = list(dict.fromkeys(all_names))
    for full_name in all_names:
        try:
            descs[full_name] = make_desc(full_name)
            if descs[full_name] is None:
                descs[full_name] = {"id": full_name[:4], "name": full_name, "color": "Elegant", "fabric": "Premium Material", "design": full_name, "embroidery": "Premium", "style_cat": "Designer", "occasion_detail": "Festive", "detailed_desc": f"{full_name} premium collection item as per image.", "styling": f"{full_name} for festive."}
        except:
            descs[full_name] = {"id": full_name[:4], "name": full_name, "color": "Elegant", "fabric": "Premium Material", "design": full_name, "embroidery": "Premium Finishing", "style_cat": "Designer", "occasion_detail": "Festive, Party", "detailed_desc": f"{full_name} - premium collection item as per image name.", "styling": f"{full_name} for festive party."}
    return descs
PRODUCT_DETAILS = build_professional_descriptions()
def get_product_details_by_name(full_name):
    if not full_name: return None
    try:
        if full_name in PRODUCT_DETAILS:
            v = PRODUCT_DETAILS[full_name]
            if v and isinstance(v, dict): return v
        code = full_name.split(" - ")[0].strip() if " - " in full_name else full_name[:4]
        for k,v in PRODUCT_DETAILS.items():
            if not v or not isinstance(v, dict): continue
            if v.get("id") == code: return v
        for k,v in PRODUCT_DETAILS.items():
            if not v or not isinstance(v, dict): continue
            if full_name.lower() in k.lower() or k.lower() in full_name.lower(): return v
    except: pass
    return None
def build_clean_maps():
    dress_map = {}; jewel_map = {}; foot_map = {}
    for full_path, name in FINAL_MAPPING_DATA.get("dress", {}).items(): dress_map[os.path.basename(full_path)] = name
    for full_path, name in FINAL_MAPPING_DATA.get("jewellery", {}).items(): jewel_map[os.path.basename(full_path)] = name
    for full_path, name in FINAL_MAPPING_DATA.get("footwear", {}).items(): foot_map[os.path.basename(full_path)] = name
    return dress_map, jewel_map, foot_map
CORRECT_DRESS_MAP, CORRECT_JEWEL_MAP, CORRECT_FOOT_MAP = build_clean_maps()
REVERSE_DRESS_MAP = {v: k for k, v in CORRECT_DRESS_MAP.items()}
REVERSE_JEWEL_MAP = {v: k for k, v in CORRECT_JEWEL_MAP.items()}
REVERSE_FOOT_MAP = {v: k for k, v in CORRECT_FOOT_MAP.items()}
# ===== TIME ORDER - MT/MW SWAP FIX - WI 4.21, WT 4.23, WW 4.24, MW 4.25, MI 4.26, MT 4.27 =====
TIME_ORDER = ["WI","WT","WW","MW","MI","MT"]
def _natural_key(path):
    # dresses1, dresses2... dresses10, dresses120 - number pramane - dresses10 aadhi yenar nahi
    name = os.path.basename(str(path)).lower()
    parts = re.split(r'(\d+)', name)
    out = []
    for p in parts:
        if p.isdigit(): out.append(int(p))
        else: out.append(p)
    return out
def _code_number(full_name):
    try:
        code = str(full_name).split(" - ")[0].strip()
        m = re.match(r'^([A-Z]+)(\d+)$', code)
        if m: return m.group(1), int(m.group(2))
    except: pass
    return "", 999
def is_valid_image(path):
    # FIX - PIL verify kadhla - toch photo reject karat hota, mhanun Photo not found yet hota
    try:
        if not os.path.isfile(path): return False
        if os.path.getsize(path) < 100: return False
        ext = os.path.splitext(path)[1].lower()
        if ext not in [".jpg",".jpeg",".png",".webp"]: return False
        return True
    except: return False
def _all_images_recursive():
    out=[]
    if not os.path.exists(IMAGE_DIR): return out
    for root, dirs, files in os.walk(IMAGE_DIR):
        for f in files:
            p=os.path.join(root,f)
            if is_valid_image(p): out.append(p)
    return sorted(out, key=_natural_key)
def find_image_file_by_basename(basename):
    # FIX - case / space insensitive - WhatsApp nav thoda vegla asla tari sapdel
    if not os.path.exists(IMAGE_DIR): return None
    want = basename.strip().lower()
    for root, dirs, files in os.walk(IMAGE_DIR):
        for f in files:
            if f.strip().lower() == want:
                full=os.path.join(root, f)
                if is_valid_image(full): return full
    # dusra prayatna - navacha shevat cha bhag match - 4.23.48 PM (2).jpeg sarkha
    for root, dirs, files in os.walk(IMAGE_DIR):
        for f in files:
            if basename[-22:].lower() in f.lower() and is_valid_image(os.path.join(root,f)):
                return os.path.join(root,f)
    return None
def _dresses_pool():
    # FIX - fakt dresses folder nahi, saglikade shodhnar - folder chukla tari photo yenar
    pool=[]
    if not os.path.exists(IMAGE_DIR): return pool
    # 1) dresses navachya folder madhle
    for root, dirs, files in os.walk(IMAGE_DIR):
        if "dresses" in os.path.basename(root).lower():
            for f in files:
                p=os.path.join(root,f)
                if is_valid_image(p): pool.append(p)
    if len(pool) >= 100: return sorted(pool, key=_natural_key)
    # 2) dresses1...120 navachya files kuthehi aslya tari
    all_imgs = _all_images_recursive()
    dresses_named = [p for p in all_imgs if "dresses" in os.path.basename(p).lower()]
    if len(dresses_named) >= 100: return sorted(dresses_named, key=_natural_key)
    # 3) dress time 4.21-4.27 che WhatsApp photos - poster / jewel / foot vagalun
    poster_names = {"menstraditional.jpg","mensindowestern.jpg","menswestern.jpg","womenstraditional.jpg","womensindowestern.jpg","womenswestern.jpg"}
    out=[]
    for p in all_imgs:
        parent = os.path.basename(os.path.dirname(p)).lower()
        if parent in poster_names: continue
        if "jewellery" in parent or "jewel" in parent or "footwear" in parent: continue
        base = os.path.basename(p)
        if any(x in base for x in ["4.21.","4.23.","4.24.","4.25.","4.26.","4.27."]):
            out.append(p)
    if len(out) >= 50: return sorted(out, key=_natural_key)
    # 4) shevat cha upay - poster vagalun sagle - kahitari photo tar yenar, blank nahi
    out2=[]
    for p in all_imgs:
        parent = os.path.basename(os.path.dirname(p)).lower()
        if parent in poster_names: continue
        if "jewellery" in parent or "jewel" in parent or "footwear" in parent: continue
        out2.append(p)
    return sorted(out2, key=_natural_key)
def _jewellery_pool():
    pool=[]
    for root, dirs, files in os.walk(IMAGE_DIR):
        if "jewellery" in os.path.basename(root).lower() or "jewel" in os.path.basename(root).lower():
            for f in files:
                p=os.path.join(root,f)
                if is_valid_image(p): pool.append(p)
    if pool: return sorted(pool, key=_natural_key)
    all_imgs = _all_images_recursive()
    return [p for p in all_imgs if "4.33." in os.path.basename(p)]
def _footwear_pool():
    pool=[]
    for root, dirs, files in os.walk(IMAGE_DIR):
        if "footwear" in os.path.basename(root).lower():
            for f in files:
                p=os.path.join(root,f)
                if is_valid_image(p): pool.append(p)
    if pool: return sorted(pool, key=_natural_key)
    all_imgs = _all_images_recursive()
    return [p for p in all_imgs if "4.31." in os.path.basename(p) or "4.32." in os.path.basename(p)]
def _exact_folder(folder_name):
    direct = os.path.join(IMAGE_DIR, folder_name)
    if os.path.isdir(direct): return direct
    if os.path.isfile(direct): return direct
    if os.path.isdir(IMAGE_DIR):
        for entry in os.listdir(IMAGE_DIR):
            if entry == folder_name:
                full = os.path.join(IMAGE_DIR, entry)
                if os.path.isdir(full) or os.path.isfile(full): return full
    for root, dirs, files in os.walk(IMAGE_DIR):
        for d in dirs:
            if d == folder_name:
                return os.path.join(root, d)
        for f in files:
            if f == folder_name:
                return os.path.join(root, f)
    return None
def _files_in_exact_folder(folder_name):
    folder = _exact_folder(folder_name)
    if folder is None: return []
    if os.path.isfile(folder):
        return [folder] if is_valid_image(folder) else []
    out=[]
    for root, dirs, files in os.walk(folder):
        for f in files:
            p=os.path.join(root,f)
            if is_valid_image(p): out.append(p)
    return sorted(out, key=_natural_key)
def get_all_imgs(folder_name):
    return _files_in_exact_folder(folder_name)
POSTER_FOLDER_MAP = {
    ("female","traditional"): "womenstraditional.jpg",
    ("female","indowestern"): "womensindowestern.jpg",
    ("female","western"): "womenswestern.jpg",
    ("male","traditional"): "menstraditional.jpg",
    ("male","indowestern"): "mensindowestern.jpg",
    ("male","western"): "menswestern.jpg",
}
def get_banner(gender, style):
    g = str(gender).lower().strip(); s = str(style).lower().replace("-","").replace(" ","").strip()
    folder = POSTER_FOLDER_MAP.get((g,s))
    if folder:
        imgs = _files_in_exact_folder(folder)
        if imgs: return imgs[0]
        direct = _exact_folder(folder)
        if direct and os.path.isfile(direct) and is_valid_image(direct): return direct
    return None
# ===== EKACH MAP - 120 NAV -> 120 PHOTO - NAV ANUSAR PROPER PLACE =====
def _ordered_dress_names():
    # TIME_ORDER pramane - WI01..WI20, WT01..WT20, WW01..WW20, MW01..MW20, MI01..MI20, MT01..MT20
    by_code = {}
    for full_name in FINAL_MAPPING_DATA.get("dress", {}).values():
        pref, num = _code_number(full_name)
        if pref: by_code[(pref, num)] = full_name
    ordered = []
    for pref in TIME_ORDER:
        for num in range(1, 21):
            if (pref, num) in by_code: ordered.append(by_code[(pref, num)])
    return ordered
def _build_dress_map():
    ordered_names = _ordered_dress_names()
    m = {}
    used = set()
    # Step 1 - exact WhatsApp - saglyat correct
    for name in ordered_names:
        basename = REVERSE_DRESS_MAP.get(name)
        if basename:
            found = find_image_file_by_basename(basename)
            if found and found not in used:
                m[name] = found; used.add(found)
    # Step 2 - rahilelya navansathi pool madhun TIME_ORDER ne - photo parat yenar, blank nahi
    missing = [n for n in ordered_names if n not in m]
    if missing:
        pool = _dresses_pool()
        # pool madhle exact madhye aalele kadhun tak - duplicate photo nako
        pool_free = [p for p in pool if p not in used]
        # Jar pool Free kami asel tar full pool vapra - photo yenar hech mahatvach
        if len(pool_free) < len(missing): pool_free = pool
        for name in missing:
            pref, num = _code_number(name)
            if pref in TIME_ORDER:
                g_idx = TIME_ORDER.index(pref)*20 + (num-1)
                cand = None
                if 0 <= g_idx < len(pool_free): cand = pool_free[g_idx]
                elif pool_free: cand = pool_free[(num-1) % len(pool_free)]
                if cand: m[name] = cand; used.add(cand)
    return m
DRESS_NAME_TO_PHOTO = _build_dress_map()
def _ordered_jewel_names():
    by_code = {}
    for full_name in FINAL_MAPPING_DATA.get("jewellery", {}).values():
        pref, num = _code_number(full_name)
        if pref: by_code[(pref, num)] = full_name
    ordered = []
    for pref in ["MJ","WJ"]:
        for num in range(1, 16):
            if (pref, num) in by_code: ordered.append(by_code[(pref, num)])
    return ordered
def _build_jewel_map():
    ordered_names = _ordered_jewel_names()
    m = {}; used=set()
    for name in ordered_names:
        basename = REVERSE_JEWEL_MAP.get(name)
        if basename:
            found = find_image_file_by_basename(basename)
            if found and found not in used: m[name]=found; used.add(found)
    missing=[n for n in ordered_names if n not in m]
    if missing:
        pool=_jewellery_pool(); pool_free=[p for p in pool if p not in used] or pool
        for name in missing:
            pref,num=_code_number(name)
            order=["MJ","WJ"]
            if pref in order:
                g_idx=order.index(pref)*15+(num-1)
                if 0<=g_idx<len(pool_free): m[name]=pool_free[g_idx]
                elif pool_free: m[name]=pool_free[(num-1)%len(pool_free)]
    return m
JEWEL_NAME_TO_PHOTO = _build_jewel_map()
def _ordered_foot_names():
    by_code = {}
    for full_name in FINAL_MAPPING_DATA.get("footwear", {}).values():
        pref, num = _code_number(full_name)
        if pref: by_code[(pref, num)] = full_name
    ordered=[]
    for pref in ["MF","WF"]:
        for num in range(1,16):
            if (pref,num) in by_code: ordered.append(by_code[(pref,num)])
    return ordered
def _build_foot_map():
    ordered_names=_ordered_foot_names(); m={}; used=set()
    for name in ordered_names:
        basename=REVERSE_FOOT_MAP.get(name)
        if basename:
            found=find_image_file_by_basename(basename)
            if found and found not in used: m[name]=found; used.add(found)
    missing=[n for n in ordered_names if n not in m]
    if missing:
        pool=_footwear_pool(); pool_free=[p for p in pool if p not in used] or pool
        for name in missing:
            pref,num=_code_number(name); order=["MF","WF"]
            if pref in order:
                g_idx=order.index(pref)*15+(num-1)
                if 0<=g_idx<len(pool_free): m[name]=pool_free[g_idx]
                elif pool_free: m[name]=pool_free[(num-1)%len(pool_free)]
    return m
FOOT_NAME_TO_PHOTO = _build_foot_map()
def get_image_by_correct_name(correct_name):
    # FAKT ekach map varun - nav anusar photo
    if correct_name in DRESS_NAME_TO_PHOTO:
        p = DRESS_NAME_TO_PHOTO[correct_name]
        if p and os.path.exists(p): return p
    return None
def get_category_all_images(gender, style):
    g = str(gender).lower().strip(); s = str(style).lower().replace("-","").replace(" ","").strip()
    prefix_map = {("female","indowestern"):"WI",("female","traditional"):"WT",("female","western"):"WW",("male","traditional"):"MT",("male","indowestern"):"MI",("male","western"):"MW"}
    prefix = prefix_map.get((g,s))
    if not prefix: return []
    out=[]
    for name in _ordered_dress_names():
        pref, num = _code_number(name)
        if pref == prefix and name in DRESS_NAME_TO_PHOTO:
            out.append(DRESS_NAME_TO_PHOTO[name])
    return out
def get_correct_name_for_path(img_path):
    if not img_path: return "Not Selected"
    base = os.path.basename(img_path)
    if base in CORRECT_DRESS_MAP: return CORRECT_DRESS_MAP[base]
    if base in CORRECT_JEWEL_MAP: return CORRECT_JEWEL_MAP[base]
    if base in CORRECT_FOOT_MAP: return CORRECT_FOOT_MAP[base]
    return base
def get_correct_jewel_name(img_path):
    if not img_path: return "Not Selected"
    base = os.path.basename(img_path)
    if base in CORRECT_JEWEL_MAP: return CORRECT_JEWEL_MAP[base]
    return base
def get_correct_foot_name(img_path):
    if not img_path: return "Not Selected"
    base = os.path.basename(img_path)
    if base in CORRECT_FOOT_MAP: return CORRECT_FOOT_MAP[base]
    return base
def get_image_by_jewel_name(correct_name):
    if correct_name in JEWEL_NAME_TO_PHOTO:
        p=JEWEL_NAME_TO_PHOTO[correct_name]
        if p and os.path.exists(p): return p
    return None
def get_image_by_foot_name(correct_name):
    if correct_name in FOOT_NAME_TO_PHOTO:
        p=FOOT_NAME_TO_PHOTO[correct_name]
        if p and os.path.exists(p): return p
    return None
def get_jewels(gender):
    want = "WJ" if str(gender).lower()=="female" else "MJ"
    out=[]
    for name in _ordered_jewel_names():
        pref,num=_code_number(name)
        if pref==want and name in JEWEL_NAME_TO_PHOTO: out.append(JEWEL_NAME_TO_PHOTO[name])
    return out[:15]
def get_foots(gender):
    want = "WF" if str(gender).lower()=="female" else "MF"
    out=[]
    for name in _ordered_foot_names():
        pref,num=_code_number(name)
        if pref==want and name in FOOT_NAME_TO_PHOTO: out.append(FOOT_NAME_TO_PHOTO[name])
    return out[:15]
smart_colors = {"Fair": ["Pastel Pink","Lavender","Sky Blue","Mint","Beige"],"Wheatish": ["Mustard","Olive","Teal","Rust","Wine"],"Dusky": ["Royal Blue","Emerald","Wine","Gold","Red"],"Deep": ["Cobalt Blue","Ruby Red","Emerald","Black","White"]}
color_hex = {"Mustard":"#FFC107","Olive":"#808000","Teal":"#008080","Rust":"#B7410E","Wine":"#722F37","Royal Blue":"#4169E1","Emerald":"#50C878","Gold":"#FFD700","Red":"#E53935","Pastel Pink":"#FFB6C1","Lavender":"#E6E6FA","Sky Blue":"#87CEEB","Mint":"#98FB98","Beige":"#F5F5DC","Cobalt Blue":"#0047AB","Ruby Red":"#9B111E","Black":"#000000","White":"#FFFFFF"}
def get_wardrobe():
    # FIX - reversed KADHLA - WT01->WT20, WI01->WI20 saral - nav ulta nahi, photo pan tyach order ne
    styles_f={"Traditional": ["WT01 - Red Banarasi Silk Saree with Gold Zari","WT02 - GREEN PAITHANI NAVARI SAREE - Nauvari Kasta with Gold Border & Peacock Pallu","WT03 - Royal Blue Silk Saree with Gold Pallu","WT04 - Green Kanjivaram Saree","WT05 - Pink Bandhani Saree","WT06 - White Chikankari Saree","WT07 - RED GUNGROO SAREE - Red Net Saree with White Gungroo + Pearl Latkan Border","WT08 - Lavender Embroidered Lehenga with Dupatta","WT09 - Red Bridal Lehenga Gold Work","WT10 - Peach Pastel Lehenga","WT11 - Mint Green Lehenga","WT12 - Black Velvet Lehenga","WT13 - Cream Anarkali Suit Gold Embroidery","WT14 - Navy Blue Anarkali Suit","WT15 - Mustard Yellow Anarkali","WT16 - Rani Pink Sharara Set","WT17 - Ivory White Sharara with Gota Work","WT18 - Red Salwar Kameez Punjabi Style","WT19 - Bottle Green Anarkali with Dupatta","WT20 - Beige Net Saree with Sequins"],"Indo-Western": ["WI01 - Navy Blue Drape Skirt + Multi Corset","WI02 - Orange Jacket + Tasky Blue Lehenga","WI03 - Magenta Brocade Co-ord + Palazzo","WI04 - Beige Drape + Gold Sequin Off Shoulder","WI05 - Blue Corset with Dhoti Drape Saree","WI06 - Bright Orange Dhoti Corset","WI07 - Beige Ruffle Organza Saree Gown","WI08 - Blush Pink Draped Embroidered Jacket","WI09 - Rust Orange Corset + Ombre Palazzo","WI10 - Olive Green Long Jacket + Purple Crop","WI11 - Dusty Pink Saree Jumpsuit","WI12 - Dusty Blue Halter Cape + Palazzo","WI13 - Sage Green Tissue Saree Drape","WI14 - Lime Yellow Drape Skirt + Cape","WI15 - Ivory White Cape Gown + Sharara","WI16 - Off-White Embroidered Peplum + Palazzo","WI17 - Beige Corset + Palazzo","WI18 - Pink Printed One Shoulder + Palazzo","WI19 - White-Green Ombre Sequin Palazzo","WI20 - Beige Mirror Work Kurta"],"Western": ["WW01 - Grey Glitter Bodycon Dress with Slit - Birthday Party Viral","WW02 - Pink Glitter Bodycon Dress with Sweetheart Neck - Barbie Trend","WW03 - Black Bodycon Dress - Classic Party Wear - Bodycon Fit","WW04 - Brown Bodycon Dress with Cowl Neck - Old Money Style","WW05 - Red Bodycon Dress with Back Slit - Valentine Special","WW06 - Tan Top with Denim Shorts + Overshirt - Summer Y2K Style","WW07 - White Crop Top with Denim Mini Skirt - Gen-Z Viral","WW08 - Denim Shorts with White Tank Top + Shirt Layer - Layered Chic","WW09 - White Crop Top + Wide Leg Blue Jeans - Clean Girl Aesthetic","WW10 - Black Crop Top with Denim Long Skirt + Slit - Street Style","WW11 - Beige Tube Top + High Waist Cargo Pants - Model Off Duty","WW12 - White Linen Co-ord Set - Crop Shirt + Wide Pants - Pinterest Viral","WW13 - Black Leather Mini Skirt + White Graphic Crop Top - Hot Girl","WW14 - Brown Ribbed Tank + Beige Wide Leg Jeans - Aesthetic","WW15 - White Shirt Dress with Tan Belt - Office Chic","WW16 - Pink Oversized Shirt + Denim Shorts - Korean Style","WW17 - Black Slip Dress + White Shirt Layer - Coquette Trend","WW18 - Denim Bustier Top + High Waist Mom Jeans - Y2K Comeback","WW19 - Off-Shoulder Ruffle Top + White Wide Leg Pants - Soft Girl","WW20 - Black Cargo Pants + White Corset + Chunky Sneakers - Trending"]}
    styles_m={"Traditional": ["MT01 - Cream Kurta Pajama Simple","MT02 - White Kurta Pajama Chikankari","MT03 - Black Kurta Pajama","MT04 - Navy Blue Kurta Pajama","MT05 - Maroon Kurta Pajama","MT06 - Mustard Yellow Kurta Pajama","MT07 - Olive Green Kurta Pajama","MT08 - Red Kurta with White Pajama","MT09 - Beige Sherwani with Churidar","MT10 - Black Sherwani Gold Buttons","MT11 - Cream Bandhgala Suit","MT12 - Navy Blue Bandhgala","MT13 - Maroon Velvet Sherwani","MT14 - White Kurta + Dhoti","MT15 - Red Kurta + White Dhoti","MT16 - Black Kurta + White Pajama Festival","MT17 - Green Pathani Suit","MT18 - Grey Kurta Pajama Formal","MT19 - Light Blue Kurta Pajama","MT20 - Brown Kurta Pajama"],"Indo-Western": ["MI01 - Navy Blue Jodhpuri Bandhgala Suit","MI02 - Black Formal Blazer Suit","MI03 - Cream Jodhpuri Suit","MI04 - Charcoal Grey Bandhgala Suit","MI05 - Olive Green Bandhgala Blazer Suit","MI06 - Beige Linen Formal Suit","MI07 - Maroon Velvet Bandhgala Suit","MI08 - White Bandhgala Suit with Gold Buttons","MI09 - Teal Blue Indo-Western Suit","MI10 - Brown Tweed Bandhgala Suit","MI11 - Wine Red Velvet Blazer Suit","MI12 - Off-White Jodhpuri Suit with Pocket Square","MI13 - Forest Green Bandhgala Suit","MI14 - Grey Double-Breasted Bandhgala Suit","MI15 - Midnight Blue Tuxedo Bandhgala Suit","MI16 - Sage Green Linen Bandhgala Suit","MI17 - Ivory White Indo-Western Suit","MI18 - Tan Brown Formal Suit","MI19 - Burgundy Blazer Suit","MI20 - Light Grey Formal Bandhgala Suit"],"Western": ["MW01 - Black Linen Shirt + Wide Pants Men","MW02 - White Linen Shirt + Beige Pants","MW03 - Beige Co-ord Set Men","MW04 - Black Co-ord Set Men","MW05 - White T-shirt + Blue Jeans Men","MW06 - Black Shirt + Black Trousers","MW07 - Blue Denim Shirt + Black Jeans","MW08 - White Formal Shirt + Grey Pants","MW09 - Brown Shirt + White Pants","MW10 - Striped Shirt + Blue Jeans","MW11 - Black Blazer + Pant Formal","MW12 - Grey Suit Set Men","MW13 - Oversized Shirt + Cargo Pants","MW14 - White Polo + Beige Chinos","MW15 - Black Tank + White Pants Beach","MW16 - Linen Shorts + Shirt Set","MW17 - White Kurta Shirt + Jeans","MW18 - Brown Jacket + Jeans","MW19 - Grey Hoodie + Black Joggers","MW20 - Formal White Shirt + Black Formal Pant"]}
    base=[]; idx=1
    for g,sdict in [("Female",styles_f),("Male",styles_m)]:
        for sty,dlist in sdict.items():
            for dtype in dlist:
                base.append({"id":idx,"gender":g,"body":["Pear","Hourglass","Rectangle"] if g=="Female" else ["Trapezoid","Rectangle"],"skin":["Fair","Wheatish","Dusky","Deep"],"under":["Cool","Warm","Neutral"],"style":sty,"type":dtype,"season":[random.choice(["Summer","Winter","Monsoon","All Season"])],"occasion":[random.choice(["Office","Party","Wedding","Temple","College","Date","Casual Outing","Festive","Travel","Brunch"])],"name":dtype,"color":random.choice(["Red","Blue","Black","White","Beige","Olive"]),"reason":dtype+" is perfect for "+sty})
                idx+=1
    return base,styles_f,styles_m
wardrobe,styles_f_main,styles_m_main=get_wardrobe()
female_svg = """<svg viewBox="0 0 500 100" xmlns="http://www.w3.org/2000/svg"><text x="50" y="20" font-size="12" text-anchor="middle">Pear</text><path d="M40 30 L60 30 L65 80 L35 80 Z" fill="#FFB6C1" stroke="black"/><text x="150" y="20" font-size="12" text-anchor="middle">Hourglass</text><path d="M135 30 L165 30 L160 50 L165 80 L135 80 L140 50 Z" fill="#FFB6C1" stroke="black"/><text x="250" y="20" font-size="12" text-anchor="middle">Rectangle</text><rect x="235" y="30" width="30" height="50" fill="#FFB6C1" stroke="black"/><text x="350" y="20" font-size="12" text-anchor="middle">Inv Tri</text><path d="M330 30 L370 30 L365 80 L335 80 Z" fill="#FFB6C1" stroke="black"/><text x="450" y="20" font-size="12" text-anchor="middle">Apple</text><circle cx="450" cy="55" r="25" fill="#FFB6C1" stroke="black"/></svg>"""
male_svg = """<svg viewBox="0 0 500 100" xmlns="http://www.w3.org/2000/svg"><text x="50" y="20" font-size="10" text-anchor="middle">Trapezoid</text><path d="M35 30 L65 30 L60 80 L40 80 Z" fill="#87CEEB" stroke="black"/><text x="150" y="20" font-size="10" text-anchor="middle">Rectangle</text><rect x="135" y="30" width="30" height="50" fill="#87CEEB" stroke="black"/><text x="250" y="20" font-size="10" text-anchor="middle">Oval</text><ellipse cx="250" cy="55" rx="20" ry="28" fill="#87CEEB" stroke="black"/><text x="350" y="20" font-size="10" text-anchor="middle">Triangle</text><path d="M350 30 L370 30 L360 80 Z" fill="#87CEEB" stroke="black"/><text x="450" y="20" font-size="10" text-anchor="middle">Inv Tri</text><path d="M430 30 L470 30 L460 80 L440 80 Z" fill="#87CEEB" stroke="black"/></svg>"""
st.sidebar.title("Your Profile")
user_name=st.sidebar.text_input("Name:",value="Aditi", key="name_unique_001")
gender=st.sidebar.selectbox("Gender",["Female","Male"], key="gender_unique_001")
if gender=="Female": st.sidebar.markdown('<div class="kurti-box">' + female_svg + '</div>', unsafe_allow_html=True)
else: st.sidebar.markdown('<div class="kurti-box">' + male_svg + '</div>', unsafe_allow_html=True)
st.sidebar.markdown("**Select Body Shape:**")
opts=["Pear","Hourglass","Rectangle","Inverted Triangle","Apple"] if gender=="Female" else ["Trapezoid","Rectangle","Oval","Triangle","Inverted Triangle"]
for b in opts:
    if st.sidebar.button(b,key="b_"+b,use_container_width=True,type="primary" if st.session_state.sel_body==b else "secondary"): st.session_state.sel_body=b
body_shape=st.session_state.sel_body
st.sidebar.markdown("**Select Skin Tone:**")
skin_bg = "#2E2E2E" if is_dark else "#FFFFFF"
st.sidebar.markdown('<div style="background:' + skin_bg + '; border-radius:12px; border:2px solid #FFD700; padding:10px; text-align:center;"><div style="display:inline-block; text-align:center; margin:5px;"><div class="skin-circle" style="background:#F8D5C2;"></div><br><b style="font-size:10px;">Fair</b></div><div style="display:inline-block; text-align:center; margin:5px;"><div class="skin-circle" style="background:#E5B08D;"></div><br><b style="font-size:10px;">Wheatish</b></div><div style="display:inline-block; text-align:center; margin:5px;"><div class="skin-circle" style="background:#C6866A;"></div><br><b style="font-size:10px;">Dusky</b></div><div style="display:inline-block; text-align:center; margin:5px;"><div class="skin-circle" style="background:#8D5524;"></div><br><b style="font-size:10px;">Deep</b></div></div>', unsafe_allow_html=True)
for s in ["Fair","Wheatish","Dusky","Deep"]:
    if st.sidebar.button(s,key="s_"+s,use_container_width=True,type="primary" if st.session_state.sel_skin==s else "secondary"): st.session_state.sel_skin=s
skin_tone=st.session_state.sel_skin
st.sidebar.markdown("**Undertone:**")
for u in ["Cool","Warm","Neutral"]:
    if st.sidebar.button(u,key="u_"+u,use_container_width=True,type="primary" if st.session_state.sel_under==u else "secondary"): st.session_state.sel_under=u
undertone=st.session_state.sel_under
my_best_colors=smart_colors[skin_tone]
color_badge_html="".join(["<span class='color-badge' style='background:" + color_hex.get(col,'#888') + "; animation-delay:" + str(i*0.1) + "s'>" + col + "</span>" for i,col in enumerate(my_best_colors)])
st.sidebar.markdown(f"** {skin_tone} Perfect Match Colors:**")
st.sidebar.markdown(color_badge_html,unsafe_allow_html=True)
style=st.sidebar.selectbox("5. Style Category",["Traditional","Indo-Western","Western"], key="style_cat_001")
type_map={"Female":styles_f_main,"Male":styles_m_main}
dress_type=st.sidebar.selectbox("6. "+style+" Type (20 options)",type_map[gender][style], key=f"dress_type_{gender}_{style}")
season=st.sidebar.selectbox("7. Season",["Summer","Winter","Monsoon","Autumn","Spring","All Season"], key="season_001")
occasion=st.sidebar.selectbox("8. Place / Occasion (10+)",["Office","Party","Wedding","Temple","College","Date","Casual Outing","Festive","Interview","Travel","Brunch","Everyday"], key="occasion_001")
find_btn=st.sidebar.button("Find My Perfect Dress",use_container_width=True,type="primary")
suit_dict={"Pear":"A-line Kurta, Wide Palazzo","Hourglass":"Bodycon Dress, Silk Saree","Rectangle":"Ruffle Top, Peplum Kurta","Apple":"Empire Waist Kurta","Inverted Triangle":"Flared Bottom","Trapezoid":"Fitted Kurta","Oval":"Oversized Shirt","Triangle":"Layered Top"}
avoid_dict={"Pear":"Avoid tight bottoms","Hourglass":"Avoid oversized","Rectangle":"Avoid boxy cuts","Apple":"Avoid tight belt","Inverted Triangle":"Avoid puffy sleeves","Trapezoid":"Avoid baggy","Oval":"Avoid tight t-shirt","Triangle":"Avoid tight chest"}
color_dict={"Fair":"Pastel Pink, Lavender","Wheatish":"Mustard, Olive, Teal - Best Indian tone!","Dusky":"Royal Blue, Emerald","Deep":"Cobalt Blue, Ruby Red"}
why_dict={"Pear":"bright on top for balance","Hourglass":"Define waist","Rectangle":"Use belt","Apple":"V-neck slim look"}
render_hero_banner(is_dark)
st.markdown(f"""<style>.hero-title{{font-size:36px !important;white-space:nowrap !important;text-align:center;}}@media(max-width:768px){{.hero-title{{font-size:22px !important;}}}}</style><div class="hero-title">Hi {user_name}! Your Personal Stylist</div>""", unsafe_allow_html=True)
st.caption(f"Your Shape: {body_shape} | Skin Tone: {skin_tone} | Gender: {gender} | Undertone: {undertone} | Style: {style} | Season: {season} | Occasion: {occasion} | Logged as {st.session_state.user_email} - {st.session_state.user_role}")
st.success(f"You selected {skin_tone}: {', '.join(my_best_colors)} | Theme: {theme.title()} | 180 Items | Role {st.session_state.user_role}")
col1,col2,col3,col4=st.columns(4)
col1.markdown(f"<div class='orange-box'><h4>What Suits You?</h4><p>{suit_dict.get(body_shape,'Stylish')}</p><p><i>Why? {why_dict.get(body_shape,'Perfect balance')}</i></p></div>",unsafe_allow_html=True)
col2.markdown(f"<div class='pink-box'><h4>What to Avoid?</h4><p>{avoid_dict.get(body_shape,'Avoid oversized')}</p></div>",unsafe_allow_html=True)
col3.markdown(f"<div class='yellow-box'><h4>Best Colors For You</h4><p>{color_dict.get(skin_tone,'Red Blue')}</p></div>",unsafe_allow_html=True)
with col4:
    d=st.session_state.complete_look["dress"]; j=st.session_state.complete_look["jewellery"]; f=st.session_state.complete_look["footwear"]
    d_txt=d["name"] if isinstance(d,dict) else (d if isinstance(d,str) else "Not Selected")
    st.markdown(f"<div class='purple-box'><h4>Complete AI Look</h4><b>Dress:</b> {d_txt}<br><b>Jewellery:</b> {j or 'Not Selected'}<br><b>Footwear:</b> {f or 'Not Selected'}</div>",unsafe_allow_html=True)
    if st.button("Visualize My Look", use_container_width=True, type="primary", key="visualize_btn_top"):
        if st.session_state.complete_look["dress"] is None: st.toast("Please select a dress first!")
        else: st.session_state.show_poster = True; st.rerun()
def get_detailed_desc(name, cat):
    details = get_product_details_by_name(name)
    if not details or not isinstance(details, dict):
        return "<div style='text-align:left;'><div style='font-size:16px; font-weight:700; color:#000; margin-bottom:8px;'>" + str(name) + "</div><div style='background:#FFFEF9; border:1px solid #F0E6D3; border-radius:10px; padding:12px;'><div style='font-size:12px; color:#000;'>Premium " + cat + " - " + str(name) + " as per image. Material: Premium. Style: Designer " + cat + ".</div></div></div>"
    return "<div style='text-align:left;'><div style='font-size:16px; font-weight:700; color:#000; margin-bottom:8px;'>" + details['id'] + " - " + details['name'] + "</div><div style='background:#FFFEF9; border:1px solid #F0E6D3; border-radius:10px; padding:12px; margin-bottom:8px;'><div style='font-size:12px; line-height:1.9; color:#000;'><b>Colour:</b> " + details['color'] + "<br><b>Fabric/Material:</b> " + details['fabric'] + "<br><b>Design & Pattern:</b> " + details['design'] + "<br><b>Embroidery/Details:</b> " + details['embroidery'] + "<br><b>Overall Style:</b> " + details['style_cat'] + "</div></div><div style='background: linear-gradient(135deg, #FFF8E1 0%, #FFE4E8 100%); border-left:4px solid #FFD700; border-radius:8px; padding:10px;'><div style='font-size:12px; color:#000;'><b>Styling & Occasion:</b><br>" + details['styling'] + "<br><small>" + details['occasion_detail'] + "</small></div></div><div style='margin-top:8px; font-size:11px; color:#000; background:#FFF3E0; padding:6px 8px; border-radius:6px;'>" + details['detailed_desc'] + "</div></div>"
if st.session_state.show_poster and st.session_state.complete_look["dress"]:
    st.divider()
    s_lower = style.lower().replace("-", "").replace(" ", "")
    if gender == "Female":
        if "traditional" in s_lower: top_title="INDIAN"; sub_title="festive outfit idea"; tagline="traditional timeless elegant"
        elif "indo" in s_lower: top_title="INDOWESTERN"; sub_title="fusion outfit idea"; tagline="fusion chic modern"
        else: top_title="WESTERN"; sub_title="casual outfit idea"; tagline="timeless casual trendy"
    else:
        if "traditional" in s_lower: top_title="TRADITIONAL"; sub_title="festive outfit idea"; tagline="Traditional Regal Classic"
        elif "indo" in s_lower: top_title="INDOWESTERN"; sub_title="fusion outfit idea"; tagline="Formal Royal Contemporary"
        else: top_title="CASUAL"; sub_title="casual outfit idea"; tagline="Casual Smart Comfortable"
    dress_obj = st.session_state.complete_look["dress"]
    dress_img = st.session_state.complete_look.get("dress_img")
    dress_name = dress_obj["name"] if isinstance(dress_obj, dict) and dress_obj.get("name") else str(dress_obj)
    jewel_name = st.session_state.complete_look.get("jewellery") or "Not Selected"
    jewel_img = st.session_state.complete_look.get("jewellery_img")
    foot_name = st.session_state.complete_look.get("footwear") or "Not Selected"
    foot_img = st.session_state.complete_look.get("footwear_img")
    st.markdown("<div class='poster-box'><div class='poster-title'><span class='beige-heart'>♥</span> " + top_title + " <span class='beige-heart'>♥</span></div><div class='poster-subtitle'>" + sub_title + "</div><hr style='border:none; border-top:1px solid #E8D5B5; margin:12px 0;'></div>", unsafe_allow_html=True)
    c1, c2 = st.columns([1, 2.8])
    with c1:
        st.markdown('<div class="poster-img-small">', unsafe_allow_html=True)
        if dress_img and os.path.exists(dress_img): st.image(dress_img, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)
    with c2: st.markdown("<div class='poster-item'>" + get_detailed_desc(dress_name, 'dress') + "</div>", unsafe_allow_html=True)
    c1, c2 = st.columns([1, 2.8])
    with c1:
        st.markdown('<div class="poster-img-small">', unsafe_allow_html=True)
        if foot_img and os.path.exists(foot_img): st.image(foot_img, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)
    with c2: st.markdown("<div class='poster-item'>" + get_detailed_desc(foot_name, 'footwear') + "</div>", unsafe_allow_html=True)
    c1, c2 = st.columns([1, 2.8])
    with c1:
        st.markdown('<div class="poster-img-small">', unsafe_allow_html=True)
        if jewel_img and os.path.exists(jewel_img): st.image(jewel_img, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)
    with c2: st.markdown("<div class='poster-item'>" + get_detailed_desc(jewel_name, 'jewellery') + "</div>", unsafe_allow_html=True)
    st.markdown("<div style='text-align:center; margin-top:12px; padding:10px; background:#FFF8E1; border-radius:8px; border:1px solid #E8D5B5; animation: softFadeIn 1s ease-out 0.8s backwards;'><span class='beige-heart'>♥</span> <span style='color:#000; font-size:12px; letter-spacing:2px;'>" + tagline + "</span> <span class='beige-heart'>♥</span></div>", unsafe_allow_html=True)
    if st.button("Close Poster", key="close_poster_btn_final", use_container_width=True): st.session_state.show_poster=False; st.rerun()
    st.divider()
st.divider()
def score_dress(d):
    s=0
    if d["gender"]==gender: s+=2
    if body_shape in d["body"]: s+=2
    if skin_tone in d["skin"]: s+=1
    if d["style"]==style: s+=2
    if d["type"]==dress_type: s+=5
    if season in d.get("season", []) or "All Season" in d.get("season", []): s+=2
    if occasion in d.get("occasion", []): s+=2
    return s
def show_one_item_4_styles():
    st.subheader("✨ One Item → 4 Styles")
    st.write("Upload one item and I will create 4 different styles for you!")

    uploaded = st.file_uploader("Upload a photo of your item", type=["jpg", "jpeg", "png"], key="one_item_upload")
    item_type = st.selectbox("What is this item?", ["Top / Shirt", "Jeans / Pant", "Saree", "Kurti", "Dress", "Jacket", "Skirt"])
    
    if uploaded is not None:
        st.image(uploaded, caption="Your Item", width=250)
        if st.button("Create 4 Styles ✨"):
            styles = {
                "1. Casual Daily Look": f"{item_type} + white sneakers + light denim jacket. Perfect for daily wear.",
                "2. Formal / Office Look": f"{item_type} + black blazer + formal shoes + minimal jewellery. Classy for office.",
                "3. Festive / Party Look": f"{item_type} + golden jhumke + heels + clutch. Perfect for functions / parties.",
                "4. Street / Trendy Look": f"{item_type} + oversized jacket + chunky sneakers + sunglasses. Trendy for reels."
            }
            col1, col2 = st.columns(2)
            cols = [col1, col2, col1, col2]
            for i, (title, desc) in enumerate(styles.items()):
                with cols[i]:
                    st.markdown(f"### {title}")
                    st.write(desc)
                    st.divider()
    else:
        st.info("First upload a photo, then your 4 styles will appear.")
def get_shop_links(name):
    q = urllib.parse.quote_plus(name)
    return {"Meesho": f"https://www.meesho.com/search?q={q}","Flipkart": f"https://www.flipkart.com/search?q={q}","Amazon": f"https://www.amazon.in/s?k={q}"}
if can_access_admin_dashboard():
tab1, tab2, tab3, tab4 = st.tabs(["AI Suggestions - Close-up", "Full Almira View - Correct Names", "My Wishlist + Shopping", "Admin Dashboard", "One Item -> 4 Styles"])
else:
tab1, tab2, tab3, tab4 = st.tabs(["AI Suggestions - Close-up", "Full Almira View - Correct Names", "My Wishlist + Shopping", "One Item -> 4 Styles"])
with tab1:
    if find_btn:
        filtered = [d for d in wardrobe if d["gender"]==gender and d["style"]==style]
        scored = sorted(filtered, key=lambda x: score_dress(x), reverse=True)[:2]
        cols = st.columns(2)
        for i, dress in enumerate(scored):
            with cols[i]:
                img_path = get_image_by_correct_name(dress['name']) or get_image_by_correct_name(dress['type'])
                if img_path and os.path.exists(img_path):
                    st.image(img_path, caption=f" {dress['name']}", use_container_width=True)
                    display_img = img_path
                else: display_img = None; st.warning(f"Image not found for {dress['name']}")
                correct_display_name = dress['name']
                st.markdown(f"<div class='dress-card'><b>{correct_display_name}</b></div>", unsafe_allow_html=True)
                if st.button(f"Add Dress {dress['id']} - Close-up",key=f"w_{dress['id']}_final_v4", use_container_width=True):
                    dress_fixed = dress.copy(); dress_fixed['name'] = dress['name']; dress_fixed['type'] = dress['name']
                    st.session_state.complete_look["dress"]=dress_fixed; st.session_state.complete_look["dress_img"]=display_img; st.session_state.wishlist.append(dress_fixed); st.balloons(); st.rerun()
    else: st.info("Click 'Find My Perfect Dress' in the sidebar!")
with tab2:
    st.subheader(f"Full Almira - {gender} | {style} - 180 Items")
    banner_path=get_banner(gender,style)
    if banner_path and os.path.exists(banner_path):
        banner_name = f"{gender} - {style} Almira Poster"
        st.markdown(f"<div style='background:#FFFEF9; border:2px solid #E8D5B5; border-radius:16px; padding:12px; text-align:center; margin-bottom:12px;'><b style='font-size:18px;'>✨ {gender} - {style} Almira ✨</b><br><span style='font-size:13px;'>Featured: {banner_name}</span></div>", unsafe_allow_html=True)
        st.image(banner_path, caption=f"✨ Featured Almira Banner - {banner_name}", use_container_width=True)
    else:
        st.warning("Banner photo sapadla nahi - images / mensindowestern.jpg folder check kar - exact nav pahije")
    st.divider()
    st.markdown(f"### 1. Dress Collection - 20 Items")
    filt=[d for d in wardrobe if d["gender"]==gender and d["style"]==style]
    cols=st.columns(3)
    for idx,dress in enumerate(filt[:20]):
        with cols[idx%3]:
            # FIX - nav dress['name'] varun, photo tyach navacha DRESS_NAME_TO_PHOTO madhun
            img_p = get_image_by_correct_name(dress['name'])
            correct_name_display = dress['name']
            if img_p: st.image(img_p, use_container_width=True)
            else: st.warning(f"Photo not found - {dress['name']}")
            st.markdown(f"<div class='dress-card'><b>{correct_name_display}</b></div>", unsafe_allow_html=True)
            if st.button("Add Dress",key=f"add_{dress['id']}_{style}_{gender}_{idx}_v4", use_container_width=True):
                dress_fixed = dress.copy(); dress_fixed['name'] = dress['name']; dress_fixed['type'] = dress['name']
                st.session_state.complete_look["dress"]=dress_fixed; st.session_state.complete_look["dress_img"]=img_p; st.session_state.wishlist.append(dress_fixed); st.rerun()
    st.divider()
    st.markdown(f"### 2. Jewellery Collection - 15 Items")
    jewel_imgs=get_jewels(gender); j_list = WOMEN_JEWEL_15 if gender=="Female" else MEN_JEWEL_15; j_cols=st.columns(3)
    for j_idx,j_name in enumerate(j_list[:15]):
        with j_cols[j_idx%3]:
            img_j = get_image_by_jewel_name(j_name) if j_name else None
            if img_j is None and j_idx < len(jewel_imgs): img_j = jewel_imgs[j_idx]
            correct_j_name = j_name
            if img_j: st.image(img_j, use_container_width=True)
            else: st.warning(f"Photo not found - {j_name}")
            st.markdown(f"<div class='dress-card'><b>{correct_j_name}</b></div>", unsafe_allow_html=True)
            if st.button("Add Jewellery",key=f"jew_{j_idx}_{gender}_{style}_v4", use_container_width=True):
                st.session_state.complete_look["jewellery"]=correct_j_name; st.session_state.complete_look["jewellery_img"]=img_j; st.session_state.wishlist.append({"id":1000+j_idx,"name":correct_j_name,"type":"Jewellery","color":my_best_colors[0]}); st.rerun()
    st.divider()
    st.markdown(f"### 3. Footwear Collection - 15 Items")
    foot_imgs=get_foots(gender); f_list = WOMEN_FOOT_15 if gender=="Female" else MEN_FOOT_15; f_cols=st.columns(3)
    for f_idx,f_name in enumerate(f_list[:15]):
        with f_cols[f_idx%3]:
            img_f = get_image_by_foot_name(f_name) if f_name else None
            if img_f is None and f_idx < len(foot_imgs): img_f = foot_imgs[f_idx]
            correct_f_name = f_name
            if img_f: st.image(img_f, use_container_width=True)
            else: st.warning(f"Photo not found - {f_name}")
            st.markdown(f"<div class='dress-card'><b>{correct_f_name}</b></div>", unsafe_allow_html=True)
            if st.button("Add Footwear",key=f"foot_{f_idx}_{gender}_{style}_v4", use_container_width=True):
                st.session_state.complete_look["footwear"]=correct_f_name; st.session_state.complete_look["footwear_img"]=img_f; st.session_state.wishlist.append({"id":2000+f_idx,"name":correct_f_name,"type":"Footwear","color":my_best_colors[0]}); st.rerun()
with tab3:
    st.subheader(f"Wishlist + Shopping Links - {len(st.session_state.wishlist)} items")
    LOGOS = {"Meesho": "https://www.google.com/s2/favicons?domain=meesho.com&sz=64","Flipkart": "https://www.google.com/s2/favicons?domain=flipkart.com&sz=64","Amazon": "https://www.google.com/s2/favicons?domain=amazon.in&sz=64"}
    for w_idx, w in enumerate(st.session_state.wishlist):
        name = w.get('name',''); links = get_shop_links(name)
        with st.container(border=True):
            st.markdown(f"**{w_idx+1}. {name}** | {w.get('type','Dress')}")
            st.markdown(f"""<div style="display:flex; gap:8px; flex-wrap:wrap; margin-top:10px;"><a href="{links['Meesho']}" target="_blank" class="wishlist-logo-btn"><img src="{LOGOS['Meesho']}"> Meesho</a><a href="{links['Flipkart']}" target="_blank" class="wishlist-logo-btn"><img src="{LOGOS['Flipkart']}"> Flipkart</a><a href="{links['Amazon']}" target="_blank" class="wishlist-logo-btn"><img src="{LOGOS['Amazon']}"> Amazon</a></div>""", unsafe_allow_html=True)
    if st.button("Clear Wishlist", use_container_width=True): st.session_state.wishlist=[]; st.session_state.complete_look={"dress":None,"jewellery":None,"footwear":None,"color":None,"dress_img":None,"jewellery_img":None,"footwear_img":None}; st.session_state.show_poster=False; st.rerun()
    if can_access_admin_dashboard():
with tab4:
    show_one_item_4_styles()
with tab_admin:
        require_admin()
        st.markdown(f"<h2>Admin Dashboard - {st.session_state.user_name} ({st.session_state.user_role})</h2>", unsafe_allow_html=True)
        tab_overview, tab_users, tab_wardrobe, tab_logs = st.tabs(["Overview", "User Management", "Wardrobe Management", "Activity Logs"])
        with tab_overview:
            users = get_all_users(); total_users = len(users); total_admins = len([u for u in users if u['role'] in ['Admin','SuperAdmin']]); total_items = sum(len(v) for v in FINAL_MAPPING_DATA.values())
            c1,c2,c3,c4 = st.columns(4)
            c1.metric("Total Users", total_users); c2.metric("Total Admins", total_admins); c3.metric("Super Admins", 1); c4.metric("Wardrobe Items", total_items)
            st.markdown("**Recent Registrations - Actual Data**")
            if users:
                df_u = pd.DataFrame(users[:10])[['email','username','role','created_at']]
                render_admin_table(df_u, is_dark)
            st.markdown("**Recent Admin Activities**")
            logs = get_logs(10)
            if logs:
                df_l = pd.DataFrame(logs)[['actor_email','action','target_id','timestamp']]
                render_admin_table(df_l, is_dark)
        with tab_users:
            st.subheader("User Management - Search & Filter - Aditi Protected")
            users = get_all_users(); search = st.text_input("Search email/username", key="admin_search")
            filtered = [u for u in users if search.lower() in u['email'].lower() or search.lower() in u['username'].lower()] if search else users
            for u in filtered:
                render_gray_box(is_dark, u['username'], u['email'], u['role'], u['id'])
                if u['id'] == SUPER_ADMIN_ID:
                    st.caption("Super Admin Aditi - Protected")
                    continue
                new_role = st.selectbox(f"Change role {u['email']}", ["User","Admin"], index=0 if u['role']=="User" else 1, key=f"role_{u['id']}")
                if st.button(f"Update Role {u['email']}", key=f"btn_role_{u['id']}", use_container_width=True):
                    if not is_super_admin(): st.error("Only Super Admin can change roles")
                    else:
                        ok, msg = update_role({"id":st.session_state.user_id,"email":st.session_state.user_email,"role":st.session_state.user_role}, u['id'], new_role)
                        if ok: st.success(msg); st.rerun()
                        else: st.error(msg)
        with tab_wardrobe:
            st.subheader("Wardrobe Management - Preserve IDs & Image Mappings")
            st.info("Existing wardrobe in FINAL_MAPPING_DATA + images folder - Edit preserves recommendations - 180 items actual")
            for cat, items in FINAL_MAPPING_DATA.items():
                render_wardrobe_gray_box(is_dark, cat, len(items))
            new_id = st.text_input("New Item ID - unique", key="new_item_id")
            new_name = st.text_input("New Item Name", key="new_item_name")
            new_type = st.selectbox("Item Type", ["Dress", "Jewellery", "Footwear"], key="new_type")
            new_gender = st.selectbox("Gender", ["Female", "Male"], key="new_gender")
            new_category = ""
            if new_type == "Dress":
                new_category = st.selectbox("Category", ["Traditional", "Indo-Western", "Western"], key="new_category")
            new_photo = st.file_uploader("Upload Photo", type=["jpg", "png", "jpeg"], key="new_photo")
if st.button("Add Inventory Log", key="add_wardrobe", use_container_width=True):
                require_admin(); log_action(st.session_state.user_id, st.session_state.user_email, "WARDROBE_ADD", new_id, new_name)
                st.success(f"Logged {new_id} - Add image to images folder and entry in FINAL_MAPPING_DATA")
with tab_logs:
            st.subheader("Activity Logs - Restricted to Admins - No passwords")
            require_admin()
            logs = get_logs(100)
            if logs:
                df_logs = pd.DataFrame(logs)
                render_admin_table(df_logs, is_dark)
# ===== PART 2 END - FULL CODE COMPLETE - PART 1 + PART 2 JOD - 120 NAV + 120 PHOTO =====
