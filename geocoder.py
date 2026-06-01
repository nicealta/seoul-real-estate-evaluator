import os
import json
import requests
import re
import shutil
from urllib.parse import quote

CACHE_FILE = "geocode_cache.json"
_cache = None

# 회원님께서 발급해주신 네이버 클라우드 Maps API 인증 정보
NAVER_CLIENT_ID = "k4v0jmu2id"
NAVER_CLIENT_SECRET = "aahLsudK7XrDgzkZ4DMpiLKfJp4KfSP1Hd8AlPoX"

def check_and_inherit_geocode_cache():
    """
    기존 프로젝트에 구축되어 있는 지오코딩 좌표 캐시 파일(geocode_cache.json)을
    자동 감지하고 상속 복사합니다.
    """
    parent_cache = "../seoul_real_estate/geocode_cache.json"
    if not os.path.exists(CACHE_FILE) and os.path.exists(parent_cache):
        try:
            print(f"[LINK] 기존 프로젝트의 지오코딩 캐시({parent_cache})를 상속합니다...")
            shutil.copy2(parent_cache, CACHE_FILE)
            print("[LINK] 지오코딩 캐시 상속 성공!")
        except Exception as e:
            print(f"[WARN] 지오코딩 캐시 상속 실패: {e}")

# 캐시 상속 작동
check_and_inherit_geocode_cache()

def load_cache():
    global _cache
    if _cache is not None:
        return _cache
    if os.path.exists(CACHE_FILE):
        try:
            with open(CACHE_FILE, "r", encoding="utf-8") as f:
                _cache = json.load(f)
                return _cache
        except Exception:
            _cache = {}
            return {}
    _cache = {}
    return _cache

def save_cache():
    global _cache
    if _cache is not None:
        with open(CACHE_FILE, "w", encoding="utf-8") as f:
            json.dump(_cache, f, ensure_ascii=False, indent=2)

def search_juso(dong, apt_name):
    url = "https://business.juso.go.kr/addrlink/addrLinkApi.do"
    keyword = f"서울특별시 {dong} {apt_name}".strip()
    params = {
        "confmKey": "devU01TX0FVVEgyMDI2MDMyMzEyMzIwNDExNzc3Mjc=",
        "currentPage": 1,
        "countPerPage": 1,
        "keyword": keyword,
        "resultType": "json"
    }
    try:
        res = requests.get(url, params=params, timeout=3)
        data = res.json()
        juso_list = data.get('results', {}).get('juso', [])
        if juso_list:
            return juso_list[0].get('roadAddr')
    except Exception:
        pass
    return None

def naver_geocode(query):
    url = f"https://maps.apigw.ntruss.com/map-geocode/v2/geocode?query={quote(query)}"
    headers = {
        "X-NCP-APIGW-API-KEY-ID": NAVER_CLIENT_ID,
        "X-NCP-APIGW-API-KEY": NAVER_CLIENT_SECRET
    }
    try:
        res = requests.get(url, headers=headers, timeout=3)
        data = res.json()
        if data.get("status") == "OK" and data.get("addresses"):
            first_match = data["addresses"][0]
            lat = float(first_match["y"])
            lon = float(first_match["x"])
            road = first_match.get("roadAddress", "")
            if not road: 
                road = None
            return {"lat": lat, "lon": lon, "road_addr": road}
    except Exception as e:
        print(f"Naver Geocode Error for {query}:", e)
    return None

def get_coordinates(dong, apt_name, jibun="", road=""):
    cache_dict = load_cache()
    
    if jibun:
        full_address = f"서울특별시 {dong} {jibun} {apt_name}".strip()
    else:
        full_address = f"서울특별시 {dong} {apt_name}".strip()
        
    if full_address in cache_dict:
        cached = cache_dict[full_address]
        if isinstance(cached, (list, tuple)):
            return {"lat": cached[0], "lon": cached[1], "road_addr": None}
        return cached

    if road:
        road_query = f"서울특별시 {road}".strip()
        loc = naver_geocode(road_query)
        if loc:
            cache_dict[full_address] = loc
            return loc

    loc = naver_geocode(full_address)
    if loc:
        cache_dict[full_address] = loc
        return loc

    clean_apt = re.sub(r'\s*\d+~?\d*동', '', apt_name).strip()
    clean_address = f"서울특별시 {dong} {clean_apt}".strip()
    loc = naver_geocode(clean_address)
    if loc:
        cache_dict[full_address] = loc
        return loc
        
    road_address = search_juso(dong, clean_apt)
    if road_address:
        clean_addr = re.sub(r'\(.*?\)', '', road_address).strip()
        loc = naver_geocode(clean_addr)
        if loc:
            cache_dict[full_address] = loc
            return loc
            
    short_address = f"서울특별시 {dong}"
    loc = naver_geocode(short_address)
    if loc:
        cache_dict[full_address] = loc
        return loc
        
    cache_dict[full_address] = None
    return None
