"""Test harness: renders one page function chosen via session_state['_page'] (used by AppTest)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import streamlit as st
from plenti import views as v
from plenti.engine import demo_pool
from plenti.ui import inject_css
inject_css()
if "pool" not in st.session_state:
    st.session_state.pool = demo_pool()
st.session_state.setdefault("cart", {})
v.show_flash()
getattr(v, st.session_state.get("_page", "page_home"))()
