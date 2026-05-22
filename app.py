import streamlit as st
import pandas as pd
import time
from csp_solver import CSPSolver, time_to_minutes

# Konfigurasi Halaman
st.set_page_config(page_title="CSP Itinerary Scheduling", page_icon="🗺️", layout="wide")

# CSS Kustom untuk mempercantik tampilan
st.markdown("""
    <style>
    .main { background-color: #f8f9fa; }
    .stButton>button {
        background-color: #2e86c1;
        color: white;
        border-radius: 8px;
        border: none;
        padding: 10px 24px;
        transition: all 0.3s ease 0s;
        width: 100%;
        font-weight: bold;
    }
    .stButton>button:hover {
        background-color: #1b4f72;
        box-shadow: 0px 8px 15px rgba(0, 0, 0, 0.1);
        transform: translateY(-2px);
    }
    .metric-card {
        background-color: white;
        padding: 15px;
        border-radius: 10px;
        box-shadow: 0 4px 6px rgba(0,0,0,0.05);
    }
    </style>
""", unsafe_allow_html=True)

@st.cache_data
def load_data():
    df = pd.read_csv("destinasi_wisata.csv")
    return df

df = load_data()

st.title("🗺️ Penjadwalan Otomatis Itinerary Study Tour")
st.markdown("**Metode:** Constraint Satisfaction Problem (CSP) dengan Backtracking Search")
st.divider()

tab1, tab2, tab3 = st.tabs(["📝 Input Parameter", "⚙️ Proses AI (CSP)", "📊 Hasil Penjadwalan"])

with tab1:
    st.header("1. Pengaturan Waktu & Lokasi Penjemputan")
    col1, col2, col3 = st.columns(3)
    with col1:
        start_time_str = st.time_input("Jam Mulai Tour", value=pd.to_datetime("08:00").time())
    with col2:
        end_time_str = st.time_input("Jam Berakhir Tour", value=pd.to_datetime("20:00").time())
    with col3:
        st.info("💡 Asumsi Titik Kumpul (Default): Stasiun Tugu Yogyakarta")
        start_lat = st.number_input("Latitude Awal", value=-7.789167)
        start_lon = st.number_input("Longitude Awal", value=110.363412)
        
    st.header("2. Pilih Destinasi Wisata")
    
    # Checkbox select all (opsional, untuk demo)
    dest_options = df.apply(lambda x: f"{x['id_destinasi']} - {x['nama_tempat']} ({x['kategori']})", axis=1).tolist()
    selected_dests = st.multiselect("Pilih destinasi yang ingin dikunjungi:", dest_options, default=dest_options[:4])
    
    st.markdown("<br>", unsafe_allow_html=True)
    if st.button("🚀 Jalankan Algoritma Penjadwalan CSP"):
        if not selected_dests:
            st.error("Pilih minimal 1 destinasi terlebih dahulu!")
        else:
            with st.spinner("Mengevaluasi constraint dan mencari jalur optimal..."):
                # Ekstraksi data
                dests_to_visit = []
                for option in selected_dests:
                    dest_id = option.split(" - ")[0]
                    row = df[df['id_destinasi'] == dest_id].iloc[0]
                    dests_to_visit.append({
                        'id': row['id_destinasi'],
                        'name': row['nama_tempat'],
                        'open_time': time_to_minutes(row['jam_buka']),
                        'close_time': time_to_minutes(row['jam_tutup']),
                        'duration': row['durasi_kunjungan_menit'],
                        'lat': row['latitude'],
                        'lon': row['longitude']
                    })
                
                start_location = {'name': 'Titik Penjemputan', 'lat': start_lat, 'lon': start_lon}
                
                solver = CSPSolver(start_time_str.strftime("%H:%M"), end_time_str.strftime("%H:%M"), start_location)
                
                # Catat waktu eksekusi
                start_exec = time.time()
                itinerary = solver.solve(dests_to_visit)
                end_exec = time.time()
                
                exec_time = end_exec - start_exec
                
                # Simpan di session state
                st.session_state['itinerary'] = itinerary
                st.session_state['metrics'] = {
                    'states': solver.states_explored,
                    'conflicts': solver.conflicts,
                    'exec_time': exec_time,
                    'total_visited': len(itinerary),
                    'total_requested': len(dests_to_visit)
                }
                
                st.success("Selesai! Silakan lihat detail evaluasi di tab 'Proses AI' dan jadwal di tab 'Hasil Penjadwalan'.")

with tab2:
    st.header("Mekanisme & Evaluasi Constraint Satisfaction Problem (CSP)")
    if 'metrics' in st.session_state:
        m = st.session_state['metrics']
        
        st.markdown("### 📈 Metrik Evaluasi Algoritma")
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("⏱️ Waktu Komputasi", f"{m['exec_time']:.4f} detik")
        c2.metric("🔍 State Dieksplorasi", m['states'])
        c3.metric("⚠️ Jumlah Konflik", m['conflicts'])
        c4.metric("✅ Destinasi Terjadwal", f"{m['total_visited']} / {m['total_requested']}")
        
        st.markdown("---")
        st.markdown(f"""
        ### 🧠 Penjelasan Proses Pencarian
        Algoritma CSP memproses **{m['total_requested']} destinasi** melalui langkah-langkah berikut:
        
        1. **Variabel & Domain:** Variabel adalah waktu kunjungan untuk masing-masing destinasi. Domainnya adalah interval waktu antara jam mulai hingga jam selesai tour.
        2. **Heuristik (Value Ordering):** Algoritma memilih tetangga terdekat (*Nearest Neighbor*) menggunakan perhitungan *Haversine* sebagai tebakan cabang pertama untuk meminimalkan waktu tempuh.
        3. **Constraint Checking:** 
           - **Time Window Constraint:** Memastikan waktu tiba tidak mendahului jam buka, dan penyelesaian kunjungan tidak melebihi jam tutup destinasi.
           - **Transition Constraint:** Memperhitungkan waktu yang logis untuk menempuh perjalanan dari titik sebelumnya ke titik berikutnya berdasarkan koordinat peta.
        4. **Backtracking Mechanism:** Terdapat **{m['conflicts']} kejadian bentrok waktu** (*constraint violations*) selama pencarian. Algoritma melakukan *backtrack* dengan membatalkan urutan yang tidak valid dan menggantinya dengan urutan alternatif untuk menemukan rangkaian yang valid.
        """)
        
    else:
        st.info("Silakan jalankan algoritma di tab 'Input Parameter' terlebih dahulu untuk melihat evaluasinya.")

with tab3:
    st.header("Hasil Jadwal Perjalanan (Itinerary)")
    if 'itinerary' in st.session_state:
        itinerary = st.session_state['itinerary']
        
        if len(itinerary) == 0:
            st.error("Gagal menyusun jadwal! Tidak ada rentang waktu yang memenuhi *Time* dan *Transition Constraint*.")
        else:
            if len(itinerary) < st.session_state['metrics']['total_requested']:
                st.warning("⚠️ Beberapa destinasi tidak dijadwalkan karena tidak muat dalam batas durasi tour atau terkendala jam tutup operasional.")
            
            # Format DataFrame untuk presentasi
            df_res = pd.DataFrame(itinerary)
            df_display = df_res[['id', 'name', 'travel_time_mins', 'wait_time_mins', 'arrival_time', 'start_visit_time', 'finish_visit_time']]
            df_display.columns = ["ID", "Nama Tempat", "Perjalanan (Menit)", "Menunggu Buka (Menit)", "Jam Tiba", "Mulai Wisata", "Selesai Wisata"]
            
            st.dataframe(df_display, use_container_width=True)
            
            # Visualisasi Timeline sederhana
            st.markdown("### 🗺️ Ringkasan Alur")
            alur = "Titik Kumpul"
            for i in itinerary:
                alur += f" ➡️ **{i['name']}**"
            st.markdown(alur)
                
    else:
        st.info("Jadwal belum digenerate.")
