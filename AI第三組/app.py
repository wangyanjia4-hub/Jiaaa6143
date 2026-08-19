"""
Streamlit 互動式分析儀表板 (app.py)
專案：通用型事件分析工具 (AI 第三組)
特色：
1. 支援預設標竿事件、手動輸入事件描述/新聞/網址。
2. 整合 Gemini AI 與本機備用解析器。
3. 動態計算五大資產 (美元、日圓、黃金、台積電、英特爾) 在 3/5/10/30/180 曆日的市場反應。
4. 提供階層式歷史事件相似比對、平均報酬率、漲跌機率、波動度統計與互動圖表。
5. 嚴格遵循「不預測股價、不提供買賣建議、不造假未完成時間窗」原則。
"""

import datetime
import os
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from config import DEFAULT_ASSETS, TIME_WINDOWS, EVENT_CATEGORIES
from sample_events import SAMPLE_EVENTS
from event_analyzer import EventAnalyzer
from market_data import MarketDataManager
from calculator import EventCalculator
from history_comparator import HistoryComparator
from cli import format_markdown_report

# 頁面配置
st.set_page_config(
    page_title="重大事件跨市場反應分析工具 | AI第三組",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 自訂 CSS 提升質感
st.markdown("""
<style>
    .main-title {
        font-size: 2.2rem;
        font-weight: 700;
        color: #1E3A8A;
        margin-bottom: 0.2rem;
    }
    .sub-title {
        font-size: 1.05rem;
        color: #4B5563;
        margin-bottom: 1.2rem;
    }
    .disclaimer-box {
        background-color: #FEF3C7;
        border-left: 5px solid #F59E0B;
        padding: 0.8rem 1rem;
        border-radius: 4px;
        font-size: 0.92rem;
        color: #92400E;
        margin-bottom: 1.5rem;
    }
    .metric-card {
        background-color: #F8FAFC;
        border: 1px solid #E2E8F0;
        border-radius: 8px;
        padding: 1rem;
        text-align: center;
    }
</style>
""", unsafe_allow_html=True)


@st.cache_resource
def get_managers():
    dm = MarketDataManager()
    calc = EventCalculator(data_manager=dm)
    comp = HistoryComparator(calculator=calc)
    analyzer = EventAnalyzer()
    return dm, calc, comp, analyzer


dm, calc, comp, analyzer = get_managers()

# 標題與定位說明
st.markdown('<div class="main-title">🌐 重大事件跨市場反應分析工具</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-title">AI 輔助事件整理 × 美元、日圓、黃金、台積電、英特爾 × 3 / 5 / 10 / 30 / 180 曆日反應</div>', unsafe_allow_html=True)

st.markdown("""
<div class="disclaimer-box">
    <strong>⚠️ 工具定位與限制說明</strong>：本系統為「事件分析／決策參考工具」，客觀呈現事件公布後市場的實際歷史反應。
    <strong>不宣稱預測未來，亦不構成任何投資或買賣建議</strong>。距今尚未滿足之觀察期將明確標記為「尚未完成」，不做推估假造。
</div>
""", unsafe_allow_html=True)

# 側邊欄：設定與輸入
st.sidebar.header("⚙️ 事件輸入與設定")

input_mode = st.sidebar.radio(
    "選擇事件輸入方式",
    ["選擇內建標竿事件 (即時展示)", "輸入自訂事件 / 新聞 / 網址", "手動指定日期與分類"]
)

active_event = None

if input_mode == "選擇內建標竿事件 (即時展示)":
    preset_names = [f"{ev['official_date']} | {ev['category']}-{ev['subcategory']} | {ev['event_name']}" for ev in SAMPLE_EVENTS]
    selected_idx = st.sidebar.selectbox("選擇歷史重大事件", range(len(SAMPLE_EVENTS)), format_func=lambda x: preset_names[x])
    active_event = SAMPLE_EVENTS[selected_idx]

elif input_mode == "輸入自訂事件 / 新聞 / 網址":
    custom_input = st.sidebar.text_area(
        "請貼上事件描述、新聞報導或新聞網址：",
        value="美國聯準會 (Fed) 於 2024 年 9 月 18 日召開 FOMC 會議，宣布調降聯邦基金利率 2 碼 (50 個基點) 至 4.75%-5.00%，啟動四年來首度降息循環。",
        height=140
    )
    api_key_input = st.sidebar.text_input("Gemini API Key (可選，留空則使用本機規則解析)", type="password")
    
    if st.sidebar.button("🔍 執行 AI 分析與解析", type="primary"):
        with st.spinner("AI 正在解析事件資訊、判定公布日期與分類..."):
            active_event = analyzer.analyze_event(custom_input, custom_api_key=api_key_input)
    else:
        # 預設先解析一次
        active_event = analyzer.analyze_event(custom_input)

else:  # 手動指定
    m_name = st.sidebar.text_input("事件名稱", "日本央行結束負利率政策")
    m_date = st.sidebar.date_input("官方公布日期", datetime.date(2024, 3, 19))
    m_cat = st.sidebar.selectbox("事件大分類", list(EVENT_CATEGORIES.keys()))
    m_subcat = st.sidebar.selectbox("事件子分類", EVENT_CATEGORIES[m_cat])
    m_summary = st.sidebar.text_area("事件摘要", "日本央行正式結束長達8年的負利率政策，為17年來首度升息。")
    active_event = {
        "event_name": m_name,
        "official_date": m_date.isoformat(),
        "category": m_cat,
        "subcategory": m_subcat,
        "summary": m_summary,
        "sources": ["手動指定輸入"],
        "confidence": "使用者確認",
        "analysis_mode": "手動設定"
    }

# 資產自訂設定 (進階摺疊區)
with st.sidebar.expander("🛠️ 進階：資產代號與標的微調"):
    st.caption("預設採用 DXY、USD/JPY、COMEX黃金期貨、TSMC ADR (TSM)、Intel (INTC)")
    tsmc_choice = st.selectbox("台積電標的", ["美股 ADR (TSM)", "台股現貨 (2330.TW)"])
    custom_tickers = {}
    if "2330" in tsmc_choice:
        custom_tickers["TSMC"] = "2330.TW"

# 主畫面展示
if active_event:
    # 1. 事件概覽卡片
    col1, col2, col3 = st.columns([3, 1, 1])
    with col1:
        st.subheader(f"📌 {active_event.get('event_name', '事件分析')}")
        st.markdown(f"**事件摘要**：{active_event.get('summary', '無摘要')}")
    with col2:
        st.markdown(f"**官方公布日**")
        st.info(f"📅 `{active_event.get('official_date')}`")
    with col3:
        st.markdown(f"**分類階層**")
        st.success(f"🏷️ `{active_event.get('category')}`\n👉 `{active_event.get('subcategory')}`")

    with st.expander("ℹ️ 檢視事件分析中繼資料 (中研/來源/信賴度)"):
        meta_cols = st.columns(3)
        meta_cols[0].markdown(f"**資料來源**：{', '.join(active_event.get('sources', ['N/A']))}")
        meta_cols[1].markdown(f"**公布日可信度**：`{active_event.get('confidence', '確定')}`")
        meta_cols[2].markdown(f"**分析引擎**：`{active_event.get('analysis_mode', '內建標準庫')}`")

    st.markdown("---")

    # 2. 五大資產 × 五時間窗 市場反應矩陣
    st.subheader("📈 五大資產市場反應矩陣 (3 / 5 / 10 / 30 / 180 曆日)")
    st.caption("基準價格：事件公布前最近交易日收盤價。目標日遇休市自動向後搜尋下一個交易日並加註實際日期。")

    with st.spinner("正在計算各市場標的歷史報酬..."):
        analysis_res = calc.analyze_event_all_assets(
            official_date_str=active_event["official_date"],
            custom_tickers=custom_tickers
        )

    # 建立前端表格資料
    table_rows = []
    chart_data = []

    for key, info in DEFAULT_ASSETS.items():
        res = analysis_res["assets"].get(key, {})
        base_date = res.get("base_date", "N/A")
        base_price = res.get("base_price", 0.0)
        
        row_dict = {
            "資產標的": f"{info['name']}",
            "基準日 (收盤價)": f"{base_date} ({base_price} {info['unit']})"
        }
        
        windows = res.get("windows", {})
        for w in TIME_WINDOWS:
            w_data = windows.get(w, {})
            status = w_data.get("status")
            if status == "COMPLETED":
                ret = w_data.get("return_pct")
                ret_str = f"{'+' if ret > 0 else ''}{ret:.2f}%"
                is_exact = w_data.get("is_exact_date", True)
                exact_tag = "" if is_exact else f" (實:{w_data.get('actual_date')})"
                row_dict[f"{w} 曆日"] = f"{ret_str}{exact_tag}"
                
                chart_data.append({
                    "資產": info["name"],
                    "觀察窗": f"{w}日",
                    "天數": w,
                    "報酬率 (%)": ret,
                    "狀態": "已完成"
                })
            else:
                row_dict[f"{w} 曆日"] = "⏳ 尚未完成"

        table_rows.append(row_dict)

    df_table = pd.DataFrame(table_rows)
    st.dataframe(df_table, use_container_width=True, hide_index=True)

    # 3. 視覺化圖表
    st.markdown("### 📊 市場反應視覺化")
    v_tab1, v_tab2 = st.tabs(["各時間窗報酬率對比 (Bar Chart)", "五資產反應走勢 (Trend)"])

    with v_tab1:
        if chart_data:
            df_chart = pd.DataFrame(chart_data)
            fig_bar = px.bar(
                df_chart,
                x="觀察窗",
                y="報酬率 (%)",
                color="資產",
                barmode="group",
                title=f"事件「{active_event.get('event_name')}」後跨資產漲跌幅",
                text_auto=".2f"
            )
            fig_bar.update_layout(height=420, yaxis_title="累積報酬率 (%)", xaxis_title="觀察期間 (曆日)")
            st.plotly_chart(fig_bar, use_container_width=True)
        else:
            st.warning("無足夠完成的時間窗可供繪圖。")

    with v_tab2:
        # 繪製事件前後價格標準化趨勢線 (基準日 = 100)
        try:
            event_dt = datetime.date.fromisoformat(active_event["official_date"])
            start_dt = event_dt - datetime.timedelta(days=15)
            end_dt = min(datetime.date.today(), event_dt + datetime.timedelta(days=190))
            
            fig_trend = go.Figure()
            for key, info in DEFAULT_ASSETS.items():
                ticker = custom_tickers.get(key, info["ticker"])
                df_h = dm.fetch_history(ticker)
                
                # 篩選區間
                sub_df = df_h[(df_h.index >= start_dt) & (df_h.index <= end_dt)].copy()
                if not sub_df.empty:
                    base_price = analysis_res["assets"][key].get("base_price")
                    if base_price and base_price > 0:
                        normalized = (sub_df["Close"] / base_price) * 100.0
                        fig_trend.add_trace(go.Scatter(
                            x=sub_df.index,
                            y=normalized,
                            mode="lines",
                            name=info["name"]
                        ))

            fig_trend.add_vline(x=event_dt, line_dash="dash", line_color="red", annotation_text="事件公布日")
            fig_trend.add_hline(y=100, line_dash="dot", line_color="gray")
            fig_trend.update_layout(
                title="事件前後資產價格指數化走勢 (基準日 = 100)",
                xaxis_title="日期",
                yaxis_title="標準化價格 (基準日 = 100)",
                height=450
            )
            st.plotly_chart(fig_trend, use_container_width=True)
        except Exception as e:
            st.info(f"趨勢圖繪製提示: {str(e)}")

    st.markdown("---")

    # 4. 歷史相似事件階層比對
    st.subheader("🔍 歷史相似事件階層比對 (Hierarchical Comparison)")
    st.caption("完全相同子分類優先；樣本不足時向上一層大分類擴展，並明確標註擴大後之樣本數。")

    with st.spinner("正在進行階層式歷史事件比對與統計..."):
        history_res = comp.find_and_compare(
            target_category=active_event.get("category", "貨幣政策"),
            target_subcategory=active_event.get("subcategory", "降息"),
            exclude_date=active_event.get("official_date")
        )

    # 呈現比對結論提示
    mode = history_res.get("comparison_mode")
    note = history_res.get("recommendation_note")
    
    if mode == "EXACT_SUBCATEGORY":
        st.success(f"🎯 **比對模式：精準子分類** — {note}")
    elif mode == "EXPANDED_CATEGORY":
        st.warning(f"⚠️ **比對模式：階層式擴大參考** — {note}")
    elif mode == "EXPANDED_ONLY":
        st.info(f"ℹ️ **比對模式：大分類比對** — {note}")
    else:
        st.secondary(f"ℹ️ {note}")

    # 歷史統計表格
    p_stats = history_res.get("primary_statistics", {})
    if p_stats:
        stat_rows = []
        for key, info in DEFAULT_ASSETS.items():
            astats = p_stats.get(key, {})
            for w in TIME_WINDOWS:
                ws = astats.get(w, {})
                n = ws.get("sample_count", 0)
                if n > 0:
                    avg_r = ws.get("avg_return_pct")
                    avg_str = f"{'+' if avg_r > 0 else ''}{avg_r:.2f}%"
                    stat_rows.append({
                        "資產標的": info["name"],
                        "時間窗": f"{w} 曆日",
                        "歷史樣本數": n,
                        "平均報酬率": avg_str,
                        "上漲機率": f"{ws.get('up_prob_pct')}%",
                        "下跌機率": f"{ws.get('down_prob_pct')}%",
                        "波動度 (標準差)": f"{ws.get('std_dev_pct')}%",
                        "可信度提示": ws.get("reliability")
                    })

        if stat_rows:
            st.dataframe(pd.DataFrame(stat_rows), use_container_width=True, hide_index=True)

    with st.expander("📂 展開查看納入比較的歷史事件清單"):
        exact_list = history_res.get("exact_events", [])
        broad_list = history_res.get("broad_events", [])
        
        st.markdown(f"**精準子分類事件 ({len(exact_list)} 筆)**：")
        for item in exact_list:
            ev = item["event_info"]
            st.markdown(f"- 📅 `{ev['official_date']}` | **{ev['event_name']}** — {ev['summary']}")

        if len(broad_list) > len(exact_list):
            st.markdown(f"\n**同大類其他事件 ({len(broad_list) - len(exact_list)} 筆)**：")
            for item in broad_list:
                ev = item["event_info"]
                if ev not in [x["event_info"] for x in exact_list]:
                    st.markdown(f"- 📅 `{ev['official_date']}` | [{ev['subcategory']}] **{ev['event_name']}** — {ev['summary']}")

    st.markdown("---")

    # 5. 報告匯出與下載
    st.subheader("📥 匯出分析報告")
    report_content = format_markdown_report(active_event, analysis_res, history_res)

    col_d1, col_d2 = st.columns([2, 8])
    with col_d1:
        st.download_button(
            label="📄 下載 Markdown 報告",
            data=report_content,
            file_name=f"event_analysis_{active_event.get('official_date')}.md",
            mime="text/markdown",
            type="primary"
        )
    with col_d2:
        st.caption("可將生成的 Markdown 報告直接匯入 Obsidian、Notion 或轉換為 PDF 存檔。")
