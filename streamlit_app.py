"""
خريطة العالم بالذكاء الاصطناعي

التثبيت:  pip install streamlit folium streamlit-folium anthropic
التشغيل:  streamlit run world_map_ai.py
"""
import json
import os

import folium
import streamlit as st
from anthropic import Anthropic
from streamlit_folium import st_folium

st.set_page_config(page_title="خريطة العالم الذكية", page_icon="🌍", layout="wide")

SYSTEM = """أنت دليل جغرافي. حدد الأماكن التي يقصدها المستخدم.
أجب بـ JSON فقط دون أي نص آخر، بهذا الشكل:
{"answer": "جواب مختصر بالعربية",
 "places": [{"name": "اسم المكان", "lat": 0.0, "lon": 0.0, "info": "معلومة قصيرة"}]}
إذا لم يكن السؤال عن مكان، اجعل places قائمة فارغة."""


def ask_ai(question: str, api_key: str) -> dict:
    client = Anthropic(api_key=api_key)
    response = client.messages.create(
        model="claude-haiku-5-5",
        max_tokens=2000,
        system=SYSTEM,
        messages=[{"role": "user", "content": question}],
    )
    text = "".join(b.text for b in response.content if b.type == "text")
    # نأخذ الجزء الواقع بين أول { وآخر }
    return json.loads(text[text.find("{"): text.rfind("}") + 1])


def build_map(places: list) -> folium.Map:
    world = folium.Map(location=[25, 20], zoom_start=2, tiles=None)
    folium.TileLayer("OpenStreetMap", name="خريطة الشوارع").add_to(world)
    folium.TileLayer(
        tiles="https://server.arcgisonline.com/ArcGIS/rest/services/"
              "World_Imagery/MapServer/tile/{z}/{y}/{x}",
        attr="Esri",
        name="صور الأقمار الصناعية",
    ).add_to(world)

    points = []
    for p in places:
        point = [p["lat"], p["lon"]]
        points.append(point)
        folium.Marker(
            point,
            tooltip=p["name"],
            popup=folium.Popup(f"<b>{p['name']}</b><br>{p['info']}", max_width=250),
        ).add_to(world)

    if len(points) == 1:
        world.location = points[0]
        world.options["zoom"] = 8
    elif points:
        world.fit_bounds(points)

    folium.LayerControl().add_to(world)
    return world


st.title("🌍 خريطة العالم الذكية")

api_key = st.sidebar.text_input(
    "مفتاح Anthropic API",
    value=os.getenv("ANTHROPIC_API_KEY", ""),
    type="password",
)

with st.form("search"):
    question = st.text_input("اسأل عن أي مكان", placeholder="مثال: أين تقع أعلى 5 جبال في العالم؟")
    submitted = st.form_submit_button("ابحث")

if submitted and question.strip():
    if not api_key:
        st.warning("أدخل مفتاح API من القائمة الجانبية.")
    else:
        try:
            with st.spinner("جاري البحث..."):
                st.session_state.result = ask_ai(question, api_key)
        except Exception as error:
            st.error(f"حدث خطأ: {error}")

result = st.session_state.get("result", {"answer": "", "places": []})
if result["answer"]:
    st.info(result["answer"])

st_folium(build_map(result["places"]), use_container_width=True, height=600, returned_objects=[])
