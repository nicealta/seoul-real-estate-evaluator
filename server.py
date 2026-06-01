from fastapi import FastAPI, Query
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.middleware.cors import CORSMiddleware
import pandas as pd
import json
import requests
import re
from urllib.parse import quote
import os
import mimetypes

# Windows 환경에서 CSS/JS MIME Type이 text/plain으로 잘못 인식되어 브라우저에서 차단되는 현상 방지
mimetypes.add_type("text/css", ".css")
mimetypes.add_type("application/javascript", ".js")

from data_fetcher import get_data, SEOUL_GU_CODE
from geocoder import get_coordinates, save_cache
from evaluator import evaluate_property_value

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/api/regions")
def get_regions():
    return {"regions": SEOUL_GU_CODE}

@app.get("/api/apartments")
def get_apartments(lawd_cd: str, property_type: str = 'apt'):
    """선택된 구에 거래된 아파트/오피스텔 단지 목록 가나다순 반환"""
    df = get_data(lawd_cd=lawd_cd, property_type=property_type)
    if df.empty or '아파트' not in df.columns:
        return {"apartments": []}
    apts = sorted(df['아파트'].dropna().unique().tolist())
    return {"apartments": apts}

@app.get("/api/areas")
def get_areas(lawd_cd: str, apt_name: str, property_type: str = 'apt'):
    """선택된 아파트/오피스텔 단지의 실제 전용면적군 목록 반환"""
    df = get_data(lawd_cd=lawd_cd, property_type=property_type)
    if df.empty or '아파트' not in df.columns or '전용면적' not in df.columns:
        return {"areas": []}
    filtered = df[df['아파트'] == apt_name]
    areas = sorted(filtered['전용면적'].astype(int).dropna().unique().tolist())
    return {"areas": areas}

@app.get("/api/evaluate")
def evaluate_apartment(lawd_cd: str, apt_name: str, area: int, property_type: str = 'apt'):
    """4대 가치 평가 연산 수행 및 지도 매핑용 위경도 연동"""
    result = evaluate_property_value(lawd_cd, apt_name, area, property_type=property_type)
    
    if "error" not in result:
        raw_df = get_data(lawd_cd=lawd_cd, property_type=property_type)
        filtered = raw_df[(raw_df['아파트'] == apt_name) & (raw_df['전용면적'].astype(int) == area)]
        if not filtered.empty:
            row = filtered.iloc[-1]
            jibun_val = row.get('지번', '')
            if pd.isna(jibun_val): jibun_val = ''
            road_val = row.get('도로명', '')
            if pd.isna(road_val): road_val = ''
            
            loc = get_coordinates(row['법정동'], apt_name, jibun=jibun_val, road=road_val)
            if loc and isinstance(loc, dict) and loc.get('lat') is not None:
                result['lat'] = loc['lat']
                result['lon'] = loc['lon']
                result['road_addr'] = loc.get('road_addr')
            elif loc and isinstance(loc, (list, tuple)) and loc[0] is not None:
                result['lat'] = loc[0]
                result['lon'] = loc[1]
                result['road_addr'] = None
            else:
                result['lat'] = None
                result['lon'] = None
                result['road_addr'] = None
                
            result['법정동'] = row['법정동']
            result['지번'] = jibun_val
            result['도로명'] = road_val
            
            try:
                save_cache()
            except:
                pass
    return result

@app.get("/api/naver-link")
def get_naver_link(query: str):
    """네이버 부동산 매물 바로가기 PC 버그 우회용 스마트 리다이렉터"""
    url = f"https://m.land.naver.com/search/result/{quote(query)}"
    headers = {"User-Agent": "Mozilla/5.0"}
    try:
        r = requests.get(url, headers=headers, allow_redirects=False, timeout=3)
        location = r.headers.get("Location", "")
        match = re.search(r'/complex/info/(\d+)', location)
        if match:
            complex_no = match.group(1)
            target_url = f"https://new.land.naver.com/complexes/{complex_no}"
            return RedirectResponse(url=target_url)
    except:
        pass
    return RedirectResponse(url=f"https://new.land.naver.com/complexes?query={quote(query)}")

# 정적 파일 서빙 - 절대 경로 처리로 실행 Cwd와 무관하게 100% 안정적 로딩 지원
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR = os.path.join(BASE_DIR, "frontend")

os.makedirs(FRONTEND_DIR, exist_ok=True)
app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")

@app.get("/")
def serve_index():
    html_path = os.path.join(FRONTEND_DIR, "index.html")
    if not os.path.exists(html_path):
        return {"error": "index.html not found"}
    return FileResponse(html_path)
