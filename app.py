import pandas as pd
import streamlit as st
import pydeck as pdk

st.set_page_config(page_title="전주시 관광지 인근 교통사고 분석", layout="wide")

st.title("전주시 관광지 인근 교통사고 위험 분석")
st.markdown(
    """
    전주시 관광지 위치와 교통사고 데이터를 함께 시각화하여  
    관광지 반경 500m 이내 사고 분포와 시간대별 패턴을 확인하는 중간발표용 데모입니다.
    """
)

@st.cache_data
def load_data():
    df = pd.read_csv("final_map_data.csv", encoding="utf-8-sig")
    return df

df = load_data()

# 데이터 분리
acc_df = df[df["type"] == "accident"].copy()
tour_df = df[df["type"] == "tour"].copy()

# 숫자형 정리
acc_df["time"] = pd.to_numeric(acc_df["time"], errors="coerce")
acc_df["min_dist_km"] = pd.to_numeric(acc_df["min_dist_km"], errors="coerce")

# 사이드바 필터
st.sidebar.header("필터")
time_range = st.sidebar.slider(
    "사고 시간대",
    min_value=0,
    max_value=23,
    value=(0, 23)
)

show_near_only = st.sidebar.checkbox("관광지 반경 500m 이내 사고만 보기", value=False)

filtered_acc = acc_df[
    (acc_df["time"] >= time_range[0]) &
    (acc_df["time"] <= time_range[1])
].copy()

if show_near_only:
    filtered_acc = filtered_acc[filtered_acc["display_group"] == "관광지 반경 500m 이내 사고"]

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

# 색상 컬럼 만들기
def accident_color(group):
    if group == "관광지 반경 500m 이내 사고":
        return [255, 99, 71, 180]   # 빨강 계열
    return [70, 130, 180, 160]      # 파랑 계열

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
    get_fill_color='[255, 165, 0, 220]',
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
    get_color='[0, 0, 0, 180]',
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

st.subheader("사고지점 및 관광지 지도")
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
    st.subheader("관광지 반경 500m 이내 사고 표")
    near_df = filtered_acc[filtered_acc["display_group"] == "관광지 반경 500m 이내 사고"][
        ["id", "time", "min_dist_km", "display_group"]
    ].sort_values(by="min_dist_km")
    st.dataframe(near_df, use_container_width=True)

with right:
    st.subheader("시간대별 사고 수")
    time_summary = filtered_acc.groupby("time").size().reset_index(name="사고수")
    st.bar_chart(time_summary.set_index("time"))