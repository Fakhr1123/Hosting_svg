import streamlit as st
import os
import pandas as pd
from st_aggrid import AgGrid, GridOptionsBuilder
from streamlit_option_menu import option_menu
import re
import traceback
from datetime import datetime, timedelta
###CSS
st.set_page_config(layout="wide")
###CSS
st.markdown(
    """
    <style>
    [data-testid="stToolbar"] {
        visibility: hidden;
        height: 0%;
        position: fixed;
    }
    [data-testid="stDecoration"] {
        visibility: hidden;
        height: 0%;
        position: fixed;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown("""
<style>
div.stButton > button[kind="primary"] {
    background-color: #d93025;
    border-color: #d93025;
    color: white;
}
div.stButton > button[kind="primary"]:hover {
    background-color: #b3261e;
    border-color: #b3261e;
    color: white;
}
</style>
""", unsafe_allow_html=True)

###Python
selected = option_menu(
    menu_title="Menu",
    options=["Tabel Pivot Pending Claims", "Visualisasi Data Pending"],
    menu_icon="display",
        icons=[        
        "bar-chart-line",          
        "box-arrow-up"       
    ],
    default_index=0,
    orientation="vertical"
)
##########
if selected == "Visualisasi Data Pending":

    svg_files = {"Grafik Performa Aging> 30H (Cashless)":"grafik claim monitoring (1).svg",
        "Provider All Pending> 5 Claim dan Pending Aging> 15H":"grafik claim monitoring (2).svg",
        "Grafik All Pending Aging Tertinggi by PAYOR":"grafik claim monitoring (3).svg",
        "Grafik Top 20 All Pending":"grafik claim monitoring (4).svg"}
    
    
    def render_svg(file_path):
        # Mengecek apakah file ada
        if os.path.exists(file_path):
            with open(file_path, "r", encoding="utf-8") as f:
                svg_content = f.read()
                svg_content = re.sub(r'(<svg[^>]*?)\s+width="[^"]*"', r"\1", svg_content, count=1)
                svg_content = re.sub(r'(<svg[^>]*?)\s+height="[^"]*"', r"\1", svg_content, count=1)
                svg_content = svg_content.replace("<svg ", '<svg style="width: 100%; height: auto; display: block;" ', 1)
            st.markdown(svg_content, unsafe_allow_html=True)
        else:
            st.error(f"File tidak ditemukan: {file_path}")
    
    st.title("Grafik Claim Monitoring")
    
    # Membuat dropdown menu
    pilihan_baru = st.selectbox("Pilih Visualisasi:", list(svg_files.keys()))    
    pilihan_asli = svg_files[pilihan_baru]
    # Render SVG yang dipilih
    render_svg(pilihan_asli)
###################
if selected == "Tabel Pivot Pending Claims":
    import io, os
    from cryptography.fernet import Fernet
    from datetime import datetime, timedelta
    tanggal_kemarin = (datetime.now() - timedelta(days=1)).strftime("%d %B %Y")
    st.title(f"Pivot Pending Claims update-{tanggal_kemarin}")

    base_dir = os.path.dirname(os.path.abspath(__file__))
   
    @st.cache_data(ttl=1380)
    def muat_file_enc(nama_file):
        path_file = os.path.join(base_dir, nama_file)
        with open (path_file, "rb") as f:
            encrypted_data = f.read()
            
        error_log = []
        for i in range(1, 11):
            key = st.secrets.get(f"EXCEL_RAHASIOOI_KEY_{i}")
            if not key:
                error_log.append(f"Key {i}: Kosong/tidak ditemukan di Secrets")
                continue
            try:
                cipher = Fernet(key.strip().encode())
                decrypted_data = cipher.decrypt(encrypted_data)
                return pd.read_excel(io.BytesIO(decrypted_data))
            except Exception as e:
                error_log.append(f"Key {i}: {type(e).__name__} - {e}")
        
        raise ValueError(" | ".join(error_log))

#################        
    kategori_map = { 
        1: "1 - Pivot Aging Dokumen yang Belum Diterima (Cashless)",
        2: "2 - Pivot Aging Reimburse yang Pending",
        3: "3 - Pivot Aging untuk Reimburse yang Belum Selesai payment/ Status 58",
        4: "4 - Pivot Aging Allianz/Allisya yang belum Selesai payment/ Status 58",
        5: "5 - Pivot Aging Belum 58 All Payor"
    }

    pilihan = st.selectbox(
        "Pilih Pivot Pending",
        options = list(kategori_map.keys()),
        format_func = lambda x: kategori_map[x],
    )
    st.info(f"Pivot Aging: **{kategori_map[pilihan]}**")

    kolom_aging_map = {
        1 : "Aging Group",
        2 : "Aging Group_r",
        3 : "Aging Group_r",
        4 : "Aging Group Allianz",
        5 : "Aging Group Allianz"
    }
    
    Aging_map = {
        1: "Aging",
        2: "Aging_r",
        3: "Aging_r"
    }
    
    for prefix, judul in [("pv_pending", "Pivot Table")]:
        nama_file = f"{prefix}_{pilihan}.enc"
        st.subheader(f"{judul}-{kategori_map[pilihan]}")
        kolom_aging = kolom_aging_map.get(pilihan, "Aging Group")
        nilai_total = None
        
        try:
            df_pivot = muat_file_enc(nama_file).copy()
            df_pivot.columns = df_pivot.columns.str.strip()
            df_pivot.rename(columns={"Claims ID": "Total Pending"}, inplace = True)
            
            if "Total Pending" in df_pivot.columns:
                df_pivot["Total Pending"] = pd.to_numeric(df_pivot["Total Pending"].astype(str).str.strip(), errors="coerce")
                
            nilai_total = df_pivot.loc[df_pivot[kolom_aging].astype(str).str.strip()=="Total", "Total Pending"].dropna()
            
            if not nilai_total.empty:
                nilai_total  = int(nilai_total.iloc[0])
    
            st.success(f"✅Total claim Pending **{kategori_map[pilihan]}** sebanyak ({nilai_total} claim)")
#################################################
            gb_pt = GridOptionsBuilder.from_dataframe(df_pivot)
            gb_pt.configure_default_column(filter="agSetColumnFilter", floatingFilter=True, resizable=True)
        
            # Terapkan filter angka khusus untuk Claims ID
            if "Total Pending" in df_pivot.columns:
                gb_pt.configure_column(
                    "Total Pending",
                    filter="agSetColumnFilter",
                    resizable = True
                )
        
            gb_pt.configure_pagination(paginationAutoPageSize=False, paginationPageSize=20)
            gridOptions_pt = gb_pt.build()
    
            grid_response = AgGrid(
                df_pivot,
                gridOptions=gridOptions_pt,
                fit_columns_on_grid_load=False,
                height=650,
                use_container_width=True,
                key=f"grid_v2_{nama_file}",  # Ubah key sedikit jika browser masih menyimpan state lama
                enable_enterprise_modules=True,
                data_return_mode="FILTERED_AND_SORTED",
            )
        except Exception as e:
            st.error(f"Gagal memuat {nama_file}: {e}")

##################################### yang ditambahkan
        path_file = os.path.join(base_dir, nama_file)
        if os.path.exists(path_file):
            mtime = os.path.getmtime(path_file)
            dt_wib = (datetime.utcfromtimestamp(mtime)+timedelta(hours=7)).strftime("%d %B %Y %H:%M WIB")
            st.warning(f"Minimal Update sebelum jam 12, jika data masih sama itu belum update.  \nUpdate terbaru/ rebooting 🔄: {dt_wib}")
####################################
        def muat_data_pending_all():
            list_df = []
            for i in range(1, 4):
                prefix=kategori_map[i]
                nama_file = f"patient_pending_{i}.enc"
                df_temp = muat_file_enc(nama_file).copy()
                kolom_aging_i = kolom_aging_map.get(i, "Aging Group")
                kolom_aging_j = Aging_map.get(i, "Aging")
                df_temp.rename(columns={kolom_aging_j:"Aging", kolom_aging_i:"Aging Group"}, inplace=True)
                list_df.append(df_temp)
                
            df_copy_data = pd.concat(list_df, ignore_index = True)
            if df_copy_data["Aging"].between(40,90, inclusive="both").any(): 
                aging_max=df_copy_data[df_copy_data["Aging"].between(40,90, inclusive="both")].sort_values(by = "Aging", ascending = False, ignore_index=True)
                aging_max.index = aging_max.index+1
                return aging_max 
            return pd.Dataframe()
            
        
        @st.dialog("Aging Mendekati 90 H", width = "large")    
        def popupwarning(datadf):
            st.warning("Perhatian")
            st.dataframe(datadf)
            if st.button("OK", type="primary"):
                st.rerun()
        
        #############################
        if "last_menu" not in st.session_state:
            st.session_state.last_menu = None
        if selected == "Tabel Pivot Pending Claims":
            if st.session_state.last_menu != "Tabel Pivot Pending Claims":
                st.session_state.last_menu = "Tabel Pivot Pending Claims"
                popupwarning(muat_data_pending_all())
            if st.button("Warning", type="primary"):
                popupwarning(muat_data_pending_all())
        else:
            st.session_state.last_menu == selected
            st.success("Menu Visualisasi")
            
#################################    
    state_key = f"tampilkan_detail_{pilihan}"
    if state_key not in st.session_state:
        st.session_state[state_key] = False

    def trigger_detail(kunci):
        st.session_state[kunci] = not st.session_state.get(kunci, False) #defaultnya not jika tidak ditekan maka akan tidak muncul
    
    if st.session_state[state_key]:
        st.button(
            f"Sembunyikan detail pivot-{kategori_map[pilihan]}",
            key = f"tutup button {pilihan}",
            type = "primary",
            on_click = trigger_detail,
            args = (state_key,),
        )
    else:
         st.button(
            f"Tampilkan detail pivot-{kategori_map[pilihan]}",
            key = f"buka button {pilihan}",
            on_click = trigger_detail,
            args = (state_key,),)
        
###############
    if st.session_state[state_key]:
        name_file = f"patient_pending_{pilihan}.enc"
        st.subheader(f"Detail Pending - {kategori_map[pilihan]}")
        try:
            df_patient = muat_file_enc(name_file)
            df_patient = df_patient.copy()
            df_patient.columns = df_patient.columns.str.strip()
            kolom_angka = ["Claims ID", "Claims Status", "Aging", "Last Transaction Status", "Amount Incurred"]
            for col in kolom_angka:
                if col in df_patient.columns:
                    df_patient[col] = pd.to_numeric(
                        df_patient[col].astype(str).str.replace(",", "").str.strip(), errors = "coerce"
                    )
        #ubah    
            st.success(f"✅Total claim Pending **{kategori_map[pilihan]}** sebanyak ({len(df_patient)} claim)")
#######################################    
            gb_detail = GridOptionsBuilder.from_dataframe(df_patient)
            gb_detail.configure_default_column(
                filter="agSetColumnFilter",
                floatingFilter=True,
                resizable=True
            )
            #bagian yang dihapus
            for col in kolom_angka:
                if col in df_patient.columns:
                    gb_detail.configure_column(
                        col,
                        filter="agSetColumnFilter",
                        floatingFilter=True,
                        resizable=True
                    )
            gb_detail.configure_pagination(paginationAutoPageSize=False, paginationPageSize=20)
            gridOptions_pt = gb_detail.build()
            grid_response = AgGrid(
                df_patient,
                gridOptions=gridOptions_pt,
                fit_columns_on_grid_load=False,
                height=650,
                use_container_width=True,
                key=f"grid_v4_{name_file}",
                enable_enterprise_modules=True,
                data_return_mode = "FILTERED_AND_SORTED",
            )


            df_filtered = grid_response["data"]
            if not df_filtered.empty:
                buffer = io.BytesIO()
                df_filtered.to_excel(buffer, index = False)
                st.download_button(
                    label = f"✅Download data yang sudah difilter sebanyak-({len(df_filtered)}) baris",
                    data = buffer.getvalue(),
                    file_name = f"patient_pending_{pilihan}.xlsx",
                    mime = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    key = f"filter_btn_{pilihan}",
                )
                    
        except Exception as e:
            st.error(f"Gagal memuat {name_file}: {e}")
            with st.expander("Lihat Detail Error (Traceback)"):
                st.code(traceback.format_exc())

#################
