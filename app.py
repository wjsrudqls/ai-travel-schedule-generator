from urllib.parse import quote_plus
from food_data import load_food_data

import streamlit as st
import csv
import random
import os
import re

from pathlib import Path
from urllib.parse import quote_plus

from gemini_ai import generate_ai_schedule
from food_data import load_food_data

st.set_page_config(
    page_title="AI 맞춤형 여행 일정 생성기",
    page_icon="✈️",
    layout="centered"
)
# 구글 지도 링크 생성
def make_google_maps_link(place_name, address):

    search_text = f"{place_name} {address}"

    return (
        "https://www.google.com/maps/search/?api=1&query="
        + quote_plus(search_text)
    )
# 공백과 특수문자 제거
def normalize_text(text):
    return re.sub(r"[\W_]+", "", str(text or ""))


# 주소 비교 시 상세 주소 제외
def normalize_address(address):

    address = re.sub(r"\([^)]*\)", "", str(address or ""))
    address = address.split(",")[0]

    return normalize_text(address)


# 구글 지도 링크 생성
def make_google_maps_link(place_name, address):

    search_text = f"{place_name} {address}"

    return (
        "https://www.google.com/maps/search/?api=1&query="
        + quote_plus(search_text)
    )


# CSV 관광지 데이터 불러오기
@st.cache_data
def load_tourism_data():

    csv_path = Path(__file__).resolve().parent / "전국관광지정보표준데이터.csv"

    with open(csv_path, "r", encoding="cp949", newline="") as file:
        return list(csv.DictReader(file))


try:
    tourism_data = load_tourism_data()
    st.success(f"관광지 데이터 {len(tourism_data)}개 연결 성공!")

except FileNotFoundError:
    st.error("CSV 관광지 파일을 찾을 수 없습니다.")
    st.stop()


# 웹 앱 디자인 설정
st.markdown("""
<style>

/* 전체 배경 */
.stApp {
    background: linear-gradient(135deg, #101827, #17243b);
}

/* 메인 화면 */
.block-container {
    max-width: 950px;
    padding-top: 3rem;
    padding-bottom: 3rem;
}

/* 제목 */
h1 {
    color: #ffffff !important;
    font-weight: 800 !important;
}

/* 소제목 */
h2, h3 {
    color: #e2eaff !important;
}

/* 일반 글자 */
p, label {
    color: #e2e8f0 !important;
}

/* 입력창 */
.stTextInput input,
.stNumberInput input {
    background-color: #263449 !important;
    color: white !important;
    border-radius: 10px !important;
}

/* 선택창 */
.stSelectbox div[data-baseweb="select"] {
    background-color: #263449;
    border-radius: 10px;
}

/* 입력 영역 테두리 */
[data-testid="stForm"] {
    background-color: #1c2a40;
    padding: 25px;
    border-radius: 15px;
    border: 1px solid #34445e;
}

/* 버튼 */
.stButton button,
.stFormSubmitButton button {
    background: linear-gradient(90deg, #2563eb, #3b82f6);
    color: white !important;
    border: none;
    border-radius: 10px;
    font-weight: bold;
    min-height: 45px;
}

/* 버튼 마우스 효과 */
.stButton button:hover,
.stFormSubmitButton button:hover {
    background: #1d4ed8;
    border: none;
    color: white !important;
}

</style>
""", unsafe_allow_html=True)

st.title("✈️ AI 맞춤형 여행 일정 생성기")

st.write("AI가 나에게 맞는 여행 일정을 만들어 드립니다.")

st.divider()

st.subheader("여행 정보 입력")

with st.form("travel_form"):

    name = st.text_input("이름")

    destination = st.text_input("여행지")

    days = st.number_input(
        "여행 기간 (일)",
        min_value=1,
        value=2
    )

    people = st.number_input(
        "여행 인원 (명)",
        min_value=1,
        value=2
    )

    style = st.selectbox(
        "여행 스타일",
        ["관광", "맛집", "힐링", "쇼핑"]
    )

    budget = st.selectbox(
        "예산 유형",
        ["저예산", "보통", "여유로운"]
    )

    total_budget = st.number_input(
        "총 여행 예산 (원)",
        min_value=1,
        value=500000,
        step=10000
    )

    submit = st.form_submit_button("AI 여행 일정 만들기")

if submit:

    # 음식점 및 카페 데이터 불러오기
    try:
        restaurants, cafes = load_food_data(destination)

    except Exception as e:
        st.warning("음식점 및 카페 데이터를 불러오지 못했습니다.")

        restaurants = []
        cafes = []

    # 지역 이름 정리
    region_aliases = {
        "제주도": "제주",
        "서울특별시": "서울",
        "부산광역시": "부산",
        "대구광역시": "대구",
        "인천광역시": "인천",
        "광주광역시": "광주",
        "대전광역시": "대전",
        "울산광역시": "울산",
        "강원도": "강원",
        "강원특별자치도": "강원"
    }

    region_keyword = region_aliases.get(
        destination.strip(),
        destination.strip()
    )

    # 해당 지역 관광지 검색
    region_places = []

    for place in tourism_data:

        address = (
            place.get("소재지도로명주소", "").strip()
            or place.get("소재지지번주소", "").strip()
        )

        if region_keyword in address:

            place["_주소"] = address
            region_places.append(place)

    if not region_places:

        st.error("해당 지역의 관광지를 찾을 수 없습니다.")

    else:

        # 여행 스타일별 추천 키워드
        style_keywords = {
            "관광": ["역사", "문화", "전망", "유적", "박물관"],
            "맛집": ["식당", "음식", "먹거리", "시장", "카페"],
            "힐링": ["자연", "공원", "숲", "해변", "호수", "산책"],
            "쇼핑": ["쇼핑", "시장", "상가", "특산물", "기념품"]
        }

        style_places = []

        for place in region_places:

            search_text = (
                place.get("관광지명", "")
                + place.get("관광지소개", "")
            )

            if any(
                keyword in search_text
                for keyword in style_keywords[style]
            ):

                style_places.append(place)

        places = style_places if style_places else region_places

        # 중복 관광지 제거
        unique_places = []
        seen_names = set()

        for place in places:

            place_name = place.get("관광지명", "").strip()

            if place_name and place_name not in seen_names:

                seen_names.add(place_name)
                unique_places.append(place)

        places = unique_places

        random.shuffle(places)

        # 예산 설정
        daily_costs = {
            "저예산": 50000,
            "보통": 70000,
            "여유로운": 100000
        }

        daily_cost = daily_costs[budget]

        # Gemini AI 일정 생성
        st.divider()
        st.subheader("✈️ AI 여행 일정")

        try:

            ai_schedule = generate_ai_schedule(
                name,
                destination,
                days,
                people,
                style,
                budget,
                total_budget,
                places,
                restaurants,
                cafes
            )

            st.success("Gemini AI 여행 일정 생성 성공!")

            # AI 일정 날짜별 분리
            sections = re.split(
                r"(?=^###\s*(?:Day\s+\d+|.*AI 추천 의견))",
                ai_schedule,
                flags=re.MULTILINE
            )

            for section in sections:

                section = section.strip()

                if not section:
                    continue

                # 날짜별 일정 카드
                if re.match(r"^###\s*Day\s+\d+", section):

                    match = re.match(r"^###\s*Day\s+\d+", section)

                    day_title = match.group().replace("###", "").strip()

                    with st.container(border=True):

                        st.markdown(f"### 📅 {day_title}")

                        st.markdown(section[match.end():].strip())

                # AI 추천 총평
                elif "AI 추천 의견" in section[:100]:

                    with st.container(border=True):

                        st.markdown(section)

                else:

                    st.markdown(section)

            # AI 추천 장소 데이터 검증
            st.divider()
            st.subheader("🔍 AI 추천 장소 데이터 검증")

            schedule_text = normalize_text(ai_schedule)


            def verify_places(title, data, name_key, address_key):

                st.markdown(f"### 📌 {title}")

                matched_count = 0
                address_count = 0
                checked_names = set()

                for place in data:

                    place_name = str(place.get(name_key) or "").strip()
                    address = str(place.get(address_key) or "").strip()

                    normalized_name = normalize_text(place_name)
                    normalized_address = normalize_address(address)

                    if len(normalized_name) < 3:
                        continue

                    if normalized_name in schedule_text:

                        if normalized_name in checked_names:
                            continue

                        checked_names.add(normalized_name)
                        matched_count += 1

                        st.write(f"**{place_name}**")

                        if normalized_address and normalized_address in schedule_text:

                            st.success("주소 검증 성공")
                            address_count += 1

                        else:

                            st.warning("주소 확인 필요")

                        # 구글 지도 링크
                        if address:
                            map_link = make_google_maps_link(
                                place_name,
                                address
                            )

                            st.markdown(
                                f"[🗺️ 구글 지도에서 위치 확인하기]({map_link})"
                            )

                        st.caption(f"주소: {address}")

                st.caption(f"이름 검증: {matched_count}개")
                st.caption(f"주소 검증: {address_count}개")


            # 관광지 검증
            verify_places(
                "관광지 검증",
                places,
                "관광지명",
                "_주소"
            )

            # 음식점 검증
            verify_places(
                "음식점 검증",
                restaurants,
                "name",
                "address"
            )

            # 카페 검증
            verify_places(
                "카페 검증",
                cafes,
                "name",
                "address"
            )


        except Exception as e:

            error_message = str(e)

            if "429" in error_message or "RESOURCE_EXHAUSTED" in error_message:

                st.warning("Gemini API 사용량 한도에 도달했습니다.")

                st.info("API 사용량이 초기화되면 다시 AI 일정을 이용할 수 있습니다.")


            else:

                st.error("AI 일정 생성 중 오류가 발생했습니다.")

                st.write(error_message)

            # Python 기본 여행 일정으로 전환

            st.subheader("🐍 Python 기본 여행 일정")

            if places:

                random.shuffle(restaurants)
                random.shuffle(cafes)

                restaurant_index = 0
                cafe_index = 0

                for day in range(1, int(days) + 1):

                    with st.container(border=True):

                        st.markdown(f"## 📅 Day {day}")

                        morning_index = ((day - 1) * 2) % len(places)
                        morning = places[morning_index]

                        # 오전 관광지
                        st.markdown("### 🌅 오전")

                        morning_name = morning.get("관광지명", "이름 없음")
                        morning_address = morning.get("_주소", "")

                        st.write(morning_name)
                        st.caption(morning_address)

                        if morning_address:
                            st.markdown(
                                f"[🗺️ 구글 지도에서 확인하기]"
                                f"({make_google_maps_link(morning_name, morning_address)})"
                            )

                        # 점심 음식점
                        st.markdown("### 🍚 점심")

                        if restaurants:

                            restaurant = restaurants[
                                restaurant_index % len(restaurants)
                                ]

                            restaurant_index += 1

                            restaurant_name = restaurant.get("name", "이름 없음")
                            restaurant_address = restaurant.get("address", "")

                            st.write(restaurant_name)
                            st.caption(restaurant_address)

                            if restaurant_address:
                                st.markdown(
                                    f"[🗺️ 구글 지도에서 확인하기]"
                                    f"({make_google_maps_link(restaurant_name, restaurant_address)})"
                                )

                        else:
                            st.info("추천 가능한 음식점 데이터가 없습니다.")

                        # 오후 관광지
                        st.markdown("### 🌇 오후")

                        afternoon_index = (morning_index + 1) % len(places)
                        afternoon = places[afternoon_index]

                        afternoon_name = afternoon.get("관광지명", "이름 없음")
                        afternoon_address = afternoon.get("_주소", "")

                        st.write(afternoon_name)
                        st.caption(afternoon_address)

                        if afternoon_address:
                            st.markdown(
                                f"[🗺️ 구글 지도에서 확인하기]"
                                f"({make_google_maps_link(afternoon_name, afternoon_address)})"
                            )

                        # 카페
                        st.markdown("### ☕ 카페")

                        if cafes:

                            cafe = cafes[cafe_index % len(cafes)]

                            cafe_index += 1

                            cafe_name = cafe.get("name", "이름 없음")
                            cafe_address = cafe.get("address", "")

                            st.write(cafe_name)
                            st.caption(cafe_address)

                            if cafe_address:
                                st.markdown(
                                    f"[🗺️ 구글 지도에서 확인하기]"
                                    f"({make_google_maps_link(cafe_name, cafe_address)})"
                                )

                        else:
                            st.info("추천 가능한 카페 데이터가 없습니다.")

                        # 저녁 음식점
                        st.markdown("### 🌙 저녁")

                        if restaurants:

                            restaurant = restaurants[
                                restaurant_index % len(restaurants)
                                ]

                            restaurant_index += 1

                            restaurant_name = restaurant.get("name", "이름 없음")
                            restaurant_address = restaurant.get("address", "")

                            st.write(restaurant_name)
                            st.caption(restaurant_address)

                            if restaurant_address:
                                st.markdown(
                                    f"[🗺️ 구글 지도에서 확인하기]"
                                    f"({make_google_maps_link(restaurant_name, restaurant_address)})"
                                )

                        else:
                            st.info("추천 가능한 음식점 데이터가 없습니다.")

                        st.caption(
                            f"일행 하루 예상 지출: {daily_cost * people:,}원"
                        )

            else:
                st.warning("추천할 관광지 데이터가 없습니다.")

            # 예산 분석
        st.divider()
        st.subheader("💰 여행 예산 분석")

        total_cost = daily_cost * days * people

        st.write(f"총 여행 예산: {total_budget:,}원")
        st.write(f"예상 지출: {total_cost:,}원")

        # 여행 스타일별 예산 배분 비율
        style_budget_rates = {
            "관광": {
                "식비": 30,
                "교통비": 20,
                "관광비": 30,
                "쇼핑비": 10,
                "예비비": 10
            },

            "맛집": {
                "식비": 45,
                "교통비": 15,
                "관광비": 20,
                "쇼핑비": 10,
                "예비비": 10
            },

            "힐링": {
                "식비": 30,
                "교통비": 15,
                "관광비": 35,
                "쇼핑비": 10,
                "예비비": 10
            },

            "쇼핑": {
                "식비": 25,
                "교통비": 15,
                "관광비": 15,
                "쇼핑비": 35,
                "예비비": 10
            }
        }

        # 선택한 스타일의 예산 비율
        budget_rates = style_budget_rates[style]

        # 항목별 예산 계산
        category_budget = {}

        for category, rate in budget_rates.items():
            category_budget[category] = int(
                total_budget * rate / 100
            )

        # 원 단위 오차 보정
        category_budget["예비비"] += (
                total_budget - sum(category_budget.values())
        )

        # ① 여행 스타일별 예산 자동 배분
        st.markdown("### 📊 여행 스타일별 예산 자동 배분")

        st.info(f"선택한 여행 스타일: {style}")

        budget_columns = st.columns(5)

        for index, (category, amount) in enumerate(
                category_budget.items()
        ):
            with budget_columns[index]:
                st.metric(
                    category,
                    f"{amount:,}원",
                    f"{budget_rates[category]}%"
                )

        # 예산 배분 표
        st.table([
            {
                "항목": category,
                "배분 비율": f"{budget_rates[category]}%",
                "배분 예산": f"{amount:,}원"
            }
            for category, amount in category_budget.items()
        ])

        # 예산 초과 여부 확인
        if total_cost > total_budget:

            over_budget = total_cost - total_budget

            st.error(
                f"예산 초과 금액: {over_budget:,}원"
            )

            # ② 예산 초과 시 지출 조정
            st.markdown("### 🔧 예산 초과 시 지출 조정")

            adjustable_categories = [
                "식비",
                "교통비",
                "관광비",
                "쇼핑비"
            ]

            available_budget = sum(
                category_budget[category]
                for category in adjustable_categories
            )

            target_reduction = min(
                over_budget,
                available_budget
            )

            # 항목별 절감 목표 계산
            reduction_plan = {}

            for category in adjustable_categories:
                reduction_plan[category] = int(
                    target_reduction
                    * category_budget[category]
                    / available_budget
                )

            # 계산 과정에서 발생한 차액 보정
            remaining_reduction = (
                    target_reduction - sum(reduction_plan.values())
            )

            for category in sorted(
                    adjustable_categories,
                    key=lambda x: (
                            category_budget[x] - reduction_plan[x]
                    ),
                    reverse=True
            ):

                extra = min(
                    remaining_reduction,
                    category_budget[category] - reduction_plan[category]
                )

                reduction_plan[category] += extra
                remaining_reduction -= extra

                if remaining_reduction == 0:
                    break

            st.write("항목별 절감 목표 금액")

            for category, amount in reduction_plan.items():
                st.write(f"**{category}**")

                st.progress(
                    amount / category_budget[category]
                    if category_budget[category] > 0 else 0
                )

                st.write(f"{amount:,}원 절약")

            st.metric(
                "총 절감 목표",
                f"{target_reduction:,}원"
            )

            if over_budget > available_budget:

                remaining = over_budget - available_budget

                st.warning(
                    f"현재 예산 배분으로 조정하기 어려운 금액: "
                    f"{remaining:,}원"
                )

                st.info(
                    "여행 기간을 줄이거나 전체 예산을 "
                    "증액하는 것을 권장합니다."
                )

            else:

                st.success(
                    "제시된 절감 목표를 달성하면 "
                    "총예산 이내로 조정할 수 있습니다."
                )

            # 여행 스타일별 절약 방법
            st.markdown("### 💡 추가 절약 방법")

            if style == "관광":

                st.write("1. 무료 역사 명소를 방문하세요.")
                st.write("2. 무료 전시 및 문화 행사를 활용하세요.")

            elif style == "맛집":

                st.write("1. 가성비 좋은 식당을 이용하세요.")
                st.write("2. 식사별 예산을 정해 지출을 관리하세요.")

            elif style == "힐링":

                st.write("1. 무료 공원이나 산책로를 이용하세요.")
                st.write("2. 자연 명소를 중심으로 여행하세요.")

            elif style == "쇼핑":

                st.write("1. 할인 행사를 적극 활용하세요.")
                st.write("2. 구매 목록을 작성해 불필요한 소비를 줄이세요.")

            st.write("3. 대중교통을 이용해 교통비를 절약하세요.")

        else:

            remaining_budget = total_budget - total_cost

            st.success(
                f"남은 예산: {remaining_budget:,}원"
            )

            st.info(
                "현재 예상 지출은 전체 여행 예산 이내입니다."
            )