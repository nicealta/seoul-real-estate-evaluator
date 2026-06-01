import pandas as pd
import numpy as np
import os
from data_fetcher import get_data, get_rent_data, SEOUL_GU_CODE

# 서울시 자치구별 가구 연평균 소득 가중치 정의 (2025~2026 통계청 데이터 기반 추정)
SEOUL_BASE_INCOME = 67000000  # 6,700만 원

GU_INCOME_MULTIPLIER = {
    '강남구': 1.65, '서초구': 1.60, '용산구': 1.45, '송파구': 1.35,
    '성동구': 1.20, '마포구': 1.18, '영등포구': 1.15, '양천구': 1.15,
    '광진구': 1.10, '동작구': 1.10, '중구': 1.05, '서대문구': 1.02,
    '종로구': 1.02, '강동구': 1.00, '성북구': 0.98, '동대문구': 0.96,
    '銀平區': 0.92, '은평구': 0.92, '노원구': 0.90, '관악구': 0.88, '중랑구': 0.86,
    '강서구': 0.98, '구로구': 0.94, '금천구': 0.88, '도봉구': 0.86,
    '강북구': 0.84
}

def get_gu_income(lawd_cd):
    gu_name = None
    for name, code in SEOUL_GU_CODE.items():
        if code == lawd_cd:
            gu_name = name
            break
            
    multiplier = GU_INCOME_MULTIPLIER.get(gu_name, 1.0)
    return int(SEOUL_BASE_INCOME * multiplier)

def evaluate_property_value(lawd_cd, apt_name, area_val, property_type='apt'):
    # 1. 매매 실거래 데이터 가져오기
    raw_sales = get_data(lawd_cd=lawd_cd, property_type=property_type)
    if raw_sales.empty:
        return {"error": "매매 데이터가 존재하지 않습니다."}
        
    sales_df = raw_sales[
        (raw_sales['아파트'] == apt_name) & 
        (raw_sales['전용면적'].astype(int) == int(area_val))
    ].copy()
    
    if sales_df.empty:
        return {"error": f"해당 {'오피스텔' if property_type == 'officetel' else '아파트'} 및 면적군의 매매 거래 정보가 없습니다."}
        
    sales_df = sales_df.sort_values(by=['년', '월', '일'])
    latest_sale = sales_df.iloc[-1]
    
    # 5년 내 역대 최고가(ATH) 조회
    peak_sale_price = sales_df['거래금액'].max()
    peak_sale_row = sales_df[sales_df['거래금액'] == peak_sale_price].iloc[0]
    peak_sale_date = f"{peak_sale_row['년']}-{str(peak_sale_row['월']).zfill(2)}-{str(peak_sale_row['일']).zfill(2)}"
    
    recent_sale_price = latest_sale['거래금액'] 
    recent_sale_date = f"{latest_sale['년']}-{str(latest_sale['월']).zfill(2)}-{str(latest_sale['일']).zfill(2)}"
    recent_sale_floor = latest_sale.get('층', '-')
    
    # 2. 전월세 실거래 데이터 가져오기 (이름 매칭 대신 법정동 + 지번 복합 주소 키 매칭 적용)
    raw_rents = get_rent_data(lawd_cd=lawd_cd, property_type=property_type)
    rents_df = pd.DataFrame()
    
    target_dong = latest_sale['법정동']
    target_jibun = latest_sale.get('지번', '')
    if pd.isna(target_jibun): target_jibun = ''
    target_jibun = str(target_jibun).strip()
    
    if not raw_rents.empty:
        # 1순위: 법정동과 지번이 완벽하게 일치하는 경우 (이름 오타/공백 우회)
        if target_jibun:
            raw_rents['temp_jibun'] = raw_rents['지번'].fillna('').astype(str).str.strip()
            rents_df = raw_rents[
                (raw_rents['법정동'].str.strip() == str(target_dong).strip()) & 
                (raw_rents['temp_jibun'] == target_jibun) &
                (raw_rents['전용면적'].astype(int) == int(area_val))
            ].copy()
            
        # 2순위 대비책(Fallback): 지번 매칭에 실패했거나 지번이 없는 경우 이름 매칭 수행 (공백 제거 후 유연한 매칭)
        if rents_df.empty:
            cleaned_apt_name = str(apt_name).replace(' ', '')
            raw_rents['temp_apt_clean'] = raw_rents['아파트'].fillna('').astype(str).str.replace(' ', '')
            rents_df = raw_rents[
                (raw_rents['temp_apt_clean'] == cleaned_apt_name) & 
                (raw_rents['전용면적'].astype(int) == int(area_val))
            ].copy()
        
    jeonse_price = None
    monthly_deposit = None
    monthly_rent = None
    rent_source_type = "추정치"
    
    if not rents_df.empty:
        rents_df = rents_df.sort_values(by=['년', '월', '일'])
        
        jeonse_df = rents_df[(rents_df['월세금액'].isnull()) | (rents_df['월세금액'] == 0) | (rents_df['월세금액'] == '0')]
        if not jeonse_df.empty:
            latest_jeonse = jeonse_df.iloc[-1]
            jeonse_price = latest_jeonse['보증금액']
            rent_source_type = "실거래가"
            
        monthly_df = rents_df[(rents_df['월세금액'].notnull()) & (rents_df['월세금액'] > 0)]
        if not monthly_df.empty:
            latest_monthly = monthly_df.iloc[-1]
            monthly_deposit = latest_monthly['보증금액']
            monthly_rent = latest_monthly['월세금액']
            
    # ① 전세가율 계산 (오피스텔은 아파트보다 전세가율이 보통 높게 형성됨)
    fallback_jeonse_ratio = 72.0 if property_type == 'officetel' else 53.5
    is_jeonse_fallback = False
    
    if jeonse_price is not None and recent_sale_price > 0:
        jeonse_ratio = round((jeonse_price / recent_sale_price) * 100, 2)
    else:
        jeonse_ratio = fallback_jeonse_ratio
        jeonse_price = recent_sale_price * (fallback_jeonse_ratio / 100)
        is_jeonse_fallback = True
        
    # ② 임대수익률 (Cap Rate) 계산 (오피스텔은 아파트보다 월세 전환율이 높게 형성됨)
    fallback_rent_conversion_rate = 5.8 if property_type == 'officetel' else 4.8 
    
    if monthly_rent is not None and monthly_rent > 0 and (recent_sale_price - monthly_deposit) > 0:
        cap_rate = round((monthly_rent * 12) / (recent_sale_price - monthly_deposit) * 100, 2)
        yield_type = "실제 월세 거래 기준"
    else:
        estimated_annual_rent = jeonse_price * (fallback_rent_conversion_rate / 100)
        cap_rate = round((estimated_annual_rent / recent_sale_price) * 100, 2)
        yield_type = "전세가 기준 전환율 환산 추정치"
        monthly_deposit = jeonse_price
        monthly_rent = int((jeonse_price * (fallback_rent_conversion_rate / 100)) / 12)
        
    # ③ PIR 계산 (오피스텔은 대체로 아파트보다 저렴하여 소득 대비 배수가 낮게 나옴)
    gu_annual_income = get_gu_income(lawd_cd)
    recent_sale_price_won = recent_sale_price * 10000
    pir_val = round(recent_sale_price_won / gu_annual_income, 2)
    
    # 오피스텔에 알맞은 PIR 임계값 조정
    pir_safe_limit = 6.0 if property_type == 'officetel' else 10.0
    pir_normal_limit = 11.0 if property_type == 'officetel' else 18.0
    
    if pir_val <= pir_safe_limit:
        pir_grade = "저평가 (매우 양호)"
        pir_status = "safe"
    elif pir_val <= pir_normal_limit:
        pir_grade = "적정 범위 (보통)"
        pir_status = "normal"
    else:
        pir_grade = "고평가 (주의 필요)"
        pir_status = "caution"
        
    # ④ 평당 단가
    exact_area = float(latest_sale['전용면적'])
    price_per_sqm = round((recent_sale_price * 10000) / exact_area, 0)
    price_per_pyung = round(price_per_sqm * 3.3058, 0)
    
    # ⑤ 최고가 대비 하락률
    drop_ratio = round(((peak_sale_price - recent_sale_price) / peak_sale_price) * 100, 2)
    
    # 종합 스코어 (오피스텔 특성에 부합하게 가치 평가 산식을 보정)
    target_jeonse_ratio = 85.0 if property_type == 'officetel' else 80.0
    target_yield = 7.5 if property_type == 'officetel' else 6.0
    
    score_jeonse = min(100, (jeonse_ratio / target_jeonse_ratio) * 100) * 0.3
    score_pir = max(0, min(100, (1 - (pir_val - (3 if property_type == 'officetel' else 5)) / 25) * 100)) * 0.3
    score_drop = min(100, (drop_ratio / 40) * 100) * 0.2
    score_yield = min(100, (cap_rate / target_yield) * 100) * 0.2
    total_score = round(score_jeonse + score_pir + score_drop + score_yield, 1)
    
    if total_score >= 75:
        overall_grade = "최우수 투자 가치 (강력 매수 추천)"
        overall_status = "safe"
    elif total_score >= 55:
        overall_grade = "우수 가치 (실거주 목적 매수 유효)"
        overall_status = "normal"
    else:
        overall_grade = "신중한 관망 필요 (고평가/낙폭 미미)"
        overall_status = "caution"
        
    # 5개년 시계열
    sales_df['평당가'] = (sales_df['거래금액'] / sales_df['전용면적']) * 3.3058
    trend_grouped = sales_df.groupby('년').agg(
        avg_price=('거래금액', 'mean'),
        trade_count=('거래금액', 'count')
    ).reset_index()
    
    trend_data = []
    for _, r in trend_grouped.iterrows():
        trend_data.append({
            "year": int(r['년']),
            "avg_price_billion": round(r['avg_price'] / 10000, 2),
            "trade_count": int(r['trade_count'])
        })
        
    return {
        "apt_name": apt_name,
        "area": area_val,
        "exact_area": exact_area,
        "property_type": property_type,
        "recent_sale": {
            "price_billion": round(recent_sale_price / 10000, 2),
            "price_raw": int(recent_sale_price),
            "date": recent_sale_date,
            "floor": int(recent_sale_floor) if pd.notna(recent_sale_floor) else "-"
        },
        "peak_sale": {
            "price_billion": round(peak_sale_price / 10000, 2),
            "date": peak_sale_date,
            "drop_ratio": drop_ratio
        },
        "indicators": {
            "jeonse_ratio": {
                "value": jeonse_ratio,
                "price_billion": round(jeonse_price / 10000, 2) if jeonse_price else None,
                "is_fallback": is_jeonse_fallback
            },
            "cap_rate": {
                "value": cap_rate,
                "monthly_deposit": round(monthly_deposit / 10000, 2) if monthly_deposit else None,
                "monthly_rent_ten_thousand": int(monthly_rent) if monthly_rent else None,
                "type": yield_type
            },
            "pir": {
                "value": pir_val,
                "gu_income_million": round(gu_annual_income / 1000000, 1),
                "grade": pir_grade,
                "status": pir_status
            },
            "unit_price": {
                "per_sqm_won": int(price_per_sqm),
                "per_pyung_won": int(price_per_pyung)
            }
        },
        "evaluation": {
            "score": total_score,
            "grade": overall_grade,
            "status": overall_status
        },
        "trends": trend_data
    }

def evaluate_apartment_value(lawd_cd, apt_name, area_val):
    """기존 아파트 가치 평가용 래퍼 함수 (하위 호환성 유지)"""
    return evaluate_property_value(lawd_cd, apt_name, area_val, property_type='apt')
