import streamlit as st
import pandas as pd
import plotly.express as px
import streamlit.components.v1 as components
from datetime import datetime

# --- 1. ตั้งค่าหน้าเว็บ ---
st.set_page_config(page_title="Bangkok Airways Component Tracker", layout="wide")

# ==========================================
# 🔴 ลิงก์ของคุณ
# ==========================================
SHEET_URL = "https://docs.google.com/spreadsheets/d/e/2PACX-1vTz1rldEVq2bUlZT6RHwQzmUDCOLEaHFfyyposVcZosoLMnowgJZWRMOb8_eIXZFzVu3YlZvzdiaJ0Z/pub?gid=529676428&single=true&output=csv"
FORM_URL = "https://docs.google.com/forms/d/e/1FAIpQLSejfUq-SOuq82f0Mz0gtTZn2KYk0jR7w3LKrLaceOCB2MfRNw/viewform?embedded=true"

# ==========================================
# ✈️ ตั้งค่าฝูงบิน
# ==========================================
FLEET_CONFIG = {
    "Airbus A319/A320": [
        "HS-PGY", "HS-PPB", "HS-PGN", "HS-PGX", "HS-PPC", 
        "HS-PPT", "HS-PPE", "HS-PPF", "HS-PGZ", "HS-PGL"
    ],
    "ATR 72-600": [
        "HS-PZA", "HS-PZB", "HS-PZC", "HS-PZD", "HS-PZE", 
        "HS-PZF", "HS-PZG", "HS-PZH"
    ]
}

# --- 2. Load & Process ---
@st.cache_data(ttl=10)
def load_and_process_data():
    status_msg = []
    # ชื่อคอลัมน์ใหม่ที่ต้องการ
    new_cols = ['Date', 'Aircraft', 'Position', 'SN_In', 'Note', 'WO', 'Requested Work', 'Performed Work']
    df = pd.DataFrame(columns=new_cols)
    
    try:
        df_sheet = pd.read_csv(SHEET_URL)
        
        if len(df_sheet.columns) >= 6:
            main_data = df_sheet.iloc[:, 1:6].copy()
            main_data.columns = ['Date', 'Aircraft', 'Position', 'SN_In', 'Note']
            
            if len(df_sheet.columns) >= 9:
                extra_data = df_sheet.iloc[:, 6:9].copy()
                # 🔥 เปลี่ยนชื่อคอลัมน์ตรงนี้ตามคำขอ
                extra_data.columns = ['WO', 'Requested Work', 'Performed Work']
                df_sheet = pd.concat([main_data, extra_data], axis=1)
            else:
                df_sheet = main_data
                df_sheet['WO'] = "-"
                df_sheet['Requested Work'] = "-"
                df_sheet['Performed Work'] = "-"
            
            # Cleaning
            df_sheet['Position'] = df_sheet['Position'].astype(str).str.upper().str.strip().str.replace('#', ' ', regex=False)
            df_sheet['Aircraft'] = df_sheet['Aircraft'].astype(str).str.upper().str.strip().str.replace('“', '', regex=False).str.replace('"', '', regex=False)
            
            # Auto-Fix HS-
            df_sheet['Aircraft'] = df_sheet['Aircraft'].apply(lambda x: f"HS-{x}" if len(x) == 3 and x != "NAN" else x)
            
            # Date Parsing
            df_sheet['Date'] = pd.to_datetime(df_sheet['Date'], dayfirst=True, errors='coerce')
            valid_rows = df_sheet.dropna(subset=['Date'])
            
            status_msg.append(f"✅ Data loaded: {len(valid_rows)} rows")
            df = valid_rows
        else:
            status_msg.append("⚠️ Columns mismatch.")
            
    except Exception as e:
        status_msg.append(f"❌ Error: {str(e)}")

    if df.empty:
        return df, status_msg

    df = df.fillna("-")
    df = df.sort_values(by=['Aircraft', 'Position', 'Date']).reset_index(drop=True)
    df['Finish'] = df.groupby(['Aircraft', 'Position'])['Date'].shift(-1)
    df['Finish'] = df['Finish'].fillna(pd.Timestamp.now())
    
    return df, status_msg

# --- 3. Display ---
st.title("✈️ Fleet Maintenance Tracker")

df, status_log = load_and_process_data()

# ==========================================
# 🧭 SIDEBAR
# ==========================================
st.sidebar.header("🛫 Fleet Selection")
selected_fleet_type = st.sidebar.radio("Choose Fleet:", ["Airbus A319/A320", "ATR 72-600"])
fleet_aircrafts = FLEET_CONFIG.get(selected_fleet_type, [])

st.sidebar.divider()
st.sidebar.header("🔍 Filters")

if df.empty:
    st.sidebar.warning("No Data Found")
    available_aircrafts = []
else:
    available_aircrafts = sorted([ac for ac in df['Aircraft'].unique() if ac in fleet_aircrafts])
    if not available_aircrafts:
        selected_aircraft = []
    else:
        selected_aircraft = st.sidebar.multiselect(f"Select {selected_fleet_type}", options=available_aircrafts, default=available_aircrafts)

    fleet_df = df[df['Aircraft'].isin(fleet_aircrafts)]
    
    all_positions = sorted(fleet_df['Position'].unique())
    selected_position = st.sidebar.multiselect("Select Component/Position", options=all_positions, default=[])

    if selected_position:
        sn_source_df = fleet_df[fleet_df['Position'].isin(selected_position)]
    else:
        sn_source_df = fleet_df

    all_sns = sorted(sn_source_df[sn_source_df['SN_In'] != "-"]['SN_In'].unique()) 
    selected_sn = st.sidebar.multiselect("Select S/N", options=all_sns, default=[])

if st.sidebar.button("🔄 Reload Data"):
    st.cache_data.clear()
    st.rerun()

# ==========================================
# 📊 MAIN DASHBOARD
# ==========================================
with st.expander("📝 คลิกเพื่อกรอกข้อมูลใหม่ (WO, Requested, Performed)", expanded=False):
    components.iframe(FORM_URL, height=600, scrolling=True)

if not df.empty:
    # Filter Logic
    filtered_df = df.copy()
    filtered_df = filtered_df[filtered_df['Aircraft'].isin(fleet_aircrafts)]
    if 'selected_aircraft' in locals() and selected_aircraft:
        filtered_df = filtered_df[filtered_df['Aircraft'].isin(selected_aircraft)]
    if 'selected_position' in locals() and selected_position:
        filtered_df = filtered_df[filtered_df['Position'].isin(selected_position)]
    if 'selected_sn' in locals() and selected_sn:
        filtered_df = filtered_df[filtered_df['SN_In'].isin(selected_sn)]

    col1, col2 = st.columns([3, 1])
    with col1:
        st.markdown(f"### 📂 {selected_fleet_type} Dashboard")
    with col2:
        st.caption(f"Total Records: {len(filtered_df)}")

    if not filtered_df.empty:
        # สร้าง Index เพื่อใช้ในการ map ข้อมูลกลับตอนคลิก
        filtered_df = filtered_df.reset_index(drop=True)
        
        tab1, tab2 = st.tabs(["✈️ Aircraft View", "📦 Component View"])
        
        # 🔥 HOVER DATA: ลบ Requested/Performed ออกตามคำขอ เหลือแค่ WO
        hover_cols = ["Aircraft", "Position", "Date", "SN_In", "WO"]

        # --- TAB 1: AIRCRAFT VIEW ---
        with tab1:
            filtered_df['Y_Label'] = filtered_df['Aircraft'] + " [" + filtered_df['Position'] + "]"
            
            fig1 = px.timeline(
                filtered_df, x_start="Date", x_end="Finish", y="Y_Label", 
                color="SN_In", text="SN_In", hover_data=hover_cols,
                title="Aircraft Timeline (Click bar to view details)"
            )
            fig1.update_yaxes(autorange="reversed", title="Aircraft Position")
            fig1.update_traces(textposition='inside', insidetextanchor='middle')
            fig1.update_layout(height=max(400, len(filtered_df) * 40), xaxis_title="Timeline")
            
            # 🔥 CLICK EVENT: จับการกดที่กราฟ
            event1 = st.plotly_chart(fig1, use_container_width=True, on_select="rerun", selection_mode="points")

        # --- TAB 2: COMPONENT VIEW ---
        with tab2:
            df_comp = filtered_df[~filtered_df['SN_In'].isin(['-', 'nan', 'None', 'Unknown'])].copy()
            if not df_comp.empty:
                df_comp = df_comp.sort_values(by=['SN_In', 'Date'])
                df_comp = df_comp.reset_index(drop=True) # Reset index for mapping
                
                fig2 = px.timeline(
                    df_comp, x_start="Date", x_end="Finish", y="SN_In", 
                    color="Aircraft", text="Position", hover_data=hover_cols,
                )
                fig2.update_yaxes(categoryorder='category ascending', title="Serial Number")
                fig2.update_traces(textposition='inside', insidetextanchor='middle')
                fig2.update_layout(height=max(400, len(df_comp) * 40), xaxis_title="Timeline")
                
                event2 = st.plotly_chart(fig2, use_container_width=True, on_select="rerun", selection_mode="points")
            else:
                event2 = None
                st.info("No Component Data")

        # ==========================================
        # 📋 LOGIC: คลิกแล้วตารางเด้ง (Filter Table)
        # ==========================================
        
        # เช็คว่ามีการคลิกที่ Tab ไหนไหม
        selected_indices = []
        target_df = filtered_df # Default คือโชว์ทั้งหมด
        
        # ถ้าคลิกที่ Tab 1
        if event1 and len(event1.selection.points) > 0:
            selected_indices = [p.point_index for p in event1.selection.points]
            target_df = filtered_df.iloc[selected_indices]
            st.success(f"📌 คุณเลือกรายการ: {target_df['Aircraft'].iloc[0]} - {target_df['Position'].iloc[0]}")
            
        # ถ้าคลิกที่ Tab 2
        elif event2 and len(event2.selection.points) > 0:
            # ต้องระวัง Tab 2 ใช้ df_comp ไม่ใช่ filtered_df ตัวหลัก
            if 'df_comp' in locals():
                selected_indices = [p.point_index for p in event2.selection.points]
                target_df = df_comp.iloc[selected_indices]
                st.success(f"📌 คุณเลือกรายการ S/N: {target_df['SN_In'].iloc[0]}")

        # แสดงตาราง (ถ้าคลิก มันจะเหลือแถวเดียว ถ้าไม่คลิก ก็โชว์หมด)
        with st.expander("📄 ข้อมูล Work Order (Requested / Performed Work)", expanded=True):
            df_show = target_df.copy()
            df_show['Date'] = df_show['Date'].dt.strftime('%d/%m/%Y')
            df_show['Finish'] = df_show['Finish'].dt.strftime('%d/%m/%Y')
            
            # เรียงคอลัมน์ใหม่ตามต้องการ
            cols = ['Date', 'Aircraft', 'Position', 'SN_In', 'WO', 'Requested Work', 'Performed Work', 'Note']
            st.dataframe(
                df_show[cols].sort_values(by='Date', ascending=False), 
                use_container_width=True,
                hide_index=True
            )
            
            # ถ้ามีการเลือก (คลิก) ให้ปุ่ม Reset โผล่มา
            if len(target_df) < len(filtered_df):
                if st.button("🔙 แสดงทั้งหมด (Clear Selection)"):
                    st.rerun()

    else:
        st.info("No data found matching filters.")
