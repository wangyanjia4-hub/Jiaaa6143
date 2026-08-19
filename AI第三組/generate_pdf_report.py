"""
報告專用 PDF 生成器 (generate_pdf_report.py)
生成符合 A4 列印與簡報排版的高品質 PDF 報告。
使用 Edge Headless 進行無損渲染與向量文字匯出。
"""

import os
import subprocess
import datetime
import pandas as pd
from config import DEFAULT_ASSETS, TIME_WINDOWS, EVENT_CATEGORIES
from sample_events import SAMPLE_EVENTS
from market_data import MarketDataManager
from calculator import EventCalculator
from history_comparator import HistoryComparator


def build_pdf_html(output_html: str = "pdf_template.html") -> str:
    dm = MarketDataManager()
    calc = EventCalculator(data_manager=dm)
    comp = HistoryComparator(calculator=calc)

    # 選擇三個代表性標竿案例展示於 PDF 報告中
    demo_events = [
        SAMPLE_EVENTS[0],  # 2024 聯準會降息
        SAMPLE_EVENTS[7],  # 2018 美中加徵關稅
        SAMPLE_EVENTS[12]  # 2022 美國晶片法案
    ]

    event_sections_html = ""

    for ev in demo_events:
        res = calc.analyze_event_all_assets(ev["official_date"])
        hist_res = comp.find_and_compare(ev["category"], ev["subcategory"], exclude_date=ev["official_date"])

        # 建立表格 HTML
        rows_html = ""
        for key, info in DEFAULT_ASSETS.items():
            ares = res["assets"].get(key, {})
            base_d = ares.get("base_date", "N/A")
            base_p = ares.get("base_price", "N/A")
            
            row_cols = f"<td class='fw-bold text-start ps-2'>{info['name']}<br><small class='text-muted'>{info['ticker']}</small></td>"
            row_cols += f"<td class='text-center'>{base_d}<br><small class='badge-neutral'>{base_p} {info['unit']}</small></td>"

            windows = ares.get("windows", {})
            for w in TIME_WINDOWS:
                wdata = windows.get(w, {})
                if wdata.get("status") == "COMPLETED":
                    ret = wdata.get("return_pct", 0)
                    ret_str = f"{'+' if ret > 0 else ''}{ret:.2f}%"
                    badge_cls = "badge-pos" if ret >= 0 else "badge-neg"
                    exact_str = "" if wdata.get("is_exact_date") else f"<br><small style='font-size:0.75rem; color:#64748b;'>(實:{wdata.get('actual_date')})</small>"
                    row_cols += f"<td class='text-center'><span class='{badge_cls}'>{ret_str}</span>{exact_str}</td>"
                else:
                    row_cols += "<td class='text-center text-muted'><em>尚未完成</em></td>"

            rows_html += f"<tr>{row_cols}</tr>"

        # 歷史統計表 HTML
        p_stats = hist_res.get("primary_statistics", {})
        hist_rows_html = ""
        for key, info in DEFAULT_ASSETS.items():
            astats = p_stats.get(key, {})
            for w in [3, 10, 30, 180]:
                ws = astats.get(w, {})
                n = ws.get("sample_count", 0)
                if n > 0:
                    avg_r = ws.get("avg_return_pct")
                    avg_str = f"{'+' if avg_r > 0 else ''}{avg_r:.2f}%"
                    cls_r = "color:#15803d; font-weight:bold;" if avg_r >= 0 else "color:#b91c1c; font-weight:bold;"
                    hist_rows_html += f"""
                    <tr>
                        <td class='text-start ps-2'>{info['name']}</td>
                        <td class='text-center'>{w} 曆日</td>
                        <td class='text-center'>{n} 筆</td>
                        <td class='text-center' style='{cls_r}'>{avg_str}</td>
                        <td class='text-center'>{ws.get('up_prob_pct')}%</td>
                        <td class='text-center'>{ws.get('down_prob_pct')}%</td>
                        <td class='text-center'>{ws.get('std_dev_pct')}%</td>
                        <td class='text-center'><small class='badge-neutral'>{ws.get('reliability')}</small></td>
                    </tr>
                    """

        event_sections_html += f"""
        <div class="event-card page-break-inside-avoid mb-4">
            <div class="event-header d-flex justify-content-between align-items-center">
                <div>
                    <h3 class="h5 mb-1 text-primary-navy">📌 {ev['event_name']}</h3>
                    <div class="event-meta">
                        <span class="badge-tag bg-blue">官方公布日: {ev['official_date']}</span>
                        <span class="badge-tag bg-green">分類: {ev['category']} / {ev['subcategory']}</span>
                        <span class="badge-tag bg-gray">公布日確定性: {ev.get('confidence', '確定')}</span>
                    </div>
                </div>
            </div>
            <div class="event-summary mt-2 mb-3">
                <strong>事件摘要：</strong>{ev['summary']}
            </div>

            <h4 class="h6 text-secondary mb-2">📊 五大資產市場反應矩陣 (3 / 5 / 10 / 30 / 180 曆日)</h4>
            <table class="table-report mb-3">
                <thead>
                    <tr>
                        <th class="text-start ps-2" style="width: 22%;">資產標的</th>
                        <th style="width: 18%;">基準日 (基準價)</th>
                        <th>3 曆日</th>
                        <th>5 曆日</th>
                        <th>10 曆日</th>
                        <th>30 曆日</th>
                        <th>180 曆日</th>
                    </tr>
                </thead>
                <tbody>
                    {rows_html}
                </tbody>
            </table>

            <h4 class="h6 text-secondary mb-2">🔍 階層式歷史相似事件統計 ({hist_res.get('comparison_mode')} - {hist_res.get('recommendation_note')})</h4>
            <table class="table-report table-sm">
                <thead>
                    <tr>
                        <th class="text-start ps-2">資產名稱</th>
                        <th>時間窗</th>
                        <th>樣本數</th>
                        <th>平均報酬</th>
                        <th>上漲機率</th>
                        <th>下跌機率</th>
                        <th>波動度(標差)</th>
                        <th>可信度評估</th>
                    </tr>
                </thead>
                <tbody>
                    {hist_rows_html}
                </tbody>
            </table>
        </div>
        """

    html = f"""<!DOCTYPE html>
<html lang="zh-TW">
<head>
    <meta charset="UTF-8">
    <title>重大事件跨市場反應分析工具專案報告</title>
    <style>
        @page {{
            size: A4 portrait;
            margin: 12mm 12mm 12mm 12mm;
        }}
        body {{
            font-family: "Microsoft JhengHei", "微軟正黑體", -apple-system, BlinkMacSystemFont, Arial, sans-serif;
            color: #1e293b;
            background-color: #ffffff;
            line-height: 1.4;
            font-size: 11pt;
            margin: 0;
            padding: 0;
        }}
        .report-cover {{
            background: linear-gradient(135deg, #1e3a8a 0%, #0f172a 100%);
            color: #ffffff;
            padding: 24px 28px;
            border-radius: 8px;
            margin-bottom: 20px;
        }}
        .report-title {{
            font-size: 20pt;
            font-weight: 700;
            margin: 0 0 6px 0;
        }}
        .report-subtitle {{
            font-size: 12pt;
            color: #93c5fd;
            margin: 0;
        }}
        .disclaimer-box {{
            background-color: #fffbeb;
            border-left: 4px solid #f59e0b;
            color: #92400e;
            padding: 10px 14px;
            font-size: 9.5pt;
            border-radius: 4px;
            margin-bottom: 18px;
        }}
        .section-title {{
            font-size: 13pt;
            font-weight: 700;
            color: #1e3a8a;
            border-bottom: 2px solid #e2e8f0;
            padding-bottom: 4px;
            margin-top: 16px;
            margin-bottom: 12px;
        }}
        .event-card {{
            border: 1px solid #cbd5e1;
            border-radius: 6px;
            padding: 14px 16px;
            margin-bottom: 18px;
            background-color: #fafbfc;
            page-break-inside: avoid;
        }}
        .text-primary-navy {{ color: #1e3a8a; }}
        .badge-tag {{
            display: inline-block;
            font-size: 8.5pt;
            padding: 3px 8px;
            border-radius: 4px;
            margin-right: 6px;
            font-weight: 600;
        }}
        .bg-blue {{ background-color: #dbeafe; color: #1e40af; }}
        .bg-green {{ background-color: #dcfce7; color: #166534; }}
        .bg-gray {{ background-color: #f1f5f9; color: #475569; }}
        .event-summary {{
            font-size: 9.5pt;
            color: #334155;
            background-color: #ffffff;
            padding: 8px 12px;
            border-radius: 4px;
            border: 1px solid #e2e8f0;
        }}
        .table-report {{
            width: 100%;
            border-collapse: collapse;
            font-size: 9pt;
            background-color: #ffffff;
        }}
        .table-report th {{
            background-color: #f1f5f9;
            color: #334155;
            border: 1px solid #cbd5e1;
            padding: 5px 6px;
            font-weight: 600;
            text-align: center;
        }}
        .table-report td {{
            border: 1px solid #e2e8f0;
            padding: 5px 6px;
        }}
        .badge-pos {{
            color: #15803d;
            background-color: #dcfce7;
            padding: 2px 6px;
            border-radius: 4px;
            font-weight: 700;
            font-size: 8.5pt;
        }}
        .badge-neg {{
            color: #b91c1c;
            background-color: #fee2e2;
            padding: 2px 6px;
            border-radius: 4px;
            font-weight: 700;
            font-size: 8.5pt;
        }}
        .badge-neutral {{
            color: #475569;
            background-color: #f1f5f9;
            padding: 2px 5px;
            border-radius: 3px;
            font-size: 8pt;
        }}
        .rules-grid {{
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 12px;
            margin-top: 10px;
            page-break-inside: avoid;
        }}
        .rule-item {{
            border: 1px solid #e2e8f0;
            border-radius: 6px;
            padding: 10px 12px;
            background-color: #ffffff;
            font-size: 9pt;
        }}
        .page-break {{
            page-break-after: always;
        }}
    </style>
</head>
<body>

    <!-- 封面頂部 -->
    <div class="report-cover">
        <h1 class="report-title">重大事件跨市場反應分析工具 — 專案成果報告</h1>
        <p class="report-subtitle">AI 輔助事件整理 × 美元、日圓、黃金、台積電、英特爾 × 3 / 5 / 10 / 30 / 180 曆日反應</p>
        <div style="margin-top: 10px; font-size: 9.5pt; color: #bfdbfe;">
            組別：AI 第三組 &nbsp;|&nbsp; 產出日期：{datetime.date.today().isoformat()} &nbsp;|&nbsp; 版本：v1.0 Release
        </div>
    </div>

    <!-- 免責與工具定位 -->
    <div class="disclaimer-box">
        <strong>⚠️ 工具定位與限制說明</strong>：本系統定位為「事件分析／決策參考工具」，客觀呈現事件公布後市場的實際歷史反應。<strong>不宣稱預測未來，亦不構成任何投資買賣建議</strong>。距今尚未滿足之觀察期已明確標註「尚未完成」，未作任何推估補值。
    </div>

    <!-- 專案設計與計算規則摘要 -->
    <div class="section-title">一、專案核心設計與規則規範 (遵循 PLAN.md)</div>
    <div class="rules-grid mb-4">
        <div class="rule-item">
            <strong class="text-primary-navy">1. 分析標的 (五大指定資產)</strong>
            <ul style="margin: 4px 0 0 0; padding-left: 18px;">
                <li>美元：美元指數 (DXY, <code>DX-Y.NYB</code>)</li>
                <li>日圓：美元兌日圓匯率 (<code>JPY=X</code>)</li>
                <li>黃金：COMEX 黃金期貨 (<code>GC=F</code>)</li>
                <li>台積電：台積電 ADR (<code>TSM</code>) / 台股現貨</li>
                <li>英特爾：美股現貨 (<code>INTC</code>)</li>
            </ul>
        </div>
        <div class="rule-item">
            <strong class="text-primary-navy">2. 時間與價格計算原則</strong>
            <ul style="margin: 4px 0 0 0; padding-left: 18px;">
                <li><strong>基準價格</strong>：事件公布日前最近交易日收盤價。</li>
                <li><strong>時間窗</strong>：3 / 5 / 10 / 30 / 180 <strong>曆日</strong> (Calendar Days)。</li>
                <li><strong>休市日處理</strong>：目標日若無資料，向後遞補尋找下一個交易日並加註實際資料日期。</li>
                <li><strong>未完成期間</strong>：未走完之長天期窗口不虛構。</li>
            </ul>
        </div>
        <div class="rule-item">
            <strong class="text-primary-navy">3. 階層式歷史事件比對</strong>
            <ul style="margin: 4px 0 0 0; padding-left: 18px;">
                <li>完全相同<strong>子分類</strong>優先（如：升息、加關稅）。</li>
                <li>樣本數不足（&lt; 3筆）自動擴展至<strong>同大分類</strong>作為宏觀參考，並明確標示擴大後之樣本數。</li>
            </ul>
        </div>
        <div class="rule-item">
            <strong class="text-primary-navy">4. 統計指標與系統交付</strong>
            <ul style="margin: 4px 0 0 0; padding-left: 18px;">
                <li>平均報酬率、上漲機率 (勝率)、下跌機率、標準差波動度。</li>
                <li>交付：Streamlit 儀表板、CLI 工具、免安裝互動 HTML 與 PDF 報告。</li>
            </ul>
        </div>
    </div>

    <!-- 分頁 -->
    <div class="page-break"></div>

    <!-- 標竿案例實測成果 -->
    <div class="section-title">二、重要標竿事件跨市場實測成果</div>
    {event_sections_html}

    <!-- 限制與總結 -->
    <div class="section-title mt-4">三、分析限制與注意事項 (Limitations)</div>
    <div style="font-size: 9pt; color: #475569; line-height: 1.5;">
        <ol style="margin-top: 4px; padding-left: 20px;">
            <li><strong>非單一因果關係</strong>：金融市場同時受全球總體經濟、地緣政治、資金流向等多重變數影響，觀察到的價格變化不能直接等同於事件的純粹因果。</li>
            <li><strong>跨市場交易時間差</strong>：台美股市、外匯與期貨市場交易時區與休市日不同，系統已自動校正至最近可取得交易日。</li>
            <li><strong>低樣本局限性</strong>：歷史相似事件之統計勝率僅作為結構化決策參考，歷史表現不代表未來收益。</li>
        </ol>
    </div>

</body>
</html>
"""

    with open(output_html, "w", encoding="utf-8") as f:
        f.write(html)
    return output_html


def convert_html_to_pdf(html_file: str, pdf_file: str):
    abs_html = os.path.abspath(html_file)
    abs_pdf = os.path.abspath(pdf_file)
    edge_path = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"

    if not os.path.exists(edge_path):
        edge_path = r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"

    cmd = [
        edge_path,
        "--headless",
        "--disable-gpu",
        "--run-all-compositor-stages-before-draw",
        "--no-pdf-header-footer",
        f"--print-to-pdf={abs_pdf}",
        f"file:///{abs_html.replace(os.sep, '/')}"
    ]

    print(f"正在使用 Edge 渲染產出 PDF 報告：{pdf_file}...")
    subprocess.run(cmd, check=True)
    print(f"[成功] PDF 報告已產出至：{abs_pdf}")


if __name__ == "__main__":
    html_file = "pdf_template.html"
    pdf_file = "重大事件跨市場反應分析報告_AI第三組.pdf"
    build_pdf_html(html_file)
    convert_html_to_pdf(html_file, pdf_file)
