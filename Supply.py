"""
To run the file in local server:
- Activate your environment for Streamlit
- Run -> python -m streamlit run Supply.py
"""

import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path
import kagglehub

@st.cache_data
# Data load
def load_data():
    try:
        dataco = Path(kagglehub.dataset_download('shashwatwork/dataco-smart-supply-chain-for-big-data-analysis'))
        data = pd.read_csv(dataco / 'DataCoSupplyChainDataset.csv', encoding='latin-1',parse_dates=["order date (DateOrders)","shipping date (DateOrders)"])

    except (pd.errors.EmptyDataError, pd.errors.ParserError, UnicodeDecodeError,):
            st.error("Could not read the file. Please upload a valid CSV file")
            st.stop()
    cols_drop = ["Customer Email","Customer Fname","Customer Lname","Customer Password","Product Description","Product Image", "Product Status"]
    data.drop(columns=cols_drop,inplace=True)
    data.rename(columns= {"order date (DateOrders)":"Order date/t","shipping date (DateOrders)":"Shipping date/t"},inplace=True)
    col_clean = ["Type","Category Name","Customer City","Customer Country","Customer Segment","Customer State","Customer Street",
                 "Department Name","Market","Order City","Order Country","Order Region","Order State","Order Status","Product Name"]
    for col in col_clean:
        data[col] = data[col].str.strip().str.title()
    col_na = ["Customer Zipcode","Order Zipcode"]
    for col in col_na:
        data[col] = data[col].fillna(value = 0)
    data["Delay_days"] = data["Days for shipping (real)"] - data["Days for shipment (scheduled)"]
    
    data.rename(columns= {"order date (DateOrders)":"Order date/t","shipping date (DateOrders)":"Shipping date/t"},inplace=True)
    data["Shipping date"] =pd.to_datetime(data["Shipping date/t"]).dt.date
    data["Order date"] = pd.to_datetime(data["Order date/t"]).dt.date

    late = data.loc[data["Late_delivery_risk"] ==1]
    late_loss = data.loc[(data["Late_delivery_risk"] ==1) & (data["Benefit per order"]<0)]
    return data, late, late_loss

def selection(data, region, shipping, department, status):
    # Same filter definition as below
    return data.loc[
        data["Market"].isin(region)
        & data["Shipping Mode"].isin(shipping)
        & data ["Department Name"].isin(department)
        & data["Order Status"].isin(status)].copy()

def cal_kpis(view,view_late, view_late_loss):
    # Numeric values. Format later in display
    total_orders = int(view["Type"].count())
    late_orders = int(view_late["Type"].count())
    late_loss_orders = int(view_late_loss["Type"].count())
    perc_late = float(view_late["Type"].count() / view["Type"].count())
    perc_late_loss_late = float(view_late_loss["Type"].count() / view_late["Type"].count())
    perc_late_loss_total = float(view_late_loss["Type"].count() / view["Type"].count())
    total_sales = float(view["Sales"].sum())
    total_benef = float(view["Benefit per order"].sum())
    total_benef_late = float(view_late["Benefit per order"].sum())
    perc_benef_late = float(view_late["Benefit per order"].sum() / view["Benefit per order"].sum())
    total_loss = float(view_late_loss["Benefit per order"].sum())
    
    return {"total": total_orders,"late_orders": late_orders, "perc_late": perc_late,"late_loss_orders":late_loss_orders,"perc_loss_late":perc_late_loss_late,"perc_loss_total":perc_late_loss_total,
            "sales":total_sales,"profit":total_benef,"profit_late":total_benef_late,"perc_profit_late":perc_benef_late,"loss":total_loss}


def market_chart(frame, var1, var2, var3, title):
    group = frame.groupby([var1,var3,var2]).agg(Count = ("Type", "count"),Profit = ("Benefit per order", "sum")).sort_values(by = var2, ascending=False).reset_index() # TODO: Complete this
    fig = px.scatter(group, y=var1, x="Profit", color = var2, hover_data= ["Count",var3],title = title)
    return st.plotly_chart(fig)

def date_chart(frame, var1, var2, var3, title):
    group = frame.groupby([var1,var3,var2]).agg(Count = ("Type", "count"),Profit = ("Benefit per order", "sum")).reset_index() # TODO: Complete this
    fig2 = px.scatter(group, x=var1, y="Profit", color = var2, hover_data= ["Count", var3],title = title)
    return st.plotly_chart(fig2)

def supply_chart(frame, var1, var2, var3, title):
    group = frame.groupby([var1,var3,var2]).agg(Count = ("Type", "count"),Profit = ("Benefit per order", "sum")).sort_values(by = var2, ascending =False).reset_index() # TODO: Complete this
    fig3 =  px.bar(group, x=var1, y="Profit", color = var2, hover_data= ["Count", var3],title = title)
    return st.plotly_chart(fig3)

def main():
    st.set_page_config(page_title = "DataCoGlobal",layout = "wide")
    st.logo(image = ":material/package:")
    st.header("DataCo Global - Supply Chain Analysis")
#Load data
    data, late, late_loss = load_data()

    st.text(f"Orders made between {data["Order date"].min()} and {data["Order date"].max()}")
    st.text(f"Orders to {len(data["Order Country"].unique()):,d} countries")

    #Filter options
    all_regions = sorted(data["Market"].unique())
    all_shipping = sorted(data["Shipping Mode"].unique())
    all_department = sorted(data["Department Name"].unique())
    all_status = sorted(data["Order Status"].unique())

    #Session state
    if "applied" not in st.session_state:
        st.session_state.applied = (all_regions, all_shipping, all_department, all_status)
        
    with st.expander("Information and definitions:"):
        st.write("Supply Chain Analysis - Orders & Profits")
        st.write("- Total orders calculated as count of all orders")
        st.write("- Late orders: Orders where the actual shipping date is later than the scheduled delivery date")
        st.write("- Unprofitable orders: Orders with negative benefit")

    #Sidebar filters
    with st.sidebar.form("Filters"):
        st.subheader("Filters:")
        region = st.multiselect("Regions",all_regions,default =all_regions)
        shipping = st.multiselect("Shipping mode",all_shipping,default =all_shipping)
        department = st.multiselect("Department Name",all_department,default =all_department)
        status = st.multiselect("Order Status",all_status,default =all_status)
        submitted = st.form_submit_button("Apply all filters")
        
    if submitted:
        st.session_state.applied = (region, shipping, department, status)

    region, shipping, department, status = st.session_state.applied

    view = selection(data, region, shipping, department, status)
    view_late = selection(late, region, shipping, department, status)
    view_late_loss = selection(late_loss, region, shipping, department, status)
    
    if view.empty:
        st.warning("No orders or no filters selected")
        st.stop()

#KPIs cards
    kpis =cal_kpis(view,view_late,view_late_loss)
    first,second,third = st.columns(3)
    first.metric("Total number of orders", f"{kpis["total"]:,d}",icon= "📦")
    second.metric("Total late orders", f"{kpis["late_orders"]:,d}",delta = f"{kpis["perc_late"]*100:,.2f}% of total orders", delta_color = "off", delta_arrow = "off")
    third.metric("Total late orders where we loss money",f"{kpis["late_loss_orders"]:,d}", icon = "🔴",delta = f"{kpis["perc_loss_total"]*100:,.2f}% of total orders", delta_color = "off", delta_arrow = "off")
    
    four,five,six = st.columns(3)
    four.metric("Total sales", f"{kpis["sales"]:,.0f}",icon = "💸")
    five.metric("Total profit",f"{kpis["profit"]:,.0f}",delta = f"{kpis["profit_late"]:,.0f} are from late orders ({kpis["perc_profit_late"]*100:,.2f}%)", delta_color = "off", delta_arrow = "off")
    six.metric("Total losses in late orders",f"{kpis["loss"]:,.0f}",icon = "🔴" )

    st.divider()
    st.write("Focus on: Orders going late and lossing money")

#Graphs and details tabs
    overview, details = st.tabs(["Overview", "Details"])

    with overview:
        left,right = st.columns(2)
        left.st.plotly_chart(market_chart(view_late_loss,"Order Region","Market","Department Name","Benefit/Loss per Region"), width = "stretch")

        right.st.plotly_chart(market_chart(view_late_loss,"Order Country","Market","Department Name","Benefit/Loss per Order Country"),width = "stretch")
        
        container = st.container(border = False)
        container.st.plotly_chart(date_chart(view_late_loss,"Order date","Order Country","Department Name","Orders by Order country"))
        
        container = st.container(border = False)
        container.st.plotly_chart(supply_chart(view_late_loss,"Shipping Mode","Delay_days","Department Name", "Orders by Shipping Mode and delay"))
        
        container = st.container(border = False)
        container.st.plotly_chart(supply_chart(view_late_loss,"Customer Segment","Delay_days","Department Name", "Orders by Customer Segment and delay"))
            
            
    with details:
        det = view_late_loss.drop(columns =["Latitude","Longitude","Order Item Cardprod Id","Order date", "Shipping date","Order Zipcode","Order Profit Per Order"])
        st.dataframe(det,hide_index = True)

if __name__ == "__main__":
    main()
