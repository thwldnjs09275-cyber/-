import pandas as pd
import streamlit as st
import pydeck as pdk

st.set_page_config(page_title="전주시 관광지 인근 교통사고 분석", layout="wide")

st.markdown("""
# 전주시 관광지 인근 교통사고 위험 분석
### 관광지 인근 사고 집중 여부 및 시간대 패턴 분석
""")

st.markdown(
    """
    전주시 관광지 위치와 교통사고 데이터를 함께 시각화하여  
    관광지 반경 500m 이내 사고 분포와 시간대별 패턴을 확인하는 중간발표용 데모입니다.
    """
)

@st.cache_data
def load_data():
    return pd.read_csv("final_map_data.csv", encoding="utf-8-sig")

df = load_data()

# 데이터 분리
acc_df = df[df["type"] == "accident"].copy()
tour_df = df[df["type"] == "tour"].copy()

# 숫자형 정리
acc_df["time"] = pd.to_numeric(acc_df["time"], errors="coerce")
acc_df["min_dist_km"] = pd.to_numeric(acc_df["min_dist_km"], errors="coerce")
acc_df["lat"] = pd.to_numeric(acc_df["lat"], errors="coerce")
acc_df["lon"] = pd.to_numeric(acc_df["lon"], errors="coerce")

tour_df["lat"] = pd.to_numeric(tour_df["lat"], errors="coerce")
tour_df["lon"] = pd.to_numeric(tour_df["lon"], errors="coerce")

# 결측 제거
acc_df = acc_df.dropna(subset=["lat", "lon"]).copy()
tour_df = tour_df.dropna(subset=["lat", "lon"]).copy()

# 사이드바
st.sidebar.header("분석 조건")

time_range = st.sidebar.slider(
    "사고 시간대",
    min_value=0,
    max_value=23,
    value=(0, 23)
)

show_near_only = st.sidebar.checkbox("관광지 반경 500m 이내 사고만 표시", value=False)

filtered_acc = acc_df[
    (acc_df["time"] >= time_range[0]) &
    (acc_df["time"] <= time_range[1])
].copy()

if show_near_only:
    filtered_acc = filtered_acc[
        filtered_acc["display_group"] == "관광지 반경 500m 이내 사고"
    ]

# KPI
col1, col2, col3 = st.columns(3)
col1.metric("전체 사고 수", f"{len(filtered_acc):,}")
col2.metric(
    "관광지 반경 500m 이내 사고 수",
    f"{(filtered_acc['display_group'] == '관광지 반경 500m 이내 사고').sum():,}"
)
col3.metric("관광지 수", f"{tour_df['name'].nunique():,}")

st.divider()

# 지도 중심 좌표
center_lat = pd.concat([filtered_acc["lat"], tour_df["lat"]]).mean()
center_lon = pd.concat([filtered_acc["lon"], tour_df["lon"]]).mean()

# 사고 색상
def accident_color(group):
    if group == "관광지 반경 500m 이내 사고":
        return [191, 64, 64, 190]   # 딥 레드
    return [76, 114, 176, 160]      # 차분한 블루

filtered_acc["color"] = filtered_acc["display_group"].apply(accident_color)

# 사고 레이어
accident_layer = pdk.Layer(
    "ScatterplotLayer",
    data=filtered_acc,
    get_position='[lon, lat]',
    get_fill_color="color",
    get_radius=120,
    pickable=True,
)

# 관광지 레이어
tour_layer = pdk.Layer(
    "ScatterplotLayer",
    data=tour_df,
    get_position='[lon, lat]',
    get_fill_color='[230, 159, 0, 220]',   # 골드 오렌지
    get_radius=180,
    pickable=True,
)

# 관광지 텍스트 레이어
tour_text_layer = pdk.Layer(
    "TextLayer",
    data=tour_df,
    get_position='[lon, lat]',
    get_text='name',
    get_size=14,
    get_color='[40, 40, 40, 180]',
    get_alignment_baseline="'bottom'",
    pickable=False,
)

view_state = pdk.ViewState(
    latitude=center_lat,
    longitude=center_lon,
    zoom=11.5,
    pitch=0,
)

tooltip = {
    "html": """
    <b>구분:</b> {display_group} <br/>
    <b>이름:</b> {name} <br/>
    <b>사고 시간:</b> {time}시 <br/>
    <b>관광지 거리:</b> {min_dist_km} km
    """,
    "style": {
        "backgroundColor": "white",
        "color": "black"
    }
}

st.markdown("## 사고지점 및 관광지 지도")

st.markdown("""
<div style="
    background-color: #f7f7f9;
    border: 1px solid #d9d9e3;
    border-radius: 10px;
    padding: 14px 16px;
    margin-bottom: 12px;
    width: fit-content;
    box-shadow: 0 1px 4px rgba(0,0,0,0.05);
">
    <div style="font-weight: 700; font-size: 16px; margin-bottom: 8px;">
        범례 설명
    </div>
    <div style="font-size: 14px; line-height: 1.8;">
        <span style="color:#bf4040;">●</span> 관광지 반경 500m 이내 사고<br>
        <span style="color:#4c72b0;">●</span> 그 외 사고<br>
        <span style="color:#e69f00;">●</span> 관광지
    </div>
</div>
""", unsafe_allow_html=True)

st.pydeck_chart(
    pdk.Deck(
        layers=[accident_layer, tour_layer, tour_text_layer],
        initial_view_state=view_state,
        tooltip=tooltip,
        map_style="light"
    )
)

st.divider()

left, right = st.columns(2)

with left:
    st.subheader("관광지 반경 500m 이내 사고 목록")
    near_df = filtered_acc[
        filtered_acc["display_group"] == "관광지 반경 500m 이내 사고"
    ][["id", "time", "min_dist_km", "display_group"]].sort_values(by="min_dist_km")
    st.dataframe(near_df, use_container_width=True)

with right:
    st.subheader("시간대별 사고 발생 현황")
    time_summary = filtered_acc.groupby("time").size().reset_index(name="사고수")
    st.bar_chart(time_summary.set_index("time"))