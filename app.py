import importlib
import time
from modules import operations as op
import pandas as pd
import streamlit as st
from modules.account_store import DB_PATH, connect, initialize_accounts, current_user, require_role

st.set_page_config(page_title='EventSphere | Smart Book Fair',page_icon='📚',layout='wide',initial_sidebar_state='expanded')
from modules.authorization import render_authorization_module
from modules.bookfairs import render_bookfairs_module
from modules.user_portal import (
    render_user_fairs,
    render_my_registrations,
    render_my_tickets,
    render_user_categories,
    render_user_stalls
)
st.markdown("""
<style>

/* Main application */
.stApp {
    background-color: #f7f9f7;
    color: #26352e;
}

/* Main headings and text */
.stApp h1,
.stApp h2,
.stApp h3,
.stApp p,
.stApp label {
    color: #26352e;
}

/* Sidebar */
[data-testid="stSidebar"] {
    background-color: #e8f1e9;
}

[data-testid="stSidebar"] h1,
[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] p,
[data-testid="stSidebar"] label,
[data-testid="stSidebar"] span {
    color: #26352e !important;
}

/* Input labels */
[data-testid="stWidgetLabel"] p,
[data-testid="stWidgetLabel"] label {
    color: #26352e !important;
    font-weight: 600;
}

/* Input fields */
.stTextInput input,
.stNumberInput input,
.stTextArea textarea {
    color: #26352e !important;
    background-color: #ffffff !important;
}

/* Select boxes */
.stSelectbox div[data-baseweb="select"] {
    background-color: #ffffff;
    color: #26352e;
}

/* Alerts */
[data-testid="stAlert"] {
    color: #26352e !important;
}

[data-testid="stAlert"] p {
    color: #26352e !important;
}

/* Buttons */
.stButton button,
.stFormSubmitButton button {
    color: #ffffff !important;
    background-color: #426b58 !important;
    border-radius: 8px;
}

/* Dataframes */
[data-testid="stDataFrame"] {
    background-color: #ffffff;
}

/* Tabs */
.stTabs [data-baseweb="tab"] {
    color: #26352e !important;
}

/* Captions */
[data-testid="stCaptionContainer"] {
    color: #52665e !important;
}

</style>
""", unsafe_allow_html=True)
def render_database_overview():
    require_role('admin')
    with connect() as db:
        tables=[r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")]
        counts=[db.execute('SELECT COUNT(*) FROM "'+t.replace('"','""')+'"').fetchone()[0] for t in tables]
        a,b=st.columns(2); a.metric('Tables',len(tables)); b.metric('Total records',sum(counts))
        st.dataframe(pd.DataFrame({'Table':tables,'Records':counts}),hide_index=True)
        selected=st.selectbox('Choose table',tables)
        if selected:
            safe=selected.replace('"','""')
            data=pd.read_sql_query(f'SELECT * FROM "{safe}" LIMIT 200',db)
            data=data.drop(columns=[c for c in data.columns if 'password' in c.lower() or 'token' in c.lower()],errors='ignore')
            st.dataframe(data,hide_index=True)
            st.download_button('Download CSV',data.to_csv(index=False),file_name=f'{selected}_preview.csv')

def legacy(module, function):
    def render():
        try:
            target=importlib.import_module('modules.'+module)
            fn=getattr(target,function,None)
            if fn is None and module=='categories': fn=getattr(target,'render_categories',None)
            if fn is None: raise AttributeError(function)
        except (ImportError,AttributeError) as exc:
            st.error(f'Existing module unavailable: {module}: {exc}'); return
        fn()
    return render

PAGES={
    'Dashboard': (legacy('dashboard','render_dashboard_module'),('admin','organizer','staff')),
    'Book Fairs': (render_bookfairs_module,('admin','organizer','staff')),
    'Books': (legacy('books','render_books_module'),('admin','organizer','staff')),
    'Categories': (legacy('categories','render_categories_module'),('admin','organizer')),
    'Inventory': (legacy('inventory','render_inventory_module'),('admin','organizer','staff')),
    'Registrations': (legacy('registrations','render_registrations_module'),('admin','organizer','staff')),
    'Sales': (legacy('sales','render_sales_module'),('admin','organizer','staff')),
    'Tickets': (op.checkin,('admin','organizer','staff')),
    'Database Overview': (render_database_overview,('admin',)),
    'Browse Book Fairs': (render_user_fairs,('user',)),
    'Browse Categories': (render_user_categories, ('user',)),
    'Browse Stalls': (render_user_stalls, ('user',)),
    'My Registrations': (render_my_registrations,('user',)),
    'My Tickets': (render_my_tickets,('user',)),
}
PAGES.update({name:(fn,roles) for name,fn,roles in [
("Stalls",op.stalls,("admin","organizer")),("Publishers",op.publishers,("admin","organizer")),("Authors",op.authors,("admin","organizer")),("Stall Bookings",op.bookings,("admin","organizer")),("User Management",op.users,("admin",)),("Activities",op.activities,op.MANAGERS),("Resources",op.resources,op.MANAGERS),("Smart Finder",op.smart,("user",*op.MANAGERS)),("Profile",op.profile,("user",*op.MANAGERS)),("Reviews",op.reviews,("user",)),("Audit Log",op.logs,("admin",)),("Notifications",op.notifications,("admin",))]})
if not DB_PATH.exists():
    st.error(f'Database missing: {DB_PATH}'); st.stop()
initialize_accounts()
op.initialize()
if st.session_state.get("current_user_id") and time.time()-st.session_state.get("last_activity",0)>1800:
    st.session_state.clear()
user=current_user()
if user is None:
    render_authorization_module(); st.stop()
st.session_state["last_activity"]=time.time()
role=user['role']
st.session_state.update(current_role=role,current_user_name=user['full_name'])
allowed=[name for name,(_,roles) in PAGES.items() if role in roles]
if not allowed:
    st.error('Unknown role.'); st.stop()
with st.sidebar:
    st.title('📚 EventSphere'); st.caption('Smart Book Fair Management System')
    st.write(user['full_name']); st.caption(f'Role: {role}')
    if st.button('Logout'):
        st.session_state.clear(); st.rerun()
    selected=st.radio('Navigate',allowed,key=f'nav_{role}')
fn,roles=PAGES[selected]
require_role(*roles)
st.title(selected)
fn()
