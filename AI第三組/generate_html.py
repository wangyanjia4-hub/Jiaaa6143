"""
HTML 靜態與互動頁面生成器 (generate_html.py)
將歷史數據、標竿事件庫與計算邏輯整合成可直接在瀏覽器雙擊開啟的獨立互動網頁 (index.html)。
"""

import json
import os
import pandas as pd
from config import DEFAULT_ASSETS, EVENT_CATEGORIES, TIME_WINDOWS, CACHE_DIR
from sample_events import SAMPLE_EVENTS
from market_data import MarketDataManager
from calculator import EventCalculator
from history_comparator import HistoryComparator


def export_standalone_html(output_file: str = "index.html"):
    dm = MarketDataManager()
    dm.preload_all_assets()

    # 提取精簡歷史收盤價資料字典 {ticker: {date_str: close_price}}
    prices_data = {}
    for key, info in DEFAULT_ASSETS.items():
        ticker = info["ticker"]
        df = dm.fetch_history(ticker)
        prices_data[key] = {
            d.isoformat(): round(float(df.loc[d, "Close"]), 4)
            for d in df.index if pd.notnull(df.loc[d, "Close"])
        }

    # 序列化配置與資料
    json_prices = json.dumps(prices_data, ensure_ascii=False)
    json_events = json.dumps(SAMPLE_EVENTS, ensure_ascii=False)
    json_assets = json.dumps(DEFAULT_ASSETS, ensure_ascii=False)
    json_categories = json.dumps(EVENT_CATEGORIES, ensure_ascii=False)
    json_windows = json.dumps(TIME_WINDOWS)

    html_content = f"""<!DOCTYPE html>
<html lang="zh-TW">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>重大事件跨市場反應分析工具 | AI 第三組</title>
    <!-- Bootstrap 5 CSS & FontAwesome -->
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.1/css/all.min.css">
    <!-- Plotly.js -->
    <script src="https://cdn.plot.ly/plotly-2.29.1.min.js"></script>
    <style>
        :root {{
            --primary-navy: #1E3A8A;
            --accent-blue: #3B82F6;
            --bg-light: #F8FAFC;
            --card-border: #E2E8F0;
        }}
        body {{
            background-color: var(--bg-light);
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
            color: #1E293B;
        }}
        .navbar-custom {{
            background: linear-gradient(135deg, #1E3A8A 0%, #0F172A 100%);
            box-shadow: 0 4px 6px -1px rgba(0,0,0,0.1);
        }}
        .disclaimer-banner {{
            background-color: #FEF3C7;
            border-left: 5px solid #F59E0B;
            color: #92400E;
            padding: 12px 18px;
            border-radius: 6px;
            margin-bottom: 20px;
            font-size: 0.95rem;
        }}
        .card {{
            border: 1px solid var(--card-border);
            border-radius: 10px;
            box-shadow: 0 1px 3px rgba(0,0,0,0.05);
            margin-bottom: 20px;
        }}
        .card-header-custom {{
            background-color: #FFFFFF;
            border-bottom: 1px solid var(--card-border);
            font-weight: 600;
            color: var(--primary-navy);
            padding: 12px 20px;
        }}
        .table-custom th {{
            background-color: #F1F5F9;
            color: #475569;
            font-weight: 600;
            text-align: center;
        }}
        .badge-up {{
            background-color: #DCFCE7;
            color: #15803D;
            font-weight: 600;
            padding: 6px 10px;
            border-radius: 6px;
            display: inline-block;
        }}
        .badge-down {{
            background-color: #FEE2E2;
            color: #B91C1C;
            font-weight: 600;
            padding: 6px 10px;
            border-radius: 6px;
            display: inline-block;
        }}
        .badge-pending {{
            background-color: #F1F5F9;
            color: #64748B;
            font-style: italic;
            padding: 6px 10px;
            border-radius: 6px;
            display: inline-block;
        }}
        .stat-card {{
            background: #FFFFFF;
            border: 1px solid var(--card-border);
            border-radius: 8px;
            padding: 14px;
            text-align: center;
        }}
        .stat-value {{
            font-size: 1.5rem;
            font-weight: 700;
            color: var(--primary-navy);
        }}
        .stat-label {{
            font-size: 0.85rem;
            color: #64748B;
        }}
    </style>
</head>
<body>

    <!-- 頂部導航 -->
    <nav class="navbar navbar-dark navbar-custom py-3">
        <div class="container-fluid px-4">
            <span class="navbar-brand mb-0 h1 fs-4 fw-bold">
                <i class="fa-solid fa-chart-line me-2"></i>重大事件跨市場反應分析工具
            </span>
            <span class="badge bg-primary fs-6">AI 第三組</span>
        </div>
    </nav>

    <div class="container-fluid px-4 py-4">
        
        <!-- 免責聲明 -->
        <div class="disclaimer-banner">
            <i class="fa-solid fa-triangle-exclamation me-2"></i>
            <strong>工具定位與限制說明</strong>：本工具依據官方公布日，分析事件發生後美元、日圓、黃金、台積電、英特爾之實際市場反應，作為決策結構化參考。
            <strong>不宣稱預測未來，亦不構成任何投資或買賣建議</strong>。未滿足之觀察期將明確標記為「尚未完成」。
        </div>

        <div class="row">
            <!-- 左側操作與事件設定 -->
            <div class="col-lg-4 col-xl-3">
                <div class="card">
                    <div class="card-header-custom">
                        <i class="fa-solid fa-sliders me-2"></i>事件設定與選擇
                    </div>
                    <div class="card-body">
                        <!-- 輸入模式切換 -->
                        <div class="mb-3">
                            <label class="form-label fw-bold">選擇輸入方式</label>
                            <select id="selectMode" class="form-select" onchange="toggleMode()">
                                <option value="preset">選擇內建標竿事件 (即時展示)</option>
                                <option value="custom">自訂輸入事件與日期</option>
                            </select>
                        </div>

                        <!-- 模式 1: 預設標竿事件 -->
                        <div id="presetArea" class="mb-3">
                            <label class="form-label fw-bold">選擇歷史重大事件</label>
                            <select id="selectPreset" class="form-select" onchange="onPresetSelected()">
                            </select>
                        </div>

                        <!-- 模式 2: 自訂輸入 -->
                        <div id="customArea" class="mb-3 d-none">
                            <div class="mb-2">
                                <label class="form-label fw-bold">事件名稱</label>
                                <input type="text" id="customEventName" class="form-control" value="美國宣布半導體出口管制措施">
                            </div>
                            <div class="mb-2">
                                <label class="form-label fw-bold">官方公布日期 (YYYY-MM-DD)</label>
                                <input type="date" id="customOfficialDate" class="form-control" value="2022-10-07">
                            </div>
                            <div class="mb-2">
                                <label class="form-label fw-bold">大分類</label>
                                <select id="customCategory" class="form-select" onchange="updateSubcategories()">
                                </select>
                            </div>
                            <div class="mb-2">
                                <label class="form-label fw-bold">子分類</label>
                                <select id="customSubcategory" class="form-select">
                                </select>
                            </div>
                            <div class="mb-2">
                                <label class="form-label fw-bold">事件摘要</label>
                                <textarea id="customSummary" class="form-control" rows="2">美國商務部BIS發布最嚴格先進晶片與設備出口限制。</textarea>
                            </div>
                            <button class="btn btn-primary w-100 mt-2" onclick="onCustomSubmit()">
                                <i class="fa-solid fa-bolt me-1"></i>執行自訂分析
                            </button>
                        </div>

                        <hr>

                        <!-- 匯出報告按鈕 -->
                        <button class="btn btn-outline-success w-100" onclick="exportMarkdownReport()">
                            <i class="fa-solid fa-file-arrow-down me-1"></i>下載 Markdown 報告
                        </button>
                    </div>
                </div>

                <!-- 事件中繼卡片 -->
                <div class="card">
                    <div class="card-header-custom">
                        <i class="fa-solid fa-circle-info me-2"></i>事件基本資訊
                    </div>
                    <div class="card-body">
                        <p class="mb-2"><strong>事件名稱：</strong><span id="infoName">-</span></p>
                        <p class="mb-2"><strong>公布日期：</strong><span class="badge bg-dark" id="infoDate">-</span></p>
                        <p class="mb-2"><strong>分類階層：</strong><br><span class="badge bg-primary me-1" id="infoCat">-</span><span class="badge bg-info text-dark" id="infoSubcat">-</span></p>
                        <p class="mb-2"><strong>公布日可信度：</strong><span class="badge bg-success" id="infoConfidence">確定</span></p>
                        <p class="mb-0"><strong>事件摘要：</strong><span id="infoSummary" class="text-muted d-block mt-1">-</span></p>
                    </div>
                </div>
            </div>

            <!-- 右側分析結果與視覺化 -->
            <div class="col-lg-8 col-xl-9">
                <!-- 五大資產 × 五時間窗反應表格 -->
                <div class="card">
                    <div class="card-header-custom d-flex justify-content-between align-items-center">
                        <span><i class="fa-solid fa-table-cells me-2"></i>五大資產市場反應矩陣 (3 / 5 / 10 / 30 / 180 曆日)</span>
                        <span class="badge bg-light text-secondary border">基準：公布日前最近交易日收盤價</span>
                    </div>
                    <div class="card-body p-0">
                        <div class="table-responsive">
                            <table class="table table-bordered table-hover table-custom mb-0 text-center align-middle">
                                <thead>
                                    <tr>
                                        <th class="text-start ps-3" style="min-width: 180px;">資產標的</th>
                                        <th style="min-width: 150px;">基準日 (基準收盤價)</th>
                                        <th>3 曆日</th>
                                        <th>5 曆日</th>
                                        <th>10 曆日</th>
                                        <th>30 曆日</th>
                                        <th>180 曆日</th>
                                    </tr>
                                </thead>
                                <tbody id="matrixTableBody">
                                    <!-- 動態生成 -->
                                </tbody>
                            </table>
                        </div>
                    </div>
                </div>

                <!-- 視覺化圖表區域 -->
                <div class="row">
                    <div class="col-12 col-xl-6">
                        <div class="card">
                            <div class="card-header-custom">
                                <i class="fa-solid fa-chart-column me-2"></i>各時間窗跨資產漲跌幅對比 (Bar Chart)
                            </div>
                            <div class="card-body">
                                <div id="chartBar" style="height: 380px;"></div>
                            </div>
                        </div>
                    </div>
                    <div class="col-12 col-xl-6">
                        <div class="card">
                            <div class="card-header-custom">
                                <i class="fa-solid fa-chart-line me-2"></i>事件前後標準化價格走勢 (基準日 = 100)
                            </div>
                            <div class="card-body">
                                <div id="chartTrend" style="height: 380px;"></div>
                            </div>
                        </div>
                    </div>
                </div>

                <!-- 階層式歷史相似事件比對與統計 -->
                <div class="card">
                    <div class="card-header-custom d-flex justify-content-between align-items-center">
                        <span><i class="fa-solid fa-layer-group me-2"></i>階層式歷史相似事件比對與統計 (Hierarchical Comparison)</span>
                        <span id="compModeBadge" class="badge bg-warning text-dark">階層比對模式</span>
                    </div>
                    <div class="card-body">
                        <div id="compNoteAlert" class="alert alert-info py-2 mb-3"></div>
                        
                        <div class="table-responsive">
                            <table class="table table-bordered table-sm table-custom mb-0 text-center align-middle">
                                <thead>
                                    <tr>
                                        <th class="text-start ps-3">資產標的</th>
                                        <th>時間窗</th>
                                        <th>歷史樣本數</th>
                                        <th>平均報酬率</th>
                                        <th>上漲機率</th>
                                        <th>下跌機率</th>
                                        <th>波動度 (標準差)</th>
                                        <th>可信度評估</th>
                                    </tr>
                                </thead>
                                <tbody id="historyTableBody">
                                    <!-- 動態生成 -->
                                </tbody>
                            </table>
                        </div>

                        <!-- 納入比對的歷史事件清單摺疊 -->
                        <div class="accordion mt-3" id="accordionHistory">
                            <div class="accordion-item">
                                <h2 class="accordion-header" id="headingOne">
                                    <button class="accordion-button collapsed py-2" type="button" data-bs-toggle="collapse" data-bs-target="#collapseOne">
                                        <i class="fa-solid fa-list-check me-2"></i>檢視納入比較的歷史事件明細
                                    </button>
                                </h2>
                                <div id="collapseOne" class="accordion-collapse collapse" data-bs-parent="#accordionHistory">
                                    <div class="accordion-body p-3" id="historyEventsDetail">
                                    </div>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>

            </div>
        </div>
    </div>

    <!-- 嵌入 JSON 資料與核心前端計算引擎 -->
    <script>
        const PRICES_DATA = {json_prices};
        const SAMPLE_EVENTS = {json_events};
        const ASSETS_CONFIG = {json_assets};
        const CATEGORIES_CONFIG = {json_categories};
        const TIME_WINDOWS = {json_windows};

        let currentEvent = SAMPLE_EVENTS[0];

        // 初始化
        window.addEventListener('DOMContentLoaded', () => {{
            populatePresets();
            populateCategories();
            renderAnalysis(currentEvent);
        }});

        function populatePresets() {{
            const sel = document.getElementById('selectPreset');
            sel.innerHTML = '';
            SAMPLE_EVENTS.forEach((ev, idx) => {{
                const opt = document.createElement('option');
                opt.value = idx;
                opt.textContent = `${{ev.official_date}} | ${{ev.category}}-${{ev.subcategory}} | ${{ev.event_name}}`;
                sel.appendChild(opt);
            }});
        }}

        function populateCategories() {{
            const catSel = document.getElementById('customCategory');
            catSel.innerHTML = '';
            Object.keys(CATEGORIES_CONFIG).forEach(cat => {{
                const opt = document.createElement('option');
                opt.value = cat;
                opt.textContent = cat;
                catSel.appendChild(opt);
            }});
            updateSubcategories();
        }}

        function updateSubcategories() {{
            const cat = document.getElementById('customCategory').value;
            const subSel = document.getElementById('customSubcategory');
            subSel.innerHTML = '';
            const subs = CATEGORIES_CONFIG[cat] || [];
            subs.forEach(s => {{
                const opt = document.createElement('option');
                opt.value = s;
                opt.textContent = s;
                subSel.appendChild(opt);
            }});
        }}

        function toggleMode() {{
            const mode = document.getElementById('selectMode').value;
            if (mode === 'preset') {{
                document.getElementById('presetArea').classList.remove('d-none');
                document.getElementById('customArea').classList.add('d-none');
                onPresetSelected();
            }} else {{
                document.getElementById('presetArea').classList.add('d-none');
                document.getElementById('customArea').classList.remove('d-none');
            }}
        }}

        function onPresetSelected() {{
            const idx = document.getElementById('selectPreset').value;
            currentEvent = SAMPLE_EVENTS[idx];
            renderAnalysis(currentEvent);
        }}

        function onCustomSubmit() {{
            currentEvent = {{
                event_name: document.getElementById('customEventName').value,
                official_date: document.getElementById('customOfficialDate').value,
                category: document.getElementById('customCategory').value,
                subcategory: document.getElementById('customSubcategory').value,
                summary: document.getElementById('customSummary').value,
                sources: ["使用者手動指定"],
                confidence: "確定"
            }};
            renderAnalysis(currentEvent);
        }}

        // 日期計算與查找輔助
        function parseDate(str) {{
            const parts = str.split('-');
            return new Date(parts[0], parts[1] - 1, parts[2]);
        }}

        function formatDate(d) {{
            const y = d.getFullYear();
            const m = String(d.getMonth() + 1).padStart(2, '0');
            const day = String(d.getDate()).padStart(2, '0');
            return `${{y}}-${{m}}-${{day}}`;
        }}

        function addDays(d, days) {{
            const res = new Date(d);
            res.setDate(res.getDate() + days);
            return res;
        }}

        // 查找基準價 (<= official_date 的最近交易日收盤價)
        function getBaseline(assetKey, officialDateStr) {{
            const dates = Object.keys(PRICES_DATA[assetKey] || {{}}).sort();
            const valid = dates.filter(d => d <= officialDateStr);
            if (valid.length === 0) return null;
            const baseDate = valid[valid.length - 1];
            return {{ baseDate: baseDate, price: PRICES_DATA[assetKey][baseDate] }};
        }}

        // 查找目標日期或向後遞補 (最多14天)
        function getPriceOnOrAfter(assetKey, targetDateStr) {{
            const data = PRICES_DATA[assetKey] || {{}};
            const allDates = Object.keys(data).sort();
            if (allDates.length === 0) return null;
            const latest = allDates[allDates.length - 1];

            if (targetDateStr > latest) return null; // 尚未發生

            let cur = parseDate(targetDateStr);
            const limit = addDays(cur, 14);

            while (formatDate(cur) <= formatDate(limit) && formatDate(cur) <= latest) {{
                const curStr = formatDate(cur);
                if (data[curStr] !== undefined) {{
                    return {{
                        actualDate: curStr,
                        price: data[curStr],
                        isExact: (curStr === targetDateStr)
                    }};
                }}
                cur = addDays(cur, 1);
            }}
            return null;
        }}

        // 核心渲染主流程
        function renderAnalysis(eventObj) {{
            // 1. 更新基本資訊卡片
            document.getElementById('infoName').textContent = eventObj.event_name;
            document.getElementById('infoDate').textContent = eventObj.official_date;
            document.getElementById('infoCat').textContent = eventObj.category;
            document.getElementById('infoSubcat').textContent = eventObj.subcategory;
            document.getElementById('infoConfidence').textContent = eventObj.confidence || '確定';
            document.getElementById('infoSummary').textContent = eventObj.summary || '無';

            // 2. 計算五大資產 × 五時間窗
            const matrixBody = document.getElementById('matrixTableBody');
            matrixBody.innerHTML = '';

            const barChartData = [];
            const trendSeries = [];

            const assetKeys = Object.keys(ASSETS_CONFIG);

            assetKeys.forEach(key => {{
                const info = ASSETS_CONFIG[key];
                const baseInfo = getBaseline(key, eventObj.official_date);
                if (!baseInfo) return;

                const tr = document.createElement('tr');
                
                // 資產名稱欄位
                let html = `<td class="text-start ps-3"><strong>${{info.name}}</strong><br><small class="text-muted">${{info.ticker}}</small></td>`;
                html += `<td>${{baseInfo.baseDate}}<br><span class="badge bg-secondary">${{baseInfo.price}} ${{info.unit}}</span></td>`;

                TIME_WINDOWS.forEach(w => {{
                    const targetDate = formatDate(addDays(parseDate(eventObj.official_date), w));
                    const endInfo = getPriceOnOrAfter(key, targetDate);

                    if (endInfo && endInfo.price !== undefined) {{
                        const ret = ((endInfo.price - baseInfo.price) / baseInfo.price) * 100;
                        const retStr = (ret > 0 ? '+' : '') + ret.toFixed(2) + '%';
                        const badgeClass = ret >= 0 ? 'badge-up' : 'badge-down';
                        const dateTag = endInfo.isExact ? '' : `<br><small class="text-muted">(實:${{endInfo.actualDate}})</small>`;
                        
                        html += `<td><span class="${{badgeClass}}">${{retStr}}</span>${{dateTag}}</td>`;

                        barChartData.push({{
                            asset: info.name,
                            window: `${{w}}日`,
                            ret: ret
                        }});
                    }} else {{
                        html += `<td><span class="badge-pending">⏳ 尚未完成</span></td>`;
                    }}
                }});

                tr.innerHTML = html;
                matrixBody.appendChild(tr);
            }});

            // 3. 繪製柱狀圖 (Plotly Bar Chart)
            renderBarChart(barChartData, eventObj.event_name);

            // 4. 繪製標準化走勢圖 (Plotly Trend Chart)
            renderTrendChart(eventObj.official_date);

            // 5. 階層式歷史比對
            renderHierarchicalComparison(eventObj);
        }}

        function renderBarChart(chartData, eventName) {{
            const assetNames = Object.values(ASSETS_CONFIG).map(a => a.name);
            const traces = assetNames.map(name => {{
                const items = chartData.filter(d => d.asset === name);
                return {{
                    x: items.map(d => d.window),
                    y: items.map(d => d.ret),
                    name: name,
                    type: 'bar'
                }};
            }});

            const layout = {{
                title: `事件「${{eventName}}」後跨資產漲跌幅`,
                barmode: 'group',
                margin: {{ l: 40, r: 20, t: 40, b: 30 }},
                yaxis: {{ title: '累積報酬率 (%)' }},
                legend: {{ orientation: 'h', y: -0.2 }}
            }};

            Plotly.newPlot('chartBar', traces, layout, {{ responsive: true }});
        }}

        function renderTrendChart(officialDateStr) {{
            const eventDt = parseDate(officialDateStr);
            const startDt = formatDate(addDays(eventDt, -15));
            const endDt = formatDate(addDays(eventDt, 185));

            const traces = [];

            Object.keys(ASSETS_CONFIG).forEach(key => {{
                const info = ASSETS_CONFIG[key];
                const baseInfo = getBaseline(key, officialDateStr);
                if (!baseInfo) return;

                const data = PRICES_DATA[key] || {{}};
                const dates = Object.keys(data).filter(d => d >= startDt && d <= endDt).sort();

                const x = [];
                const y = [];

                dates.forEach(d => {{
                    x.push(d);
                    y.push((data[d] / baseInfo.price) * 100);
                }});

                traces.push({{
                    x: x,
                    y: y,
                    mode: 'lines',
                    name: info.name
                }});
            }});

            const layout = {{
                title: '事件前後資產標準化走勢 (基準日 = 100)',
                margin: {{ l: 40, r: 20, t: 40, b: 30 }},
                yaxis: {{ title: '標準化價格 (100為基準)' }},
                shapes: [{{
                    type: 'line',
                    x0: officialDateStr,
                    x1: officialDateStr,
                    y0: 0,
                    y1: 1,
                    yref: 'paper',
                    line: {{ color: 'red', dash: 'dash', width: 2 }}
                }}],
                legend: {{ orientation: 'h', y: -0.2 }}
            }};

            Plotly.newPlot('chartTrend', traces, layout, {{ responsive: true }});
        }}

        function renderHierarchicalComparison(activeEv) {{
            // 篩選歷史事件
            const exactEvents = SAMPLE_EVENTS.filter(ev => 
                ev.official_date !== activeEv.official_date && 
                ev.category === activeEv.category && 
                ev.subcategory === activeEv.subcategory
            );

            const broadEvents = SAMPLE_EVENTS.filter(ev => 
                ev.official_date !== activeEv.official_date && 
                ev.category === activeEv.category
            );

            const exactCount = exactEvents.length;
            const broadCount = broadEvents.length;

            let mode = "";
            let note = "";
            let primaryEvents = [];

            if (exactCount >= 3) {{
                mode = "EXACT_SUBCATEGORY";
                note = `精準子分類「${{activeEv.subcategory}}」樣本充足 (${{exactCount}} 筆)，優先參考精準歷史統計。`;
                primaryEvents = exactEvents;
            }} else if (exactCount > 0) {{
                mode = "EXPANDED_CATEGORY";
                note = `精準子分類「${{activeEv.subcategory}}」樣本僅 ${{exactCount}} 筆（低於建議門檻 3 筆）。已提供擴大至大分類「${{activeEv.category}}」(${{broadCount}}筆) 作為宏觀參考，請留意小樣本波動。`;
                primaryEvents = exactEvents;
            }} else if (broadCount > 0) {{
                mode = "EXPANDED_ONLY";
                note = `未找到相同子分類「${{activeEv.subcategory}}」之歷史事件，自動擴大至同大類「${{activeEv.category}}」(${{broadCount}} 筆) 進行統計。`;
                primaryEvents = broadEvents;
            }} else {{
                mode = "NO_MATCH";
                note = `歷史樣本庫中未找到與「${{activeEv.category}}」相關之歷史事件。`;
                primaryEvents = [];
            }}

            document.getElementById('compModeBadge').textContent = `模式: ${{mode}}`;
            document.getElementById('compNoteAlert').textContent = note;

            // 計算統計數據
            const historyBody = document.getElementById('historyTableBody');
            historyBody.innerHTML = '';

            Object.keys(ASSETS_CONFIG).forEach(key => {{
                const info = ASSETS_CONFIG[key];

                TIME_WINDOWS.forEach(w => {{
                    const returns = [];
                    primaryEvents.forEach(ev => {{
                        const baseInfo = getBaseline(key, ev.official_date);
                        if (baseInfo) {{
                            const targetDate = formatDate(addDays(parseDate(ev.official_date), w));
                            const endInfo = getPriceOnOrAfter(key, targetDate);
                            if (endInfo) {{
                                returns.push(((endInfo.price - baseInfo.price) / baseInfo.price) * 100);
                            }}
                        }}
                    }});

                    const n = returns.length;
                    if (n > 0) {{
                        const avg = returns.reduce((a, b) => a + b, 0) / n;
                        const upCount = returns.filter(r => r > 0).length;
                        const downCount = returns.filter(r => r < 0).length;
                        const upProb = ((upCount / n) * 100).toFixed(1);
                        const downProb = ((downCount / n) * 100).toFixed(1);
                        
                        let std = 0;
                        if (n > 1) {{
                            const variance = returns.reduce((sum, r) => sum + Math.pow(r - avg, 2), 0) / (n - 1);
                            std = Math.sqrt(variance);
                        }}

                        const avgStr = (avg > 0 ? '+' : '') + avg.toFixed(2) + '%';
                        const rel = n >= 5 ? '中等至高 (樣本數充足)' : (n >= 2 ? '低至中 (小樣本僅供參考)' : '單一案例 (無統計代表性)');

                        const tr = document.createElement('tr');
                        tr.innerHTML = `
                            <td class="text-start ps-3"><strong>${{info.name}}</strong></td>
                            <td>${{w}} 曆日</td>
                            <td>${{n}}</td>
                            <td class="${{avg >= 0 ? 'text-success fw-bold' : 'text-danger fw-bold'}}">${{avgStr}}</td>
                            <td>${{upProb}}%</td>
                            <td>${{downProb}}%</td>
                            <td>${{std.toFixed(2)}}%</td>
                            <td><span class="badge bg-light text-dark border">${{rel}}</span></td>
                        `;
                        historyBody.appendChild(tr);
                    }}
                }});
            }});

            // 歷史事件詳細清單
            const detailDiv = document.getElementById('historyEventsDetail');
            let detailHtml = `<p><strong>精準子分類事件 (${{exactEvents.length}} 筆)：</strong></p><ul>`;
            exactEvents.forEach(ev => {{
                detailHtml += `<li>📅 <code>${{ev.official_date}}</code> | <strong>${{ev.event_name}}</strong> — <span class="text-muted">${{ev.summary}}</span></li>`;
            }});
            detailHtml += '</ul>';

            if (broadEvents.length > exactEvents.length) {{
                detailHtml += `<p class="mt-2"><strong>同大類其他事件 (${{broadEvents.length - exactEvents.length}} 筆)：</strong></p><ul>`;
                broadEvents.filter(ev => !exactEvents.includes(ev)).forEach(ev => {{
                    detailHtml += `<li>📅 <code>${{ev.official_date}}</code> | [${{ev.subcategory}}] <strong>${{ev.event_name}}</strong> — <span class="text-muted">${{ev.summary}}</span></li>`;
                }});
                detailHtml += '</ul>';
            }}
            detailDiv.innerHTML = detailHtml;
        }}

        function exportMarkdownReport() {{
            let md = `# 重大事件跨市場反應分析報告：${{currentEvent.event_name}}\\n\\n`;
            md += `> **免責聲明**：本報告定位為客觀歷史反應與決策參考，不宣稱預測未來，亦不構成投資買賣建議。\\n\\n`;
            md += `## 1. 事件基本資訊\\n`;
            md += `- **官方公布日期**：${{currentEvent.official_date}}\\n`;
            md += `- **分類階層**：${{currentEvent.category}} / ${{currentEvent.subcategory}}\\n`;
            md += `- **事件摘要**：${{currentEvent.summary}}\\n\\n`;
            md += `## 2. 五大資產市場反應 (3 / 5 / 10 / 30 / 180 曆日)\\n`;
            md += `*詳見系統互動圖表與資料庫輸出。*\\n`;

            const blob = new Blob([md], {{ type: 'text/markdown;charset=utf-8;' }});
            const link = document.createElement("a");
            link.href = URL.createObjectURL(blob);
            link.download = `event_report_${{currentEvent.official_date}}.md`;
            link.click();
        }}
    </script>

    <!-- Bootstrap Bundle JS -->
    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/js/bootstrap.bundle.min.js"></script>
</body>
</html>
"""

    with open(output_file, "w", encoding="utf-8") as f:
        f.write(html_content)
    print(f"[成功] 獨立 HTML 互動分析工具已生成至：{output_file}")


if __name__ == "__main__":
    export_standalone_html("index.html")
