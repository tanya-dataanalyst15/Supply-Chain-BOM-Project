"""Supply Chain & BOM interactive dashboard (all data is fictional).
Run locally:  streamlit run app.py
Works without MySQL. Reads from MySQL only if a [mysql] section exists in Streamlit secrets.
"""
import random
from datetime import date, timedelta

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

AS_OF = date(2026, 12, 1)   # "today" for this project
COLUMNS = {
    "suppliers": ["supplier_id", "supplier_name", "city"],
    "products": ["product_id", "product_name", "product_type", "unit_cost", "selling_price", "supplier_id"],
    "bom": ["bom_id", "product_id", "material_id", "quantity_required"],
    "inventory": ["product_id", "stock_qty", "reorder_level"],
    "purchase_orders": ["po_id", "supplier_id", "material_id", "quantity", "unit_price",
                        "order_date", "expected_date", "received_date"],
    "customers": ["customer_id", "customer_name", "city"],
    "sales_orders": ["so_id", "customer_id", "product_id", "quantity", "order_date"],
    "shipments": ["shipment_id", "so_id", "promised_date", "shipped_date", "delivered_date"],
}


def sample_data():
    """Same fictional data as the project notebook."""
    random.seed(7)                         # same random data on every run

    suppliers = [(1, "SteelCo", "Jamshedpur"), (2, "WoodWorks", "Nagpur"),     # (id, name, city)
                 (3, "RubberPlus", "Kochi"), (4, "FastenIt", "Ludhiana"),
                 (5, "ColourChem", "Vadodara"), (6, "FoamTex", "Surat")]

    # (id, name, type, unit_cost, selling_price, supplier_id)
    products = [(1, "Steel Tube (m)", "Raw", 120, None, 1), (2, "Steel Sheet (sqm)", "Raw", 450, None, 1),
                (3, "Plywood (sqm)", "Raw", 380, None, 2), (4, "Tyre", "Raw", 250, None, 3),
                (5, "Screw Pack", "Raw", 40, None, 4), (6, "Paint (litre)", "Raw", 220, None, 5),
                (7, "Foam Cushion", "Raw", 180, None, 6), (8, "Caster Wheel", "Raw", 45, None, 3),
                (101, "Bicycle", "Finished", None, 3200, None), (102, "Office Chair", "Finished", None, 2100, None),
                (103, "Study Table", "Finished", None, 2600, None), (104, "Storage Rack", "Finished", None, 3900, None)]

    recipes = {101: {1: 6, 4: 2, 5: 2, 6: 0.5},        # product: {material: quantity for one unit}
               102: {1: 3, 3: 0.5, 5: 1, 7: 2, 8: 5},
               103: {1: 4, 3: 1.5, 5: 2, 6: 0.3},
               104: {1: 8, 2: 3, 5: 3, 6: 1}}
    bom = []                                            # empty list for recipe rows
    for product_id, materials in recipes.items():       # go through each product
        for material_id, qty in materials.items():      # go through its materials
            bom.append((len(bom) + 1, product_id, material_id, qty))  # add one row

    # (product_id, stock_qty, reorder_level)
    inventory = [(1, 900, 500), (2, 80, 120), (3, 160, 100), (4, 70, 100), (5, 600, 200),
                 (6, 45, 60), (7, 210, 80), (8, 400, 150), (101, 25, 15), (102, 40, 20),
                 (103, 12, 15), (104, 18, 10)]

    lateness = {1: 0.2, 2: 0.35, 3: 0.45, 4: 0.1, 5: 0.25, 6: 0.15}  # chance a supplier is late
    purchase_orders = []                                # empty list
    for po_id in range(1, 241):                         # 240 purchase orders
        item = random.choice(products[:8])              # pick a raw material
        ordered = date(2026, 1, 1) + timedelta(days=random.randint(0, 320))  # order date
        expected = ordered + timedelta(days=random.randint(5, 15))           # expected arrival
        late = random.randint(1, 10) if random.random() < lateness[item[5]] else 0  # days late
        received = expected + timedelta(days=late)      # actual arrival
        if received >= AS_OF:                           # future arrival
            received = None                             # means not received yet
        price = round(item[3] * random.uniform(0.95, 1.08), 2)  # price changes a little
        purchase_orders.append((po_id, item[5], item[0], random.randint(50, 300),
                                price, ordered, expected, received))  # save the row

    customers = [(i, name, city) for i, (name, city) in enumerate(   # number the customers
        [("City Cycles", "Pune"), ("OfficeHub", "Bengaluru"), ("HomeStyle", "Delhi"),
         ("SchoolMart", "Jaipur"), ("RetailKing", "Mumbai"), ("UrbanDesk", "Hyderabad"),
         ("RackStore", "Chennai"), ("BigBazaar Traders", "Kolkata")], start=1)]

    sales_orders, shipments = [], []                    # two empty lists
    for so_id in range(1, 301):                         # 300 sales orders
        ordered = date(2026, 1, 1) + timedelta(days=random.randint(0, 325))  # order date
        sales_orders.append((so_id, random.randint(1, 8), random.randint(101, 104),
                             random.randint(1, 20), ordered))         # save the order
        promised = ordered + timedelta(days=7)          # we promise 7 days
        shipped = ordered + timedelta(days=random.randint(1, 5))      # dispatch date
        delivered = shipped + timedelta(days=random.randint(1, 5))    # arrival date
        shipments.append((so_id, so_id, promised, shipped if shipped < AS_OF else None,
                          delivered if delivered < AS_OF else None))  # NULL if in future

    tables = {"suppliers": suppliers, "products": products, "bom": bom, "inventory": inventory,
              "purchase_orders": purchase_orders, "customers": customers,
              "sales_orders": sales_orders, "shipments": shipments}   # parents come first
    return {name: pd.DataFrame(rows, columns=COLUMNS[name]) for name, rows in tables.items()}


def mysql_data(settings):
    """Read the eight tables created by the notebook."""
    import mysql.connector
    conn = mysql.connector.connect(**settings)
    try:
        cursor = conn.cursor()
        data = {}
        for name, columns in COLUMNS.items():
            cursor.execute(f"SELECT {', '.join(columns)} FROM {name}")
            data[name] = pd.DataFrame(cursor.fetchall(), columns=columns)
    finally:
        conn.close()
    return data


@st.cache_data(ttl=300)
def load_data():
    try:
        settings = dict(st.secrets["mysql"])
    except (KeyError, FileNotFoundError):    # no secrets: use built-in data
        settings = None
    data, source = (mysql_data(settings), "MySQL") if settings else (sample_data(), "built-in sample data")
    for table, column in [("products", "unit_cost"), ("products", "selling_price"), ("bom", "quantity_required"),
                          ("inventory", "stock_qty"), ("inventory", "reorder_level"),
                          ("purchase_orders", "unit_price")]:
        data[table][column] = data[table][column].astype(float)
    return data, source


# ------------------------------------------------------------ Page style
st.set_page_config(page_title="Supply Chain & BOM", page_icon="🏭", layout="wide")
st.markdown("""<style>
.header {background: linear-gradient(90deg, #0B1F3A, #0F766E); color: white;
         padding: 24px 28px; border-radius: 16px; margin-bottom: 16px;}
.header h1 {color: white; margin: 0; padding: 0; font-size: 30px;}
[data-testid="stMetric"] {border-top: 4px solid #0F766E;}
</style>
<div class="header"><h1>🏭 Supply Chain &amp; Bill of Materials Analytics</h1>
BCA Academic Project · Fictional data</div>""", unsafe_allow_html=True)

COLOURS = ["#0F766E", "#2563EB", "#F59E0B", "#DC2626", "#7C3AED", "#0891B2", "#65A30D", "#DB2777"]


def chart(place, figure):
    """Same size and spacing for every chart."""
    figure.update_layout(height=360, margin=dict(l=10, r=10, t=50, b=10), legend_title_text="")
    place.plotly_chart(figure)


def bar(place, table, x, y, title, **options):
    chart(place, px.bar(table, x=x, y=y, title=title, color_discrete_sequence=COLOURS, **options))


def donut(place, table, names_column, values, title, hole=0.5):
    chart(place, px.pie(table, names=names_column, values=values, hole=hole, title=title,
                        color_discrete_sequence=COLOURS))


def section(title, anchor):
    st.divider()
    st.subheader(title, anchor=anchor)


try:
    data, source = load_data()
except Exception as error:
    st.error(f"Could not load data: {error}")
    st.info("Check the [mysql] values in Streamlit secrets, or remove them to use sample data.")
    st.stop()

products, suppliers = data["products"], data["suppliers"]
names = products.set_index("product_id")["product_name"]
unit_cost = products.set_index("product_id")["unit_cost"]
finished = products[products["product_type"] == "Finished"]

# ------------------------------------------------------------ Sidebar
st.sidebar.markdown("### Go to\n[Overview](#overview) · [BOM](#bom) · [Products](#products) · "
                    "[Inventory](#inventory) · [Suppliers](#suppliers) · [Requirements](#requirements) · "
                    "[Cost](#cost) · [Demand](#demand) · [Reports](#reports)")
st.sidebar.header("Filters")
chosen_products = st.sidebar.multiselect("Finished product", finished["product_name"].tolist())
chosen_supplier = st.sidebar.selectbox("Supplier", ["All"] + suppliers["supplier_name"].tolist())
# Range covers both sales and purchase orders, so the default shows everything
all_dates = pd.to_datetime(pd.concat([data["sales_orders"]["order_date"], data["purchase_orders"]["order_date"]]))
first_day, last_day = all_dates.min().date(), all_dates.max().date()
dates = st.sidebar.date_input("Order date range", (first_day, last_day),
                              min_value=first_day, max_value=last_day)
start, end = (dates[0], dates[1]) if len(dates) == 2 else (first_day, last_day)
st.sidebar.caption("Product filter: sales, BOM and demand. Supplier filter: purchases and materials. "
                   "Stock is always the current stock.")

st.sidebar.header("Production plan")
defaults = {101: 50, 102: 30, 103: 20, 104: 10}


def reset_plan():
    for product_id, value in defaults.items():
        st.session_state[f"qty_{product_id}"] = value


for product_id in finished["product_id"]:
    st.session_state.setdefault(f"qty_{product_id}", defaults.get(product_id, 0))
plan = {product_id: st.sidebar.slider(names[product_id], 0, 200, key=f"qty_{product_id}")
        for product_id in finished["product_id"]}
st.sidebar.button("Reset plan", on_click=reset_plan)

# ------------------------------------------------------------ Prepare filtered data
product_ids = finished[finished["product_name"].isin(chosen_products or finished["product_name"])]["product_id"]
material_ids = products[products["product_type"] == "Raw"]["product_id"]
if chosen_supplier != "All":
    supplier_id = suppliers.loc[suppliers["supplier_name"] == chosen_supplier, "supplier_id"].iloc[0]
    material_ids = products.loc[products["supplier_id"] == supplier_id, "product_id"]

# BOM lines: cost of one material inside one product
bom = data["bom"][data["bom"]["product_id"].isin(product_ids)].copy()
bom["product"] = bom["product_id"].map(names)
bom["material"] = bom["material_id"].map(names)
bom["line_cost"] = bom["quantity_required"] * bom["material_id"].map(unit_cost)
full_unit_cost = (data["bom"]["quantity_required"] * data["bom"]["material_id"].map(unit_cost)
                  ).groupby(data["bom"]["product_id"]).sum()

# Sales orders with value, material cost and delivery status
sales = data["sales_orders"].merge(data["shipments"], on="so_id").merge(data["customers"], on="customer_id")
sales["order_date"] = pd.to_datetime(sales["order_date"])
sales = sales[sales["product_id"].isin(product_ids) & sales["order_date"].dt.date.between(start, end)].copy()
sales["product"] = sales["product_id"].map(names)
sales["revenue"] = sales["quantity"] * sales["product_id"].map(products.set_index("product_id")["selling_price"])
sales["material_cost"] = sales["quantity"] * sales["product_id"].map(full_unit_cost)
for column in ["promised_date", "delivered_date"]:
    sales[column] = pd.to_datetime(sales[column])
sales["delivery_status"] = np.select(
    [sales["delivered_date"].isna(), sales["delivered_date"] > sales["promised_date"]],
    ["In progress", "Late"], default="On time")
sales["month"] = sales["order_date"].dt.strftime("%Y-%m")

# Purchase orders
purchases = data["purchase_orders"].merge(suppliers[["supplier_id", "supplier_name"]], on="supplier_id")
for column in ["order_date", "expected_date", "received_date"]:
    purchases[column] = pd.to_datetime(purchases[column])
purchases = purchases[purchases["order_date"].dt.date.between(start, end)].copy()
if chosen_supplier != "All":
    purchases = purchases[purchases["supplier_name"] == chosen_supplier]
purchases["value"] = purchases["quantity"] * purchases["unit_price"]
purchases["month"] = purchases["order_date"].dt.strftime("%Y-%m")
due = purchases[purchases["expected_date"] < pd.Timestamp(AS_OF)].copy()
due["late"] = due["received_date"].isna() | (due["received_date"] > due["expected_date"])

# Inventory (raw materials and finished products)
inventory = data["inventory"].merge(products[["product_id", "product_name", "product_type", "unit_cost"]],
                                    on="product_id")
inventory["status"] = np.where(inventory["stock_qty"] < inventory["reorder_level"], "Reorder", "OK")
raw = inventory[inventory["product_id"].isin(material_ids)].copy()
raw["stock_value"] = raw["stock_qty"] * raw["unit_cost"]

# Material requirement for the production plan
need = data["bom"].copy()
need["required"] = need["quantity_required"] * need["product_id"].map(plan).fillna(0)
need = need.groupby("material_id", as_index=False)["required"].sum()
need = need.merge(data["inventory"], left_on="material_id", right_on="product_id")
need = need[need["material_id"].isin(material_ids)].copy()
need["material"] = need["material_id"].map(names)
need["shortage"] = np.maximum(need["required"] - need["stock_qty"], 0)
need["purchase_cost"] = need["shortage"] * need["material_id"].map(unit_cost)
need["material_cost"] = need["required"] * need["material_id"].map(unit_cost)

# Demand: material used by the filtered sales orders
units = sales.groupby("product_id")["quantity"].sum()
demand = bom.copy()
demand["demand"] = demand["quantity_required"] * demand["product_id"].map(units).fillna(0)
demand = demand.groupby("material_id", as_index=False)["demand"].sum()
demand = raw.merge(demand, left_on="product_id", right_on="material_id")
months = max(((end - start).days + 1) / 30.4, 1)
demand["monthly_demand"] = demand["demand"] / months
demand["months_of_cover"] = (demand["stock_qty"] / demand["monthly_demand"].replace(0, np.nan)).round(2)

if chosen_supplier != "All":
    st.info(f"Material views show only items supplied by {chosen_supplier}.")

# ------------------------------------------------------------ 1. Overview
st.subheader("Supply Chain Overview", anchor="overview")
delivered = sales[sales["delivery_status"] != "In progress"]
revenue = sales["revenue"].sum()
kpis = [
    ("Sales orders", f"{len(sales):,}"),
    ("Revenue", f"₹{revenue / 100000:,.2f} L"),
    ("Material cost of orders", f"₹{sales['material_cost'].sum() / 100000:,.2f} L"),
    ("Material margin", f"{100 * (revenue - sales['material_cost'].sum()) / revenue:.1f}%" if revenue else "n/a"),
    ("Supplier on-time", f"{100 * (1 - due['late'].mean()):.1f}%" if len(due) else "n/a"),
    ("Customer on-time", f"{100 * (delivered['delivery_status'] == 'On time').mean():.1f}%"
     if len(delivered) else "n/a"),
    ("Orders delivered", f"{100 * len(delivered) / len(sales):.1f}%" if len(sales) else "n/a"),
    ("Raw stock value", f"₹{raw['stock_value'].sum() / 100000:,.2f} L"),
]
for place, (label, value) in zip(st.columns(4) + st.columns(4), kpis):
    place.metric(label, value, border=True)

left, right = st.columns(2)
monthly = sales.groupby("month", as_index=False)[["quantity", "revenue", "material_cost"]].sum()
chart(left, px.line(monthly, x="month", y="quantity", markers=True, title="Monthly Units Ordered",
                    color_discrete_sequence=COLOURS))
donut(right, sales["delivery_status"].value_counts().reset_index(), "delivery_status", "count",
      "Delivery Status")

# ------------------------------------------------------------ 2. BOM
section("BOM Analysis", "bom")
left, right = st.columns(2)
bar(left, bom, "product", "line_cost", "Material Cost inside One Unit (₹)", color="material")
bar(right, bom.groupby("material", as_index=False)["product"].count(), "material", "product",
    "Number of Products Using Each Material", labels={"product": "products"})

# ------------------------------------------------------------ 3. Products
section("Product-wise Analysis", "products")
by_product = sales.groupby("product", as_index=False)[["quantity", "revenue", "material_cost"]].sum()
by_product["margin"] = by_product["revenue"] - by_product["material_cost"]
left, right = st.columns(2)
bar(left, by_product, "product", ["revenue", "material_cost"], "Revenue vs Material Cost", barmode="group")
donut(right, by_product, "product", "quantity", "Share of Units Ordered", hole=0)

# ------------------------------------------------------------ 4. Inventory
section("Inventory Analysis", "inventory")
left, right = st.columns(2)
bar(left, raw, "product_name", ["stock_qty", "reorder_level"],
    "Stock vs Reorder Level (units differ)", barmode="group")
donut(right, raw, "product_name", "stock_value", "Raw Material Stock Value")

# ------------------------------------------------------------ 5. Suppliers
section("Supplier Performance", "suppliers")
performance = due.groupby("supplier_name", as_index=False).agg(orders_due=("po_id", "count"),
                                                              late_orders=("late", "sum"))
performance["on_time_pct"] = (100 * (1 - performance["late_orders"] / performance["orders_due"])).round(1)
left, right = st.columns(2)
bar(left, performance, "supplier_name", "on_time_pct", "Supplier On-Time %", range_y=[0, 100])
donut(right, purchases.groupby("supplier_name", as_index=False)["value"].sum(),
      "supplier_name", "value", "Purchase Value by Supplier")

# ------------------------------------------------------------ 6. Requirements
section("Material Requirements (production plan)", "requirements")
left, right = st.columns(2)
bar(left, need, "material", ["required", "stock_qty"], "Required vs In Stock (units differ)",
    barmode="group")
bar(right, need, "material", "purchase_cost", "Cost to Buy the Shortage (₹)")
short = need[need["shortage"] > 0]
if st.button("Check if this plan can be produced"):
    if short.empty:
        st.success("Yes. Current stock covers the materials shown.")
    else:
        st.warning("No. Buy first: " + ", ".join(
            f"{row.material} ({row.shortage:g})" for row in short.itertuples()))

# ------------------------------------------------------------ 7. Cost
section("Cost Analysis", "cost")
a, b, c = st.columns(3)
a.metric("Plan material cost", f"₹{need['material_cost'].sum():,.0f}", border=True)
b.metric("Materials short", len(short), border=True)
c.metric("Cost to buy shortage", f"₹{need['purchase_cost'].sum():,.0f}", border=True)
left, right = st.columns(2)
chart(left, px.line(monthly, x="month", y=["revenue", "material_cost"], markers=True,
                    title="Monthly Revenue vs Material Cost", color_discrete_sequence=COLOURS))
chart(right, px.line(purchases.groupby("month", as_index=False)["value"].sum(), x="month", y="value",
                     markers=True, title="Monthly Purchase Spending", color_discrete_sequence=COLOURS[1:]))

# ------------------------------------------------------------ 8. Stock and demand
section("Stock and Demand Analysis", "demand")
st.caption("Months of cover = current stock ÷ average monthly material demand in the selected dates. "
           "It is an estimate from past orders, not a forecast.")
left, right = st.columns(2)
bar(left, demand, "product_name", ["stock_qty", "monthly_demand"],
    "Current Stock vs Monthly Demand (units differ)", barmode="group")
bar(right, demand.sort_values("months_of_cover"), "product_name", "months_of_cover", "Months of Cover")

# ------------------------------------------------------------ 9. Reports
section("Search and Download Reports", "reports")
customers = sales.groupby("customer_name", as_index=False)[
    ["quantity", "revenue"]].sum().sort_values("revenue", ascending=False)
reports = {
    "Material requirement": need[["material", "required", "stock_qty", "shortage", "purchase_cost"]],
    "Bill of materials": bom[["product", "material", "quantity_required", "line_cost"]],
    "Product summary": by_product,
    "Inventory": inventory[["product_name", "product_type", "stock_qty", "reorder_level", "status"]],
    "Supplier performance": performance,
    "Customer sales": customers,
    "Stock and demand": demand[["product_name", "stock_qty", "monthly_demand", "months_of_cover"]],
    "Sales orders": sales[["so_id", "order_date", "customer_name", "product", "quantity", "revenue",
                           "delivery_status"]],
    "Purchase orders": purchases[["po_id", "supplier_name", "order_date", "expected_date",
                                  "received_date", "value"]],
}
left, right = st.columns(2)
report_name = left.selectbox("Report", list(reports))
search = right.text_input("Search in this report")
report = reports[report_name]
if search:
    matches = report.astype(str).apply(lambda column: column.str.contains(search, case=False, regex=False))
    report = report[matches.any(axis=1)]
st.dataframe(report, hide_index=True, height=380)
st.download_button("Download this report (CSV)", report.to_csv(index=False),
                   f"{report_name.lower().replace(' ', '_')}.csv", "text/csv")
st.caption(f"Data source: {source}. Project date: {AS_OF:%d %b %Y}.")
