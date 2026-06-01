# 📊 Seoul Real Estate Evaluator (서울 부동산 종합 가치 평가기)

> **서울 아파트 및 오피스텔의 국토교통부 실거래 빅데이터를 실시간 추적하고, 4대 핵심 지표를 종합 분석하여 즉시 리포트를 발행하는 프리미엄 웹 스캐너입니다.**

본 프로젝트는 공공데이터포털(Data.go.kr)의 실시간 실거래가 API와 연동하여, 단순 가격 조회를 넘어 자산의 실수요 가치와 고평가 여부를 객관적으로 계량 진단합니다. **Galactic Dark Glassmorphism(우주풍 다크 글라스모피즘)** 테마의 최고급 인터페이스를 제공합니다.

---

## 🚀 Key Features (주요 기능)

### 🏢 아파트 및 🏠 오피스텔 완벽 통합 지원
- 단일 스캐너 안에서 **아파트와 오피스텔의 OpenAPI 수집 채널을 유기적으로 분기 처리**합니다.
- 오피스텔의 특성(높은 전세가율, 높은 월세 전환율)에 부합하도록 평가지표 산식(PIR 정상범위 조정, 자본환원율 타겟 보정)을 커스터마이징 튜닝하여 사실적인 투자 가치를 스캔합니다.

### 📈 객관적 4대 가치 지표 실시간 진단 및 종합 스코어링
1. **전세가율 (실수요 지지선)**: 매매가 대비 전세 가격의 비율을 분석하여 하락장 대출 체력과 갭투자 비용을 진단합니다.
2. **자본환원율 (임대수익률)**: 전월세 전환율 및 실거래 월세 데이터를 환산하여 연간 실제 현금흐름 가치를 판정합니다.
3. **PIR (소득 대비 가격 배수)**: 자치구 가구 연평균 소득 가중치를 대입하여 소득 기준 주택구입 부담 수준을 스캔합니다.
4. **평당 단가 및 ㎡당 단가**: 전용면적 기준 공급 평형 환산 및 면적당 실거래 가격 단가를 자동 정규화합니다.

### 📍 공간 지능 및 비주얼 트렌드 연계
- **Naver Maps API V3 연동**: 법정동, 지번, 도로명을 지오코딩하여 지도 상에 실시간 센터링 및 마킹을 수행합니다.
- **5개년 실거래 시계열 차트**: **Chart.js** 복합 그래프(Mixed Bar/Line)를 통해 연평균 실거래가 추이와 연간 실제 거래량 변동을 직관적으로 시각화합니다.
- **네이버 부동산 매물 바로가기**: 리포팅된 단지의 실제 현재 매물을 원클릭으로 모바일/PC 버그 없이 스마트 조회할 수 있도록 리다이렉션을 제공합니다.

### 💾 트래픽 절감형 대용량 캐싱 (Pickle DB)
- 매번 공공 API를 호출하는 낭비를 예방하기 위해, 아파트와 오피스텔 데이터를 로컬 Pickle 파일(`molit_master.pkl`, `molit_officetel_master.pkl` 등)에 지능적으로 누적 백업 및 조회하여 속도 향상과 API 일일 한도를 절감합니다.

---

## 🛠 Tech Stack (기술 스택)

- **Backend**: FastAPI (Python), Pandas, Requests, XML Parser (Uvicorn ASGI Engine)
- **Frontend**: Vanilla HTML5 / CSS3 (Galactic Dark Glass System), JavaScript (ES6+), Chart.js, Naver Maps API V3
- **DevOps/Storage**: Local Cache (Pickle DB), JSON geocoding cache

---

## 📁 Directory Structure (프로젝트 구조)

```text
seoul_real_estate_evaluator/
│
├── data_fetcher.py       # OpenAPI 데이터 수집 및 Pickle 이원화 로컬 캐싱 엔진
├── evaluator.py          # 아파트·오피스텔 4대 지표 연산 및 지능형 리포팅 가중치 모듈
├── geocoder.py           # 주소 기반 위경도 추출 및 로컬 캐싱 모듈 (Naver Map 연계)
├── server.py             # FastAPI RESTful API 및 정적 파일 서버
│
├── frontend/             # Galactic Dark Glassmorphic 정적 리소스 폴더
│   ├── index.html        # 메인 가치 진단 뷰포트 마크업 (Cache-Busting 장착)
│   ├── styles.css        # 프리미엄 다크 글라스모피즘 스타일 명세서
│   └── script.js         # 비동기 캐스케이드(Cascade) 콤보박스 및 데이터 바인딩 로직
│
├── requirements.txt      # 가상환경 구성 패키지 목록
└── run.bat               # 윈도우 원클릭 자동 환경 구축 및 실행 런처
```

---

## 💻 Installation & Usage (설치 및 실행)

본 프로젝트는 Windows 환경에서 원클릭으로 구동되도록 가상환경 구축 스크립트가 탑재되어 있습니다.

1. **저장소 클론**:
   ```bash
   git clone https://github.com/nicealta/seoul-real-estate-evaluator.git
   cd seoul-real-estate-evaluator
   ```

2. **서버 실행**:
   프로젝트 루트 폴더 내의 **`run.bat`** 파일을 더블 클릭하여 기동합니다. 
   - *자동으로 로컬 가상환경(`.venv`)을 구성하고, 필수 종속 패키지(`requirements.txt`)를 인스톨한 뒤 브라우저를 열어 `http://127.0.0.1:8000`으로 자동 랜딩합니다.*

---

## 🔒 Security (보안 가이드)

본 프로젝트는 공공데이터포털 API 인증키 유출을 근본적으로 차단하기 위해 **환경변수 지향 구조**로 빌드되었습니다.

* **환경변수 우선**: 운영 시스템 환경변수 `MOLIT_API_KEY`가 존재할 시 이를 우선하여 인증을 수행하므로, 코드가 깃허브에 안심하고 공유될 수 있습니다.
* **로컬 설정법**: 개인키를 은밀하게 사용하고 싶으실 경우, 동봉된 `.env.template` 파일의 이름을 `.env`로 바꾸고 본인의 공공 API 인증키를 입력하시면 됩니다. 
* **Fallback 기능**: 만약 어떠한 설정도 하지 않더라도, 개발용 기본 인증키가 예비용으로 자동 대입되어 다운로드 직후 즉시 로컬 실행이 원활하도록 호환성을 유지합니다.

---

## 📄 License

This project is licensed under the MIT License. Feel free to use and customize.
