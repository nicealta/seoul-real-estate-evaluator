// GLOBAL VARIABLES
let evalMapInstance = null;
let evalMarker = null;
let trendChartInstance = null;
let guCodeMap = {};
let currentPropertyType = 'apt';

// DOM ELEMENTS
const evalGuSelect = document.getElementById('evalGuSelect');
const evalAptSelect = document.getElementById('evalAptSelect');
const evalAreaSelect = document.getElementById('evalAreaSelect');
const evaluateBtn = document.getElementById('evaluateBtn');
const evalLoading = document.getElementById('evalLoading');
const evalPlaceholder = document.getElementById('evalPlaceholder');
const evalResultContainer = document.getElementById('evalResultContainer');
const propertyTypeToggle = document.getElementById('propertyTypeToggle');
const lblAptSelect = document.getElementById('lblAptSelect');
const lblMapTitle = document.getElementById('lblMapTitle');

// EVALUATOR RESULT FIELDS
const resAptTag = document.getElementById('resAptTag');
const resScoreVal = document.getElementById('resScoreVal');
const resScoreCircle = document.getElementById('resScoreCircle');
const resGradeVal = document.getElementById('resGradeVal');
const resGradeDesc = document.getElementById('resGradeDesc');
const resAddrText = document.getElementById('resAddrText');
const indJeonseVal = document.getElementById('indJeonseVal');
const indJeonseProgress = document.getElementById('indJeonseProgress');
const indJeonseDesc = document.getElementById('indJeonseDesc');
const indYieldVal = document.getElementById('indYieldVal');
const indYieldProgress = document.getElementById('indYieldProgress');
const indYieldDesc = document.getElementById('indYieldDesc');
const indPirVal = document.getElementById('indPirVal');
const indPirBadge = document.getElementById('indPirBadge');
const indPirDesc = document.getElementById('indPirDesc');
const indPyungVal = document.getElementById('indPyungVal');
const indSqmVal = document.getElementById('indSqmVal');
const indPyungDesc = document.getElementById('indPyungDesc');
const resReportBox = document.getElementById('resReportBox');
const btnNaverLand = document.getElementById('btnNaverLand');

// 1. INITIALIZATION ON DOCUMENT LOAD
document.addEventListener('DOMContentLoaded', () => {
    initMap();
    fetchRegions();
    initEvaluatorEvents();
});

// 2. MAP INITIALIZATION (Naver Maps)
function initMap() {
    const seoulCenter = new naver.maps.LatLng(37.5665, 126.9780);
    const evalMapDiv = document.getElementById('evalMap');
    if (evalMapDiv) {
        evalMapInstance = new naver.maps.Map(evalMapDiv, {
            center: seoulCenter,
            zoom: 14,
            zoomControl: true
        });
    }
}

// 3. REGION LOAD FROM BACKEND
async function fetchRegions() {
    try {
        const response = await fetch('/api/regions');
        const data = await response.json();
        
        guCodeMap = data.regions;
        
        let evalGuOptions = '<option value="">-- 구 선택 --</option>';
        const sortedGus = Object.keys(guCodeMap).sort();
        
        sortedGus.forEach(guName => {
            const code = guCodeMap[guName];
            evalGuOptions += `<option value="${code}">${guName}</option>`;
        });
        
        evalGuSelect.innerHTML = evalGuOptions;
        
    } catch (err) {
        console.error("지역구 목록 로딩 실패:", err);
    }
}

// 4. MULTI-STAGE COMBO BOX CASCADE LOGIC
function initEvaluatorEvents() {
    // 0단계: 부동산 유형 토글 선택 시 -> 상태 초기화 및 아파트/오피스텔 라벨 변경
    if (propertyTypeToggle) {
        propertyTypeToggle.addEventListener('click', (e) => {
            const btn = e.target.closest('.type-btn');
            if (!btn || btn.classList.contains('active')) return;
            
            // 기존 active 클래스 제거 및 신규 추가
            propertyTypeToggle.querySelectorAll('.type-btn').forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            
            // 유형 상태 업데이트
            currentPropertyType = btn.dataset.type;
            
            // UI 텍스트 변경
            if (currentPropertyType === 'officetel') {
                lblAptSelect.innerText = '오피스텔 단지명';
                lblMapTitle.innerText = '📍 오피스텔 단지 정밀 위치';
                evalAptSelect.innerHTML = '<option value="">-- 오피스텔을 선택해 주세요 --</option>';
            } else {
                lblAptSelect.innerText = '아파트 단지명';
                lblMapTitle.innerText = '📍 아파트 단지 정밀 위치';
                evalAptSelect.innerHTML = '<option value="">-- 아파트를 선택해 주세요 --</option>';
            }
            
            // 연쇄적인 콤보박스 상태 리셋
            evalGuSelect.value = "";
            evalAptSelect.disabled = true;
            evalAreaSelect.innerHTML = '<option value="">-- 면적을 선택해 주세요 --</option>';
            evalAreaSelect.disabled = true;
            evaluateBtn.disabled = true;
        });
    }

    // 1단계: 구 선택 시 -> 아파트 콤보박스 활성화
    evalGuSelect.addEventListener('change', async () => {
        const lawdCd = evalGuSelect.value;
        
        evalAptSelect.innerHTML = `<option value="">-- ${currentPropertyType === 'officetel' ? '오피스텔을' : '아파트를'} 선택해 주세요 --</option>`;
        evalAptSelect.disabled = true;
        evalAreaSelect.innerHTML = '<option value="">-- 면적을 선택해 주세요 --</option>';
        evalAreaSelect.disabled = true;
        evaluateBtn.disabled = true;
        
        if (!lawdCd) return;
        
        try {
            evalLoading.classList.remove('hidden');
            const response = await fetch(`/api/apartments?lawd_cd=${lawdCd}&property_type=${currentPropertyType}`);
            const data = await response.json();
            
            const aptList = data.apartments || [];
            if (aptList.length === 0) {
                evalAptSelect.innerHTML = `<option value="">거래 이력이 있는 ${currentPropertyType === 'officetel' ? '오피스텔이' : '아파트가'} 없습니다</option>`;
                return;
            }
            
            let options = `<option value="">-- ${currentPropertyType === 'officetel' ? '오피스텔' : '아파트'} 단지명 선택 --</option>`;
            aptList.forEach(apt => {
                options += `<option value="${encodeURIComponent(apt)}">${apt}</option>`;
            });
            evalAptSelect.innerHTML = options;
            evalAptSelect.disabled = false;
            
        } catch (err) {
            console.error("단지 목록 로드 실패:", err);
        } finally {
            evalLoading.classList.add('hidden');
        }
    });
    
    // 2단계: 아파트 단지명 선택 시 -> 전용면적 콤보박스 활성화
    evalAptSelect.addEventListener('change', async () => {
        const lawdCd = evalGuSelect.value;
        const aptName = decodeURIComponent(evalAptSelect.value);
        
        evalAreaSelect.innerHTML = '<option value="">-- 면적을 선택해 주세요 --</option>';
        evalAreaSelect.disabled = true;
        evaluateBtn.disabled = true;
        
        if (!aptName || evalAptSelect.value === "") return;
        
        try {
            evalLoading.classList.remove('hidden');
            const response = await fetch(`/api/areas?lawd_cd=${lawdCd}&apt_name=${encodeURIComponent(aptName)}&property_type=${currentPropertyType}`);
            const data = await response.json();
            
            const areaList = data.areas || [];
            if (areaList.length === 0) {
                evalAreaSelect.innerHTML = '<option value="">거래 이력이 있는 평형이 없습니다</option>';
                return;
            }
            
            let options = '<option value="">-- 전용면적군 선택 (㎡) --</option>';
            areaList.forEach(area => {
                const pyeong = Math.round(area * 0.3025);
                options += `<option value="${area}">${area}㎡ (약 ${pyeong}평형)</option>`;
            });
            evalAreaSelect.innerHTML = options;
            evalAreaSelect.disabled = false;
            
        } catch (err) {
            console.error("면적 목록 로드 실패:", err);
        } finally {
            evalLoading.classList.add('hidden');
        }
    });
    
    // 3단계: 전용면적 선택 시 -> 종합 평가 실행 버튼 활성화
    evalAreaSelect.addEventListener('change', () => {
        const area = evalAreaSelect.value;
        evaluateBtn.disabled = !area;
    });
    
    // 최종 실행 버튼 클릭 이벤트
    evaluateBtn.addEventListener('click', runEvaluator);
}

// 5. EVALUATOR COMPREHENSIVE CALCULATION LOGIC
async function runEvaluator() {
    evalLoading.classList.remove('hidden');
    
    const lawdCd = evalGuSelect.value;
    const aptName = decodeURIComponent(evalAptSelect.value);
    const area = evalAreaSelect.value;
    
    try {
        const response = await fetch(`/api/evaluate?lawd_cd=${lawdCd}&apt_name=${encodeURIComponent(aptName)}&area=${area}&property_type=${currentPropertyType}`);
        const result = await response.json();
        
        if (result.error) {
            alert(`평가 실패: ${result.error}`);
            return;
        }
        
        evalPlaceholder.classList.add('hidden');
        evalResultContainer.classList.remove('hidden');
        
        // --- 1. 종합 등급 & 평가 스코어 패널 바인딩 ---
        resAptTag.innerText = `${result.apt_name} [${result.area}㎡]`;
        resScoreVal.innerText = result.evaluation.score;
        resGradeVal.innerText = result.evaluation.grade;
        
        resScoreCircle.className = 'score-circle';
        resScoreCircle.classList.add(`status-${result.evaluation.status}`);
        
        // --- 2. 4대 가치 지표 카드 바인딩 ---
        const isOfficetel = currentPropertyType === 'officetel';
        
        // ① 전세가율
        const jsVal = result.indicators.jeonse_ratio.value;
        indJeonseVal.innerText = `${jsVal}%`;
        indJeonseProgress.className = 'progress-bar';
        
        const safeLimit = isOfficetel ? 75 : 60;
        const normalLimit = isOfficetel ? 65 : 50;
        indJeonseProgress.classList.add(`status-${jsVal >= safeLimit ? 'safe' : (jsVal >= normalLimit ? 'normal' : 'caution')}`);
        indJeonseProgress.style.width = `${Math.min(100, jsVal)}%`;
        
        const jsBillion = result.indicators.jeonse_ratio.price_billion;
        const jsType = result.indicators.jeonse_ratio.is_fallback ? '<span class="badge caution-val">구 평균 기준 대입</span>' : '<span class="badge safe-val">실거래 기반</span>';
        indJeonseDesc.innerHTML = `최근 전세가: <strong>${jsBillion}억</strong> (${jsType})`;
        
        // ② 임대수익률 (자본환원율)
        const ydVal = result.indicators.cap_rate.value;
        indYieldVal.innerText = `${ydVal}%`;
        indYieldProgress.className = 'progress-bar';
        
        const safeYield = isOfficetel ? 5.5 : 4.5;
        const normalYield = isOfficetel ? 4.5 : 3.5;
        indYieldProgress.classList.add(`status-${ydVal >= safeYield ? 'safe' : (ydVal >= normalYield ? 'normal' : 'caution')}`);
        indYieldProgress.style.width = `${Math.min(100, (ydVal / (isOfficetel ? 8.0 : 6.0)) * 100)}%`;
        
        const ydDeposit = result.indicators.cap_rate.monthly_deposit;
        const ydRent = result.indicators.cap_rate.monthly_rent_ten_thousand;
        const ydType = result.indicators.cap_rate.type;
        indYieldDesc.innerHTML = `연수익 기준: <strong>보증금 ${ydDeposit}억 / 월 ${ydRent}만</strong><br><small class="type-sub">(${ydType})</small>`;
        
        // ③ PIR (소득 대비 가격)
        const pirVal = result.indicators.pir.value;
        indPirVal.innerText = `${pirVal} 배`;
        indPirBadge.innerText = result.indicators.pir.grade;
        indPirBadge.className = 'status-badge';
        indPirBadge.classList.add(`status-${result.indicators.pir.status}`);
        
        const guIncome = result.indicators.pir.gu_income_million;
        indPirDesc.innerHTML = `구 가구 평균소득: <strong>연 ${guIncome}만 원</strong> 대비 매매 비용 배수`;
        
        // ④ 평당 단가
        const pyungPrice = Math.round(result.indicators.unit_price.per_pyung_won / 10000);
        const sqmPrice = Math.round(result.indicators.unit_price.per_sqm_won / 10000);
        indPyungVal.innerText = `평당 ${pyungPrice.toLocaleString()}만 원`;
        indSqmVal.innerText = `㎡당 ${sqmPrice.toLocaleString()}만 원`;
        indPyungDesc.innerHTML = `실제 전용면적: <strong>${result.exact_area.toFixed(2)}㎡</strong> (공급 환산 약 ${Math.round(result.exact_area * 0.3025)}평형)`;
        
        // --- 3. 종합 정밀 진단 리포트 박스 자동 완성 ---
        const reportText = generateReportText(result);
        resReportBox.innerHTML = reportText;
        
        // 네이버 부동산 스마트 링크 연결 (오피스텔은 검색 쿼리에 오피스텔 명시로 정확한 매물 조회 유도)
        const searchQuery = `${result.법정동} ${result.apt_name}${isOfficetel ? ' 오피스텔' : ''}`;
        btnNaverLand.href = `/api/naver-link?query=${encodeURIComponent(searchQuery)}`;
        
        // --- 4. 지오코딩 주소 및 네이버 지도 센터링 ---
        const roadAddr = result.road_addr || `서울특별시 ${result.법정동} ${result.지번}`;
        resAddrText.innerText = roadAddr;
        
        if (result.lat && result.lon && evalMapInstance) {
            setTimeout(() => {
                window.dispatchEvent(new Event('resize'));
                const targetLatLng = new naver.maps.LatLng(result.lat, result.lon);
                evalMapInstance.setCenter(targetLatLng);
                evalMapInstance.setZoom(15);
                
                if (evalMarker) evalMarker.setMap(null);
                
                evalMarker = new naver.maps.Marker({
                    position: targetLatLng,
                    map: evalMapInstance,
                    title: result.apt_name,
                    icon: {
                        content: `
                            <div class="custom-marker active" style="background-color: #EF4444">
                                <div class="marker-rank">⭐</div>
                                <div class="marker-label">${result.apt_name}</div>
                            </div>
                        `,
                        anchor: new naver.maps.Point(12, 12)
                    }
                });
            }, 100);
        }
        
        // --- 5. Chart.js 가격 추이 그래프 바인딩 ---
        buildTrendChart(result.trends);
        
    } catch (err) {
        console.error("종합 평가 도중 에러 발생:", err);
        alert("데이터 수집 중 오류가 발생하였습니다. 인터넷 연결 및 API 상태를 확인해 주세요.");
    } finally {
        evalLoading.classList.add('hidden');
    }
}

// 6. DYNAMIC EVALUATION REPORT GENERATION
function generateReportText(data) {
    const saleInfo = data.recent_sale;
    const peakInfo = data.peak_sale;
    const jsInfo = data.indicators.jeonse_ratio;
    const capInfo = data.indicators.cap_rate;
    const pirInfo = data.indicators.pir;
    const score = data.evaluation.score;
    const isOfficetel = data.property_type === 'officetel';
    const propType = isOfficetel ? '오피스텔' : '아파트';
    
    let report = '';
    
    if (score >= 75) {
        report += `<p class="report-lead highlight-green">🥇 <strong>투자 및 실거주 가치가 극히 우수한 "강력 매수" 자산입니다.</strong></p>`;
    } else if (score >= 55) {
        report += `<p class="report-lead highlight-blue">🥈 <strong>실거주 만족도가 우수하며 시세 안정성이 우수한 "안정적 매수" 자산입니다.</strong></p>`;
    } else {
        report += `<p class="report-lead highlight-red">⚠️ <strong>매수 매리트가 크지 않으며 보수적인 관점에서의 관망이 권장되는 자산입니다.</strong></p>`;
    }
    
    report += `<ul class="report-bullets">`;
    
    if (peakInfo.drop_ratio >= 25) {
        report += `<li><strong>가격 낙폭 및 메리트:</strong> 최고점 <strong>${peakInfo.price_billion}억</strong> 대비 현재 실거래가가 <strong>-${peakInfo.drop_ratio}%</strong> 수준으로 큰 낙폭을 기록하고 있어 <strong>확실한 안전마진(Safety Margin)</strong>이 확보된 상태입니다.</li>`;
    } else if (peakInfo.drop_ratio >= 10) {
        report += `<li><strong>가격 낙폭 및 메리트:</strong> 최고점 <strong>${peakInfo.price_billion}억</strong> 대비 <strong>-${peakInfo.drop_ratio}%</strong> 하락해 있으며, 완만하게 거품이 정제되어 적절한 가격 조정 단계를 거쳤습니다.</li>`;
    } else {
        report += `<li><strong>가격 낙폭 및 메리트:</strong> 전고점 대비 하락률이 <strong>-${peakInfo.drop_ratio}%</strong>로 하락폭이 미미하여, 가격 부담감이 아직 남아있는 고점 국면일 가능성이 높습니다.</li>`;
    }
    
    const highJeonse = isOfficetel ? 80 : 60;
    const midJeonse = isOfficetel ? 70 : 50;
    
    if (jsInfo.value >= highJeonse) {
        report += `<li><strong>전세가율 (실수요 지지선):</strong> 전세가율이 <strong>${jsInfo.value}%</strong>로 대단히 높은 수준입니다. 이는 튼튼한 거주 가치가 하락장을 지지해 주기 때문에 추가 하락 리스크가 매우 적고 ${isOfficetel ? '투자' : '갭투자'} 비용도 적음을 뜻합니다.</li>`;
    } else if (jsInfo.value >= midJeonse) {
        const avgRatio = isOfficetel ? '72%' : '53%';
        report += `<li><strong>전세가율 (실수요 지지선):</strong> 전세가율은 <strong>${jsInfo.value}%</strong> 수준으로 서울 ${propType} 평균(약 ${avgRatio}) 수준에 준하여 가격의 지지력이 무난하게 갖춰져 있습니다.</li>`;
    } else {
        report += `<li><strong>전세가율 (실수요 지지선):</strong> 전세가율이 <strong>${jsInfo.value}%</strong>로 상당히 낮습니다. 사용 가치에 비해 매매 가격에 미래 상승 호재나 거품이 과다 반영되어 있어 시장이 흔들릴 때 변동폭이 클 수 있습니다.</li>`;
    }
    
    const safePir = isOfficetel ? 6.0 : 10.0;
    const normalPir = isOfficetel ? 11.0 : 18.0;
    
    if (pirInfo.value <= safePir) {
        report += `<li><strong>소득 대비 가격 (PIR):</strong> 가계 소득 대비 주택 가격 비율인 PIR이 <strong>${pirInfo.value}배</strong>로 하위 수준에 위치해 주택 매입 가격이 실수요자 소득에 비추어 <strong>매우 가성비 높고 대출 상환 부담이 경미함</strong>을 의미합니다.</li>`;
    } else if (pirInfo.value <= normalPir) {
        report += `<li><strong>소득 대비 가격 (PIR):</strong> PIR은 <strong>${pirInfo.value}배</strong>로, 자치구 소득 수준에 걸맞은 <strong>적정한 소득 비중</strong>을 유지하고 있어 자산 가격에 무리가 가지 않습니다.</li>`;
    } else {
        report += `<li><strong>소득 대비 가격 (PIR):</strong> PIR이 <strong>${pirInfo.value}배</strong>로 상당히 높습니다. 이는 소득을 단 한 푼도 쓰지 않고 무려 ${Math.round(pirInfo.value)}년 이상 모아야 살 수 있는 집값으로 가계 상환 체력 대비 <strong>고평가 압력</strong>이 큰 수준입니다.</li>`;
    }
    
    const targetYield = isOfficetel ? 5.5 : 4.5;
    if (capInfo.value >= targetYield) {
        report += `<li><strong>임대수익률 (자본환원율):</strong> 임대수익률은 <strong>연 ${capInfo.value}%</strong>로 시중 예금 금리를 크게 상회하는 <strong>매우 훌륭한 월세 현금흐름 창출 가치</strong>를 입증하고 있어 ${isOfficetel ? '수익형 월세 투자' : '갭투자 및 월세 세팅형 투자'} 모두에 탁월합니다.</li>`;
    } else {
        report += `<li><strong>임대수익률 (자본환원율):</strong> 임대수익률은 <strong>연 ${capInfo.value}%</strong> 수준으로 자산 가격 대비 임대 수입 매리트가 무난하거나 다소 약하므로, 월세 세팅보다는 향후 ${isOfficetel ? '수익률 개선 시점 관망' : '시세 차익(Capital Gain) 위주의 접근'}이 요구됩니다.</li>`;
    }
    
    report += `</ul>`;
    
    return report;
}

// 7. CHART.JS MIXED LINE/BAR GRAPH GENERATION
function buildTrendChart(trends) {
    if (!trends || trends.length === 0) return;
    
    const years = trends.map(t => `${t.year}년`);
    const prices = trends.map(t => t.avg_price_billion);
    const counts = trends.map(t => t.trade_count);
    
    if (trendChartInstance) {
        trendChartInstance.destroy();
    }
    
    const ctx = document.getElementById('trendChart').getContext('2d');
    
    trendChartInstance = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: years,
            datasets: [
                {
                    label: '연평균 매매 실거래가 (단위: 억)',
                    data: prices,
                    type: 'line',
                    borderColor: '#10B981',
                    borderWidth: 3,
                    fill: false,
                    yAxisID: 'y-price',
                    tension: 0.15,
                    pointBackgroundColor: '#10B981',
                    pointRadius: 5
                },
                {
                    label: '연간 거래 거래량 (건수)',
                    data: counts,
                    backgroundColor: 'rgba(59, 130, 246, 0.2)',
                    borderColor: '#3B82F6',
                    borderWidth: 1.5,
                    yAxisID: 'y-count'
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            interaction: {
                mode: 'index',
                intersect: false
            },
            plugins: {
                legend: {
                    position: 'top',
                    labels: {
                        color: '#ddd',
                        font: {
                            family: 'Pretendard'
                        }
                    }
                }
            },
            scales: {
                x: {
                    grid: {
                        color: 'rgba(255, 255, 255, 0.05)'
                    },
                    ticks: {
                        color: '#bbb',
                        font: {
                            family: 'Pretendard'
                        }
                    }
                },
                'y-price': {
                    type: 'linear',
                    position: 'left',
                    grid: {
                        color: 'rgba(255, 255, 255, 0.05)'
                    },
                    ticks: {
                        color: '#bbb',
                        font: {
                            family: 'Pretendard'
                        },
                        callback: function(value) {
                            return value + '억';
                        }
                    },
                    title: {
                        display: true,
                        text: '실거래가 (억)',
                        color: '#bbb'
                    }
                },
                'y-count': {
                    type: 'linear',
                    position: 'right',
                    grid: {
                        drawOnChartArea: false
                    },
                    ticks: {
                        color: '#bbb',
                        font: {
                            family: 'Pretendard'
                        }
                    },
                    title: {
                        display: true,
                        text: '거래량 (건)',
                        color: '#bbb'
                    }
                }
            }
        }
    });
}
