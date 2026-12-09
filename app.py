import streamlit as st
import pandas as pd
from pathlib import Path
from datetime import datetime
import uuid

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
WORK_FILE = ROOT / "work_file.txt"

st.set_page_config(page_title="E-Commerce AI Hub", page_icon="🛍️", layout="wide")

def log_work(step, details=""):
    """Save each completed action as a timestamped step in work_file.txt."""
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with WORK_FILE.open("a", encoding="utf-8") as f:
        f.write(f"[{stamp}] STEP: {step} | DETAILS: {str(details).replace(chr(10), ' ')}\n")

@st.cache_data
def load_data():
    filenames = {
        "products": "products.csv",
        "customers": "customers.csv",
        "orders": "orders.csv",
        "faqs": "faq_documents.csv"
    }
    result = {}
    for key, filename in filenames.items():
        path = DATA / filename
        if not path.exists():
            st.error(f"Dataset file not found: {path}")
            st.stop()
        df = pd.read_csv(path, encoding="utf-8-sig")
        df.columns = (df.columns.astype(str).str.strip().str.lower()
                      .str.replace(" ", "_").str.replace("\\ufeff", "", regex=False))
        result[key] = df

    required = {
        "products": ["product_id","product_name","category","price_inr","stock","subcategory","description"],
        "customers": ["customer_id","customer_name","email","phone","preferred_category"],
        "orders": ["order_id","order_date","customer_id","product_id","quantity","status","tracking_id"],
        "faqs": ["faq_id","category","question","answer"]
    }
    for key, cols in required.items():
        missing = [c for c in cols if c not in result[key].columns]
        if missing:
            st.error(f"{filenames[key]} is missing columns: {missing}. Found: {result[key].columns.tolist()}")
            st.stop()
    return result

db = load_data()
products, customers, orders, faqs = db["products"], db["customers"], db["orders"], db["faqs"]

st.sidebar.title("⚙️ Application")

# In-app theme selector placed above Select Screen.
if "app_theme" not in st.session_state:
    st.session_state["app_theme"] = "Light"

theme = st.sidebar.radio(
    "Theme",
    ["Light", "Dark"],
    horizontal=True,
    key="app_theme"
)

if theme == "Dark":
    page_bg = "#0e1117"
    panel_bg = "#161b22"
    text_color = "#f0f2f6"
    muted_color = "#b7c0cc"
    input_bg = "#262b36"
    border_color = "#3b4350"
else:
    page_bg = "#ffffff"
    panel_bg = "#f7f8fb"
    text_color = "#090b0f"
    muted_color = "#687385"
    input_bg = "#ffffff"
    border_color = "#d9dee7"

st.markdown(f"""
<style>
/* Remove the top-right Streamlit toolbar, including the three-dot menu and Deploy. */
div[data-testid="stToolbar"] {{
    display: none !important;
}}
.stDeployButton {{
    display: none !important;
}}
header[data-testid="stHeader"] {{
    background: {page_bg} !important;
}}
.stApp, [data-testid="stAppViewContainer"] {{
    background-color: {page_bg} !important;
    color: {text_color} !important;
}}
[data-testid="stSidebar"] {{
    background-color: {panel_bg} !important;
}}
.main .block-container {{
    padding-top: 1.8rem;
}}
.stApp, .stApp p, .stApp label, .stApp span, .stApp h1,
.stApp h2, .stApp h3, .stApp h4, .stApp li {{
    color: {text_color};
}}
[data-testid="stCaptionContainer"], .stCaption {{
    color: {muted_color} !important;
}}
.stTextInput input, .stTextArea textarea, [data-baseweb="select"] > div {{
    background-color: {input_bg} !important;
    color: {text_color} !important;
    border-color: {border_color} !important;
}}
[data-testid="stMetric"], [data-testid="stDataFrame"], [data-testid="stTable"] {{
    color: {text_color} !important;
}}
.hero {{
    padding:22px;
    border-radius:16px;
    color:white !important;
    background:linear-gradient(110deg,#14243b,#741326);
}}
.hero h2, .hero div {{
    color:white !important;
}}
</style>
""", unsafe_allow_html=True)

screen = st.sidebar.radio(
    "Select Screen",
    ["Storefront & Agent Hub", "Executive BI & Support Operations"]
)
customer_name = st.sidebar.selectbox("Logged-in Customer", customers["customer_name"].astype(str).tolist())
customer = customers[customers["customer_name"].astype(str) == customer_name].iloc[0]
category = st.sidebar.selectbox("Product Category", sorted(products["category"].dropna().unique()))
st.sidebar.info(f"Customer: {customer.customer_name}\n\nCustomer ID: {customer.customer_id}\n\nEmail: {customer.email}\n\nCategory: {category}")

heading = "E-Commerce Support System" if screen == "Storefront & Agent Hub" else "Executive BI & Support Operations"
st.markdown(f"""<div class="hero"><h2>{heading}</h2>
<div>Customer: {customer.customer_name} ({customer.customer_id}) · {datetime.now():%Y-%m-%d %H:%M} · Currency: INR (₹)</div></div>""", unsafe_allow_html=True)

if screen == "Storefront & Agent Hub":
    st.subheader("🛍️ Select a Product")
    promo = st.text_input("Promo Code (FIRST15 gives 15% off)", placeholder="Enter promo code")
    shown = products[products.category == category]
    cols = st.columns(3)
    for i, (_, p) in enumerate(shown.iterrows()):
        with cols[i % 3]:
            st.markdown(f"### {p.product_name}")
            st.caption(f"SKU: {p.product_id} · {p.subcategory}")
            st.markdown(f"**₹{float(p.price_inr):,.2f}**")
            st.write(p.description)
            qty = st.number_input(f"Qty · {p.product_id}", 1, 10, 1, key=f"qty_{p.product_id}")
            a, b = st.columns(2)
            with a:
                if st.button("🔎 Inspect", key=f"inspect_{p.product_id}", use_container_width=True):
                    st.session_state["inspect"] = p.product_id
                    log_work("Product inspected", f"{p.product_id} - {p.product_name}")
            with b:
                if st.button("＋ Cart", key=f"cart_{p.product_id}", use_container_width=True):
                    cart = st.session_state.setdefault("cart", {})
                    cart[p.product_id] = cart.get(p.product_id, 0) + int(qty)
                    log_work("Product added to cart", f"{p.product_id}; quantity={qty}")
                    st.success(f"Added {qty} × {p.product_name}")

    if st.session_state.get("inspect"):
        match = products[products.product_id == st.session_state["inspect"]]
        if not match.empty:
            p = match.iloc[0]
            st.info(f"{p.product_name}: {p.description} Available stock: {p.stock}")

    st.divider()
    st.subheader("🧺 Cart")
    cart = st.session_state.get("cart", {})
    if cart:
        rows = []
        for pid, qty in cart.items():
            p = products[products.product_id == pid].iloc[0]
            rows.append({"Product":p.product_name,"Qty":qty,"Unit Price (₹)":p.price_inr,"Subtotal (₹)":p.price_inr*qty})
        cart_df = pd.DataFrame(rows)
        st.dataframe(cart_df, use_container_width=True, hide_index=True)
        subtotal = cart_df["Subtotal (₹)"].sum()
        discount = subtotal * .15 if promo.upper() == "FIRST15" else 0
        st.metric("Cart Total", f"₹{subtotal-discount:,.2f}", f"Discount ₹{discount:,.2f}")
        if st.button("Clear Cart"):
            st.session_state["cart"] = {}
            log_work("Cart cleared", "Customer cleared cart")
            st.rerun()
    else:
        st.caption("Your cart is empty.")

    st.divider()
    st.subheader("🤖 Customer Service Tasks")
    t1,t2,t3,t4 = st.tabs(["1. Order Queries","2. Cart Queries","3. FAQ Documents","4. Email Escalation"])

    with t1:
        myorders = orders[orders.customer_id.astype(str) == str(customer.customer_id)]
        if myorders.empty:
            st.info("No orders found for this customer.")
        else:
            oid = st.selectbox("Select your order", myorders.order_id.tolist())
            order = myorders[myorders.order_id == oid].iloc[0]
            prod = products[products.product_id == order.product_id]
            pname = prod.iloc[0].product_name if not prod.empty else order.product_id
            price = float(prod.iloc[0].price_inr) if not prod.empty else 0
            question = st.text_input("Ask the Order Agent", placeholder="Check my order status")
            if st.button("Ask Order Agent"):
                st.success(f"Order {oid} is {order.status}. Product: {pname}. Quantity: {order.quantity}. Tracking: {order.tracking_id}. Total: ₹{price*int(order.quantity):,.2f}.")
                log_work("Order query completed", f"Order={oid}; status={order.status}; question={question}")

    with t2:
        cart_question = st.text_input("Ask about your cart", placeholder="Show my cart total")
        if st.button("Ask Cart Agent"):
            cart = st.session_state.get("cart", {})
            total = sum(float(products[products.product_id == pid].iloc[0].price_inr)*qty for pid,qty in cart.items())
            st.info(f"Cart contains {sum(cart.values())} item(s), subtotal ₹{total:,.2f}.")
            log_work("Cart query completed", f"Question={cart_question}; items={sum(cart.values())}; total={total:.2f}")

    with t3:
        faq_question = st.text_input("Ask a FAQ question", placeholder="What is the return policy?")
        if st.button("Search FAQ"):
            corpus = faqs[faqs.category.isin([category, "General"])]
            terms = [x.lower() for x in faq_question.split() if len(x) > 2]
            scored = [(sum((str(r.question)+" "+str(r.answer)).lower().count(w) for w in terms), r) for _,r in corpus.iterrows()]
            best = max(scored, key=lambda x:x[0]) if scored else (0,None)
            if best[0] > 0:
                st.success(best[1].answer)
                log_work("FAQ search completed", f"Question={faq_question}; FAQ={best[1].faq_id}")
            else:
                st.warning("No matching FAQ found. Please escalate to support.")
                log_work("FAQ search completed - no match", f"Question={faq_question}")

    with t4:
        to = st.text_input("To", str(customer.email))
        subject = st.text_input("Subject", f"Support request from {customer.customer_name}")
        body = st.text_area("Email Body", f"Hello Support Team,\n\nI need assistance with my order.\nCustomer: {customer.customer_name} ({customer.customer_id})\n\nRegards,\n{customer.customer_name}", height=160)
        st.caption("Demo mode: saves an escalation draft locally; it does not send an email.")
        if st.button("Confirm & Create Escalation"):
            path = ROOT / "escalations.csv"
            record = {"ticket_id":"TKT-"+uuid.uuid4().hex[:6].upper(),"created_at":datetime.now().isoformat(timespec="seconds"),"customer_id":customer.customer_id,"to":to,"subject":subject,"body":body,"status":"Draft"}
            pd.DataFrame([record]).to_csv(path, mode="a", header=not path.exists(), index=False)
            log_work("Email escalation created", f"{record['ticket_id']}; recipient={to}; subject={subject}")
            st.success(f"Saved {record['ticket_id']} to escalations.csv")

else:
    st.subheader("📊 Executive BI & Support Operations")
    sales = orders.merge(products, on="product_id", how="left")
    sales["revenue"] = sales.price_inr.fillna(0) * sales.quantity
    a,b,c,d,e = st.columns(5)
    a.metric("Total Orders", len(orders))
    b.metric("Revenue", f"₹{sales.revenue.sum():,.2f}")
    c.metric("Average Order", f"₹{sales.revenue.mean():,.2f}")
    d.metric("Cart Products", len(st.session_state.get("cart",{})))
    ep = ROOT / "escalations.csv"
    e.metric("Escalations", len(pd.read_csv(ep)) if ep.exists() else 0)
    left,right = st.columns(2)
    with left:
        st.markdown("#### Orders by Status")
        st.bar_chart(orders.status.value_counts())
    with right:
        st.markdown("#### Revenue by Category")
        st.bar_chart(sales.groupby("category").revenue.sum())
    st.markdown("#### Order Management")
    view = orders.merge(customers[["customer_id","customer_name"]],on="customer_id",how="left").merge(products[["product_id","product_name","category","price_inr"]],on="product_id",how="left")
    st.dataframe(view, use_container_width=True, hide_index=True)
    st.markdown("#### Work File — Task Steps")
    if WORK_FILE.exists():
        content = WORK_FILE.read_text(encoding="utf-8")
        st.text_area("Recorded work steps", content, height=260)
        st.download_button("Download work_file.txt", content, "work_file.txt", "text/plain")
    else:
        st.info("No tasks recorded yet. Completed actions will be appended here.")
    if st.button("Log Executive Dashboard Review"):
        log_work("Executive dashboard reviewed", f"Customer={customer.customer_name}; category={category}")
        st.success("Saved this step to work_file.txt. Refresh the page to view it.")
