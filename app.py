import streamlit as st
import pandas as pd
import json
import uuid
import threading
import paho.mqtt.client as mqtt
from datetime import datetime
from streamlit_autorefresh import st_autorefresh
from ai_model import build_model

st.set_page_config(
    page_title="Smart Lighting System",
    page_icon="💡",
    layout="wide"
)

TOPIC = "undhari/kelompok3/smartlighting/data"
BROKER = "test.mosquitto.org"
PORT = 1883

@st.cache_resource
def load_ai():
    return build_model()

model, akurasi = load_ai()

@st.cache_resource
def load_mqtt():
    state = {
        "data": None,
        "connected": False,
        "error": None,
        "received_at": None
    }

    lock = threading.Lock()

    client = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
        client_id="undhari-dashboard-" + uuid.uuid4().hex[:8]
    )

    def on_connect(client, userdata, flags, reason_code, properties):
        with lock:
            state["connected"] = not reason_code.is_failure
            state["error"] = None if not reason_code.is_failure else str(reason_code)

        if not reason_code.is_failure:
            client.subscribe(TOPIC)

    def on_message(client, userdata, msg):
        try:
            pesan = json.loads(msg.payload.decode())

            with lock:
                state["data"] = pesan
                state["received_at"] = datetime.now().strftime("%H:%M:%S")

        except (json.JSONDecodeError, UnicodeDecodeError):
            pass

    client.on_connect = on_connect
    client.on_message = on_message

    try:
        client.connect(BROKER, PORT, 60)
        client.loop_start()
    except Exception as e:
        state["error"] = str(e)

    return state, lock, client

state, mqtt_lock, mqtt_client = load_mqtt()

st_autorefresh(interval=2000, key="mqtt_refresh")

with mqtt_lock:
    data_sensor = state["data"].copy() if state["data"] else None
    mqtt_connected = state["connected"]
    mqtt_error = state["error"]
    waktu_data = state["received_at"]

st.markdown("""
<style>
.stApp {
    background-color: #eef4fb;
}
h1, h2, h3 {
    color: #12345a;
}
.main-title {
    background: linear-gradient(120deg, #102f55, #2878b9);
    padding: 28px;
    border-radius: 15px;
    color: white;
    margin-bottom: 25px;
}
.main-title h1 {
    color: white;
    margin-bottom: 5px;
}
.main-title p {
    color: #dcecff;
    margin: 0;
}
.info-card {
    background: white;
    padding: 20px;
    border-radius: 13px;
    border-left: 5px solid #2878b9;
    box-shadow: 0 3px 10px rgba(0,0,0,0.06);
}
.info-label {
    color: #64748b;
    font-size: 14px;
}
.info-value {
    color: #12345a;
    font-size: 25px;
    font-weight: bold;
    margin-top: 8px;
}
.status-on {
    color: #16834a;
}
.status-off {
    color: #d04444;
}
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="main-title">
    <h1>💡 Smart Lighting System</h1>
    <p>AI-Based Smart Lighting Monitoring Dashboard</p>
    <p>Kelompok 3 | Teknik Informatika</p>
</div>
""", unsafe_allow_html=True)

st.subheader("📡 Koneksi Sistem")

if mqtt_connected:
    st.success("MQTT terhubung")
else:
    st.warning("Menunggu koneksi MQTT dari dashboard...")
    if mqtt_error:
        st.caption(f"Detail koneksi: {mqtt_error}")

st.subheader("📊 Monitoring Kondisi Ruangan")

if data_sensor is None:
    st.info("Menunggu data sensor dari simulasi ESP32 di Wokwi. Jalankan simulasi terlebih dahulu.")

else:
    gerakan = int(data_sensor["gerakan"])
    nilai_cahaya = int(data_sensor["cahaya"])
    lampu_esp = int(data_sensor["lampu"])

    cahaya = round(nilai_cahaya / 4095 * 100)
    cahaya = max(0, min(100, cahaya))

    data_input = pd.DataFrame(
        [[gerakan, nilai_cahaya]],
        columns=["gerakan", "cahaya"]
    )

    hasil_ai = int(model.predict(data_input)[0])

    status_ai = "ON" if hasil_ai == 1 else "OFF"
    status_esp = "ON" if lampu_esp == 1 else "OFF"

    analisis = (
        "AI mendeteksi adanya gerakan dan kondisi ruangan gelap. "
        "Lampu diprediksi menyala."
        if hasil_ai == 1
        else
        "AI memprediksi lampu tidak perlu menyala karena ruangan terang atau tidak ada gerakan."
    )

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.markdown(f"""
        <div class="info-card">
            <div class="info-label">👤 Keberadaan Orang</div>
            <div class="info-value">
                {"Terdeteksi" if gerakan else "Tidak Terdeteksi"}
            </div>
        </div>
        """, unsafe_allow_html=True)

    with col2:
        st.markdown(f"""
        <div class="info-card">
            <div class="info-label">☀️ Intensitas Cahaya</div>
            <div class="info-value">{cahaya}%</div>
            <div class="info-label">Nilai sensor: {nilai_cahaya}</div>
        </div>
        """, unsafe_allow_html=True)

    with col3:
        warna = "status-on" if status_ai == "ON" else "status-off"
        st.markdown(f"""
        <div class="info-card">
            <div class="info-label">🧠 Prediksi Lampu AI</div>
            <div class="info-value {warna}">{status_ai}</div>
        </div>
        """, unsafe_allow_html=True)

    with col4:
        warna = "status-on" if status_esp == "ON" else "status-off"
        st.markdown(f"""
        <div class="info-card">
            <div class="info-label">💡 Status LED ESP32</div>
            <div class="info-value {warna}">{status_esp}</div>
        </div>
        """, unsafe_allow_html=True)

    st.divider()

    st.subheader("🧠 Analisis Sistem AI")
    st.info(analisis)

    st.metric(
        "Akurasi pengujian model AI",
        f"{akurasi * 100:.1f}%"
    )

    st.caption(
        "Model Decision Tree menggunakan data simulasi untuk memprediksi status lampu."
    )

    st.caption(f"Data sensor terakhir diterima: {waktu_data}")

    st.divider()

    st.subheader("📈 Monitoring Intensitas Cahaya")

    if "riwayat" not in st.session_state:
        st.session_state.riwayat = []

    st.session_state.riwayat.append({
        "Waktu": waktu_data,
        "Intensitas Cahaya (%)": cahaya,
        "Nilai Sensor": nilai_cahaya
    })

    st.session_state.riwayat = st.session_state.riwayat[-30:]

    grafik = pd.DataFrame(st.session_state.riwayat)

    st.line_chart(
        grafik.set_index("Waktu")[["Intensitas Cahaya (%)"]],
        use_container_width=True
    )

    st.divider()

    st.subheader("📝 Riwayat Monitoring")

    riwayat = pd.DataFrame([{
        "Waktu": waktu_data,
        "Keberadaan Orang": "Terdeteksi" if gerakan else "Tidak Terdeteksi",
        "Intensitas Cahaya": f"{cahaya}%",
        "Nilai Sensor": nilai_cahaya,
        "Prediksi AI": status_ai,
        "Status LED ESP32": status_esp
    }])

    st.dataframe(riwayat, use_container_width=True)

st.markdown("""
---
<center>
<b>SMART LIGHTING SYSTEM | KELOMPOK 3</b><br>
Sistem Penerangan Pintar Berbasis Artificial Intelligence
</center>
""", unsafe_allow_html=True)