import time
import os
from google import genai
from google.genai import types


def generate_ai_schedule(name, destination, days, people,
                         style_name, budget_name, total_budget,
                         places, restaurants, cafes):

    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        try:
            import streamlit as st
            api_key = st.secrets["GEMINI_API_KEY"]
        except Exception:
            api_key = None

    if not api_key:
        raise ValueError("Gemini API 키를 찾을 수 없습니다.")

    client = genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(
            timeout=120000,
            retry_options=types.HttpRetryOptions(
                attempts=1
            )
        )
    )



    # 실제 CSV 관광지 목록 만들기
    place_list = ""

    for i, place in enumerate(places[:30], 1):
        place_name = place.get("관광지명", "이름 없음")
        address = place.get("_주소", "주소 없음")
        introduction = place.get("관광지소개", "")

        place_list += (
            f"{i}. 장소: {place_name}\n"
            f"   주소: {address}\n"
            f"   소개: {introduction[:150]}\n"
        )
        # 실제 음식점 목록 만들기
    restaurant_list = ""

    for i, restaurant in enumerate(restaurants[:30], 1):
        restaurant_list += (
            f"{i}. 상호명: {restaurant['name']}\n"
            f"   주소: {restaurant['address']}\n"
        )

    # 실제 카페 목록 만들기
    cafe_list = ""

    for i, cafe in enumerate(cafes[:30], 1):
        cafe_list += (
            f"{i}. 상호명: {cafe['name']}\n"
            f"   주소: {cafe['address']}\n"
        )
    # Gemini에게 전달할 프롬프트
    prompt = f"""
너는 여행 일정 전문 AI 플래너야.

[여행자 정보]
이름: {name}
여행 지역: {destination}
여행 기간: {days}일
여행 인원: {people}명
여행 스타일: {style_name}
예산 유형: {budget_name}
전체 여행 예산: {total_budget:,}원

[실제 관광지 데이터]
{place_list}

[실제 음식점 데이터]
{restaurant_list}

[실제 카페 데이터]
{cafe_list}

[일정 생성 조건]

1. 관광지는 제공된 CSV 관광지 목록에서만 선택할 것.
2. 음식점은 제공된 실제 음식점 목록에서만 선택할 것.
3. 카페는 제공된 실제 카페 목록에서만 선택할 것.
4. 모든 장소의 정확한 상호명과 주소를 표시할 것.
5. 실제 데이터에 없는 장소를 절대 만들어내지 말 것.
6. 여행 기간에 맞춰 Day 1부터 마지막 날까지 작성할 것.
7. 점심과 저녁에는 실제 음식점을 추천할 것.
8. 매일 실제 카페를 최소 1곳 추천할 것.
9. 같은 관광지, 음식점, 카페를 반복 추천하지 말 것.
10. 여행 스타일에 맞는 장소를 우선적으로 선택할 것.
11. 관광지 데이터가 부족하면 다른 장소를 임의로 만들지 말 것.
12. 데이터가 부족한 경우 자유시간으로 표시할 것.
13. 여행 동선을 고려하여 가까운 장소끼리 배치할 것.
14. 음식점과 카페도 여행 지역을 벗어나지 않도록 할 것.
15. 장소를 추천하는 이유를 구체적으로 설명할 것.
16. 예산에 맞춰 식사와 관광 일정을 구성할 것.

[여행 스타일별 구성 규칙]

1. 관광
- 역사, 문화, 박물관, 전망대 등 관광 명소 우선 추천.
- 관광지 중심으로 일정을 구성할 것.

2. 맛집
- 실제 음식점과 지역 먹거리 중심으로 구성할 것.
- 음식 관련 시장이나 먹거리 명소를 우선 추천할 것.
- 쇼핑 중심 장소는 추천하지 말 것.

3. 힐링
- 공원, 숲, 해변, 계곡, 자연 명소를 우선 추천할 것.
- 이동이 많지 않고 여유로운 일정으로 구성할 것.

4. 쇼핑
- 전통시장, 쇼핑몰, 상가, 특산물 판매 장소를 우선 추천할 것.
- 쇼핑 장소 중심으로 일정을 구성할 것.

[관광지 중복 방지]

- 여행 전체 기간에 동일한 관광지를 반복하지 말 것.
- 사용 가능한 관광지가 부족하면 새로운 관광지를 만들어내지 말 것.
- 남은 관광지가 없다면 자유시간으로 표시할 것.

[음식점 및 카페 중복 방지]

- 동일한 음식점을 반복하지 말 것.
- 동일한 카페를 반복하지 말 것.
- 실제 데이터에 있는 장소만 추천할 것.
- 데이터가 부족하면 추천을 생략할 것.

한국어로 이해하기 쉽게 작성할 것.

[출력 형식]

Day 1
- 오전:
- 오전 장소 추천 이유:
- 점심:
- 오후:
- 오후 장소 추천 이유:
- 카페: 실제 카페 상호명 (주소)
- 카페 추천 이유:
- 저녁:
- 하루 일정 요약:

여행 기간만큼 반복해서 작성해 줘.

매일 카페를 한 곳씩 추천하고,
실제 카페 데이터에 있는 상호명과 주소를 정확하게 표시해 줘.

마지막에는 전체 여행에 대한 AI 추천 의견도 작성해 줘.
"""

    # Gemini AI 일정 생성 및 자동 재시도
    for attempt in range(3):

        try:
            interaction = client.interactions.create(
                model="gemini-3.5-flash-lite",
                input=prompt,
                timeout=120
            )

            break

        except Exception as e:

            error_code = getattr(e, "code", None)

            if error_code is None:
                error_code = getattr(e, "status_code", None)

            error_message = str(e).lower()

            if error_code is not None:
                try:
                    error_code = int(error_code)
                except (ValueError, TypeError):
                    pass

            if error_code is None:
                for code in [429, 500, 502, 503, 504]:
                    if str(code) in error_message:
                        error_code = code
                        break

            error_type = type(e).__name__.lower()

            retryable = (
                    error_code in [429, 500, 502, 503, 504]
                    or any(word in error_type for word in
                           ["timeout", "connection", "network"])
            )

            if retryable and attempt < 2:

                wait_time = 10 * (2 ** attempt)

                print(
                    f"Gemini 일시적 오류 발생. "
                    f"{wait_time}초 후 재시도합니다."
                )

                time.sleep(wait_time)

            else:
                raise

    if not interaction.output_text:
        raise ValueError("Gemini AI 응답이 비어 있습니다.")

    return interaction.output_text