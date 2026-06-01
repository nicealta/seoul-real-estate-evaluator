import pandas as pd
import requests
import xml.etree.ElementTree as ET
from urllib.parse import urlencode, quote_plus
from datetime import datetime
import random
import time
import os
import shutil

SEOUL_GU_CODE = {
    '강남구': '11680', '강동구': '11740', '강북구': '11305', '강서구': '11500',
    '관악구': '11620', '광진구': '11215', '구로구': '11530', '금천구': '11545',
    '노원구': '11350', '도봉구': '11320', '동대문구': '11230', '동작구': '11590',
    '마포구': '11440', '서대문구': '11410', '서초구': '11650', '성동구': '11200',
    '성북구': '11290', '송파구': '11710', '양천구': '11470', '영등포구': '11560',
    '용산구': '11170', '은평구': '11380', '종로구': '11110', '중구': '11140',
    '중랑구': '11260'
}

# 공공데이터포털 API KEY (보안 노출 방지를 위해 환경 변수 우선 사용, 없을 시 기본 인증키 자동 Fallback)
API_KEY = os.environ.get("MOLIT_API_KEY", "7ccd73928f36e35e1c5f4bb952b378b00386a09d0ac3e6e2d23631bdef065d7a")

def check_and_inherit_master_db():
    """
    기존 프로젝트 폴더(seoul_real_estate) 내의 64MB급 매매 마스터 캐시 파일이 있다면
    네트워크 낭비 없이 자동으로 로컬로 복사하여 상속받습니다.
    """
    local_master = "molit_master.pkl"
    parent_master = "../seoul_real_estate/molit_master.pkl"
    
    if not os.path.exists(local_master) and os.path.exists(parent_master):
        try:
            print(f"[LINK] 기존 프로젝트의 대용량 매매 캐시 DB({parent_master})를 상속합니다...")
            shutil.copy2(parent_master, local_master)
            print("[LINK] 캐시 DB 상속 성공!")
        except Exception as e:
            print(f"[WARN] 캐시 DB 상속 실패(수동 API 로딩 전환): {e}")

# 실행 시 캐시 상속 실행
check_and_inherit_master_db()

def fetch_real_estate_data(lawd_cd, yyyymm, property_type='apt'):
    """국토교통부 아파트/오피스텔 매매 실거래 상세 자료 OpenAPI 호출"""
    if not API_KEY or API_KEY.strip() == "":
        return pd.DataFrame()

    if property_type == 'officetel':
        url = 'https://apis.data.go.kr/1613000/RTMSDataSvcOffiTrade/getRTMSDataSvcOffiTrade'
        name_key = 'offiNm'
    else:
        url = 'https://apis.data.go.kr/1613000/RTMSDataSvcAptTradeDev/getRTMSDataSvcAptTradeDev'
        name_key = 'aptNm'

    params = {
        'serviceKey': API_KEY,
        'pageNo': '1',
        'numOfRows': '1000',
        'LAWD_CD': lawd_cd,
        'DEAL_YMD': yyyymm
    }
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
    }
    response = requests.get(url, params=params, headers=headers)
    
    try:
        try:
            root = ET.fromstring(response.content)
        except ET.ParseError as pe:
            print(f"\n[API ERROR] XML 파싱 실패! (MIME: {response.headers.get('Content-Type')}, Status: {response.status_code})")
            print(f"[API ERROR] 실제 서버 응답내용 (앞 300자): {response.text[:300]}")
            raise pe
            
        err_msg = root.find('.//errMsg')
        if err_msg is not None:
            return pd.DataFrame()
            
        items = root.find('.//items')
        if items is None or len(list(items)) == 0:
            return pd.DataFrame()        
            
        data = []
        for item in items:
            row = {}
            for child in item:
                row[child.tag] = child.text.strip() if child.text else None
            data.append(row)
            
        df = pd.DataFrame(data)
        
        rename_dict = {
            name_key: '아파트', 'buildYear': '건축년도', 'dealAmount': '거래금액',
            'dealDay': '일', 'dealMonth': '월', 'dealYear': '년',
            'excluUseAr': '전용면적', 'floor': '층', 'umdNm': '법정동', 'sggCd': '지역코드',
            'aptDong': '동', 'dealingGbn': '거래유형', 'jibun': '지번'
        }
        df.rename(columns=rename_dict, inplace=True)
        
        if '거래금액' in df.columns:
            df['거래금액'] = df['거래금액'].astype(str).str.replace(',', '').str.strip().astype(float)
        if '전용면적' in df.columns:
            df['전용면적'] = df['전용면적'].astype(float)
        if '년' in df.columns:
            df['년'] = df['년'].astype(int)
            
        if 'roadNm' in df.columns:
            def make_road_addr(r):
                if pd.isna(r.get('roadNm')): return ''
                road_str = str(r['roadNm']).strip()
                if not road_str: return ''
                bon = str(r.get('roadNmBonbun', '')).strip()
                bu = str(r.get('roadNmBubun', '')).strip()
                
                addr = road_str
                if bon and bon.isdigit():
                    addr += f" {int(bon)}"
                    if bu and bu.isdigit() and int(bu) > 0:
                        addr += f"-{int(bu)}"
                return addr
            df['도로명'] = df.apply(make_road_addr, axis=1)
        else:
            df['도로명'] = ''
            
        return df
    except Exception as e:
        print(f"{'오피스텔' if property_type == 'officetel' else '아파트'} 매매 API 호출 에러: {e}")
        return pd.DataFrame()

def get_data(lawd_cd='11680', recent_year=2026, recent_month_start=1, recent_month_end=12, property_type='apt'):
    """매매 데이터 조회 (마스터 DB 로컬 캐시 적용)"""
    dfs = []
    target_cds = list(SEOUL_GU_CODE.values()) if lawd_cd == 'ALL' else [lawd_cd]
    
    # 5개년치 수집
    target_yyyymm = []
    now_year = datetime.now().year
    now_month = datetime.now().month
    for y in range(2021, now_year + 1):
        for m in range(1, 13):
            if y == now_year and m > now_month: break
            target_yyyymm.append(f"{y}{str(m).zfill(2)}")
            
    master_file = "molit_officetel_master.pkl" if property_type == 'officetel' else "molit_master.pkl"
    master_df = pd.DataFrame()
    if os.path.exists(master_file):
        try:
            master_df = pd.read_pickle(master_file)
            if not master_df.empty:
                master_df['지역코드'] = master_df['지역코드'].astype(str)
                master_df['년'] = master_df['년'].astype(int)
                master_df['월'] = master_df['월'].astype(int)
        except Exception as e:
            print(f"{property_type} 매매 캐시 로딩 에러:", e)
            
    new_fetched = False
    
    for cd in target_cds:
        for yyyymm in target_yyyymm:
            y = int(yyyymm[:4])
            m = int(yyyymm[4:])
            
            if not master_df.empty:
                cond = (master_df['지역코드'] == str(cd)) & (master_df['년'] == y) & (master_df['월'] == m)
                cached_df = master_df[cond]
                if not cached_df.empty:
                    dfs.append(cached_df)
                    continue
            
            df = fetch_real_estate_data(cd, yyyymm, property_type)
            if not df.empty:
                dfs.append(df)
                master_df = pd.concat([master_df, df], ignore_index=True)
                new_fetched = True
                time.sleep(0.15)
                
    if new_fetched and not master_df.empty:
        try:
            # 오피스텔 등 캐시 파일에 중복을 제거하고 저장
            master_df.drop_duplicates(subset=['지역코드', '아파트', '전용면적', '년', '월', '일', '거래금액', '층'], inplace=True, keep='last')
            master_df.to_pickle(master_file)
        except Exception as e:
            print(f"{property_type} 매매 캐시 백업 저장 오류:", e)
            
    if not dfs:
        return pd.DataFrame()
    return pd.concat(dfs, ignore_index=True)

# ----------------- 전월세 수집 엔진 -----------------
def fetch_rent_data(lawd_cd, yyyymm, property_type='apt'):
    """국토교통부 아파트/오피스텔 전월세 실거래 상세 자료 OpenAPI 호출"""
    if not API_KEY or API_KEY.strip() == "":
        return pd.DataFrame()

    if property_type == 'officetel':
        url = 'https://apis.data.go.kr/1613000/RTMSDataSvcOffiRent/getRTMSDataSvcOffiRent'
        name_key = 'offiNm'
    else:
        url = 'https://apis.data.go.kr/1613000/RTMSDataSvcAptRent/getRTMSDataSvcAptRent'
        name_key = 'aptNm'

    params = {
        'serviceKey': API_KEY,
        'pageNo': '1',
        'numOfRows': '1000',
        'LAWD_CD': lawd_cd,
        'DEAL_YMD': yyyymm
    }
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
    }
    response = requests.get(url, params=params, headers=headers)
    
    try:
        try:
            root = ET.fromstring(response.content)
        except ET.ParseError as pe:
            print(f"\n[API ERROR] XML 파싱 실패! (MIME: {response.headers.get('Content-Type')}, Status: {response.status_code})")
            print(f"[API ERROR] 실제 서버 응답내용 (앞 300자): {response.text[:300]}")
            raise pe
            
        err_msg = root.find('.//errMsg')
        if err_msg is not None:
            return pd.DataFrame()
            
        items = root.find('.//items')
        if items is None or len(list(items)) == 0:
            return pd.DataFrame()        
            
        data = []
        for item in items:
            row = {}
            for child in item:
                row[child.tag] = child.text.strip() if child.text else None
            data.append(row)
            
        df = pd.DataFrame(data)
        
        rename_dict = {
            name_key: '아파트', 'buildYear': '건축년도', 'deposit': '보증금액', 'monthlyRent': '월세금액',
            'dealDay': '일', 'dealMonth': '월', 'dealYear': '년',
            'excluUseAr': '전용면적', 'floor': '층', 'umdNm': '법정동', 'sggCd': '지역코드',
            'aptDong': '동', 'jibun': '지번'
        }
        df.rename(columns=rename_dict, inplace=True)
        
        if '보증금액' in df.columns:
            df['보증금액'] = df['보증금액'].astype(str).str.replace(',', '').str.strip().astype(float)
        if '월세금액' in df.columns:
            df['월세금액'] = df['월세금액'].astype(str).str.replace(',', '').str.strip().astype(float)
        if '전용면적' in df.columns:
            df['전용면적'] = df['전용면적'].astype(float)
        if '년' in df.columns:
            df['년'] = df['년'].astype(int)
        if '월' in df.columns:
            df['월'] = df['월'].astype(int)
        if '일' in df.columns:
            df['일'] = df['일'].astype(int)
            
        return df
    except Exception as e:
        print(f"{'오피스텔' if property_type == 'officetel' else '아파트'} 전월세 API 호출 에러: {e}")
        return pd.DataFrame()

def get_rent_data(lawd_cd='11680', recent_year=2026, recent_month_start=1, recent_month_end=12, property_type='apt'):
    """전월세 데이터 캐싱 수집 (2년치 한정)"""
    dfs = []
    target_cds = list(SEOUL_GU_CODE.values()) if lawd_cd == 'ALL' else [lawd_cd]
    
    target_yyyymm = []
    now_year = datetime.now().year
    now_month = datetime.now().month
    
    start_year = max(2025, now_year - 1)
    for y in range(start_year, now_year + 1):
        for m in range(1, 13):
            if y == now_year and m > now_month: break
            target_yyyymm.append(f"{y}{str(m).zfill(2)}")
            
    rent_master_file = "molit_officetel_rent_master.pkl" if property_type == 'officetel' else "molit_rent_master.pkl"
    rent_master_df = pd.DataFrame()
    if os.path.exists(rent_master_file):
        try:
            rent_master_df = pd.read_pickle(rent_master_file)
            if not rent_master_df.empty:
                rent_master_df['지역코드'] = rent_master_df['지역코드'].astype(str)
                rent_master_df['년'] = rent_master_df['년'].astype(int)
                rent_master_df['월'] = rent_master_df['월'].astype(int)
        except Exception as e:
            print(f"{property_type} 전월세 캐시 로딩 에러:", e)
            
    new_fetched = False
    
    for cd in target_cds:
        for yyyymm in target_yyyymm:
            y = int(yyyymm[:4])
            m = int(yyyymm[4:])
            
            if not rent_master_df.empty:
                cond = (rent_master_df['지역코드'] == str(cd)) & (rent_master_df['년'] == y) & (rent_master_df['월'] == m)
                cached_df = rent_master_df[cond]
                if not cached_df.empty:
                    dfs.append(cached_df)
                    continue
            
            df = fetch_rent_data(cd, yyyymm, property_type)
            if not df.empty:
                dfs.append(df)
                rent_master_df = pd.concat([rent_master_df, df], ignore_index=True)
                new_fetched = True
                time.sleep(0.15)
                
    if new_fetched and not rent_master_df.empty:
        try:
            rent_master_df.drop_duplicates(subset=['지역코드', '아파트', '전용면적', '년', '월', '일', '보증금액', '월세금액', '층'], inplace=True, keep='last')
            rent_master_df.to_pickle(rent_master_file)
        except Exception as e:
            print(f"{property_type} 전월세 캐시 백업 저장 오류:", e)
            
    if not dfs:
        return pd.DataFrame()
    return pd.concat(dfs, ignore_index=True)
