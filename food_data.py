import csv
import os
import glob
import random
import re


BASE_DIR = os.path.dirname(os.path.abspath(__file__))

CACHE_DIR = os.path.join(BASE_DIR, "food_cache")

os.makedirs(CACHE_DIR, exist_ok=True)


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
    "강원특별자치도": "강원",
    "전라남도": "전남",
    "전라북도": "전북",
    "경상남도": "경남",
    "경상북도": "경북",
    "충청남도": "충남",
    "충청북도": "충북"
}


# 영업 중인 업소인지 확인
def is_open(place):

    status = place.get("영업상태명", "").strip()
    detail = place.get("상세영업상태명", "").strip()

    status_text = status + detail

    if any(word in status_text for word in ["폐업", "휴업", "취소", "말소"]):
        return False

    return "영업" in status_text or "정상" in status_text


# CSV 파일 검색
def find_file(prefix):

    files = glob.glob(
        os.path.join(BASE_DIR, prefix + "*")
    )

    files = [
        file for file in files
        if file.lower().endswith(".csv")
    ]

    return files[0] if files else None


# 전국 데이터에서 지역별 업소 추출
def extract_places(file_path, region_keyword, max_items=300, cafe_only=False):

    selected_places = []
    count = 0

    cafe_keywords = [
        "커피", "카페", "다방", "찻집",
        "로스터리", "스타벅스", "이디야",
        "투썸", "메가커피", "컴포즈",
        "빽다방", "할리스", "폴바셋",
        "파스쿠찌", "커피빈", "블루보틀"
    ]

    print("\n전국 데이터 검색 중...")
    print("대상 지역:", region_keyword)

    with open(file_path, "r", encoding="cp949", newline="") as file:

        reader = csv.DictReader(file)

        for place in reader:

            if not is_open(place):
                continue

            name = place.get("사업장명", "").strip()

            address = (
                place.get("도로명주소", "").strip()
                or place.get("지번주소", "").strip()
            )

            if not name or not address:
                continue

            if region_keyword not in address:
                continue

            # 카페만 추출
            if cafe_only:

                search_text = (
                    name
                    + place.get("업태구분명", "")
                    + place.get("위생업태명", "")
                ).lower()

                if not any(keyword in search_text for keyword in cafe_keywords):
                    continue

            count += 1

            result = {
                "name": name,
                "address": address,
                "type": place.get("업태구분명", ""),
                "phone": place.get("전화번호", "")
            }

            # 무작위 표본 추출
            if len(selected_places) < max_items:
                selected_places.append(result)

            else:
                index = random.randint(0, count - 1)

                if index < max_items:
                    selected_places[index] = result

    print("검색된 업소:", count)
    print("추천 데이터 확보:", len(selected_places))

    return selected_places


# 검색 결과 저장
def save_cache(file_path, places):

    fields = ["name", "address", "type", "phone"]

    with open(file_path, "w", encoding="utf-8-sig", newline="") as file:

        writer = csv.DictWriter(file, fieldnames=fields)

        writer.writeheader()
        writer.writerows(places)


# 저장된 검색 결과 불러오기
def load_cache(file_path):

    with open(file_path, "r", encoding="utf-8-sig", newline="") as file:

        return list(csv.DictReader(file))


# 음식점 및 카페 데이터 불러오기
def load_food_data(destination):

    region_keyword = region_aliases.get(
        destination.strip(),
        destination.strip()
    )

    safe_name = re.sub(r'[\\/:*?"<>|]', "_", region_keyword)

    restaurant_cache = os.path.join(
        CACHE_DIR,
        safe_name + "_restaurants.csv"
    )

    cafe_cache = os.path.join(
        CACHE_DIR,
        safe_name + "_cafes.csv"
    )

    # 기존 검색 결과가 있으면 재사용
    if os.path.exists(restaurant_cache) and os.path.exists(cafe_cache):

        print("\n저장된 음식점 데이터를 불러옵니다.")

        restaurants = load_cache(restaurant_cache)
        cafes = load_cache(cafe_cache)

    else:

        restaurant_file = find_file("식품_일반음식점")
        cafe_file = find_file("식품_휴게음식점")

        if not restaurant_file or not cafe_file:
            raise FileNotFoundError("음식점 또는 카페 CSV 파일을 찾을 수 없습니다.")

        print("\n전국 음식점 데이터 분석을 시작합니다.")

        restaurants = extract_places(
            restaurant_file,
            region_keyword
        )

        print("\n전국 카페 데이터 분석을 시작합니다.")

        cafes = extract_places(
            cafe_file,
            region_keyword,
            cafe_only=True
        )

        save_cache(restaurant_cache, restaurants)
        save_cache(cafe_cache, cafes)

    print("\n===================================")
    print("음식점 및 카페 데이터 검색 완료")
    print("===================================")

    print("음식점:", len(restaurants), "개")
    print("카페:", len(cafes), "개")

    return restaurants, cafes


# 단독 실행 테스트
if __name__ == "__main__":

    destination = input("검색할 여행지를 입력하세요: ")

    restaurants, cafes = load_food_data(destination)

    print("\n[음식점 추천 예시]")

    for place in restaurants[:5]:
        print(place["name"], "/", place["address"])

    print("\n[카페 추천 예시]")

    for place in cafes[:5]:
        print(place["name"], "/", place["address"])