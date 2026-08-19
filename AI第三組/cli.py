"""
命令列執行與報告匯出模組 (cli.py)
提供命令列分析、歷史比較與報告輸出功能。
遵循 PLAN.md 第 1、2、6、7、9 節要求。
"""

import argparse
import json
import os
import sys

# 避免 Windows 終端機 cp950 編碼錯誤
if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
from typing import Optional
from config import DEFAULT_ASSETS, TIME_WINDOWS
from sample_events import SAMPLE_EVENTS
from event_analyzer import EventAnalyzer
from calculator import EventCalculator
from history_comparator import HistoryComparator


def format_markdown_report(
    event_info: dict,
    analysis_res: dict,
    history_res: Optional[dict] = None
) -> str:
    """生成結構化 Markdown 分析報告"""
    lines = []
    lines.append(f"# 重大事件跨市場反應分析報告：{event_info.get('event_name', '未命名事件')}\n")
    lines.append("> **免責聲明與工具定位**：本報告由 AI 事件分析工具自動生成，定位為客觀歷史反應與決策參考，**不宣稱預測未來，亦不構成任何投資買賣建議**。\n")
    
    # 1. 事件基本資訊
    lines.append("## 1. 事件與分類資訊")
    lines.append(f"- **官方公布日期**：`{event_info.get('official_date')}`")
    lines.append(f"- **事件分類 (大類)**：`{event_info.get('category')}`")
    lines.append(f"- **事件分類 (子類)**：`{event_info.get('subcategory')}`")
    lines.append(f"- **可信度/確定性**：`{event_info.get('confidence', '確定')}`")
    lines.append(f"- **事件摘要**：{event_info.get('summary', '無')}")
    if event_info.get("sources"):
        lines.append(f"- **參考來源**：{', '.join(event_info['sources'])}")
    if event_info.get("analysis_mode"):
        lines.append(f"- **分析引擎**：`{event_info['analysis_mode']}`")
    lines.append("")

    # 2. 五大資產 × 五時間窗 表現矩陣
    lines.append("## 2. 五大資產市場反應 (3 / 5 / 10 / 30 / 180 曆日)")
    lines.append("*註：基準價格採事件公布日前最近交易日收盤價；目標日若遇休市，向後尋找下一個交易日並標註實際日期。*\n")

    # 建立 Markdown 表格
    header = "| 資產名稱 (標的) | 基準日與基準價 | 3 曆日 | 5 曆日 | 10 曆日 | 30 曆日 | 180 曆日 |"
    sep = "| :--- | :--- | :---: | :---: | :---: | :---: | :---: |"
    lines.append(header)
    lines.append(sep)

    assets_data = analysis_res.get("assets", {})
    for key, info in DEFAULT_ASSETS.items():
        res = assets_data.get(key, {})
        base_str = f"{res.get('base_date', 'N/A')}<br>({res.get('base_price', 'N/A')} {info['unit']})"
        row = [f"**{info['name']}**<br>`{res.get('ticker')}`", base_str]
        
        windows = res.get("windows", {})
        for w in TIME_WINDOWS:
            w_data = windows.get(w, {})
            status = w_data.get("status")
            if status == "COMPLETED":
                ret = w_data.get("return_pct")
                ret_str = f"+{ret}%" if ret > 0 else f"{ret}%"
                arrow = "🟢" if ret > 0 else ("🔴" if ret < 0 else "⚪")
                date_tag = "" if w_data.get("is_exact_date") else f"<br><small>(實:{w_data.get('actual_date')})</small>"
                cell = f"{arrow} **{ret_str}**{date_tag}"
            else:
                cell = "⏳ *尚未完成*"
            row.append(cell)
        lines.append("| " + " | ".join(row) + " |")
    lines.append("")

    # 3. 歷史相似事件階層比對
    if history_res:
        lines.append("## 3. 歷史相似事件階層比對與統計")
        lines.append(f"- **比對模式**：`{history_res.get('comparison_mode')}`")
        lines.append(f"- **備註說明**：{history_res.get('recommendation_note')}")
        lines.append(f"- **精準子分類樣本數**：{history_res.get('exact_sample_count')} 筆 | **同大類樣本數**：{history_res.get('broad_sample_count')} 筆\n")

        p_stats = history_res.get("primary_statistics", {})
        if p_stats:
            lines.append("### 歷史相似事件之平均報酬與勝率統計")
            h_header = "| 資產 | 時間窗 | 樣本數 | 平均報酬率 | 上漲機率 | 下跌機率 | 波動度(標差) | 可信度提示 |"
            h_sep = "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |"
            lines.append(h_header)
            lines.append(h_sep)

            for key, info in DEFAULT_ASSETS.items():
                astats = p_stats.get(key, {})
                for w in TIME_WINDOWS:
                    ws = astats.get(w, {})
                    n = ws.get("sample_count", 0)
                    if n > 0:
                        avg_r = ws.get("avg_return_pct")
                        avg_str = f"+{avg_r}%" if avg_r > 0 else f"{avg_r}%"
                        up_p = f"{ws.get('up_prob_pct')}%"
                        down_p = f"{ws.get('down_prob_pct')}%"
                        std_d = f"{ws.get('std_dev_pct')}%"
                        rel = ws.get("reliability")
                    else:
                        avg_str, up_p, down_p, std_d, rel = "-", "-", "-", "-", "無足夠歷史樣本"
                    lines.append(f"| {info['name']} | {w}日 | {n} | {avg_str} | {up_p} | {down_p} | {std_d} | {rel} |")
            lines.append("")

    # 4. 分析限制與注意事項 (PLAN.md 第 10 節)
    lines.append("## 4. 分析限制與注意事項 (Limitations)")
    lines.append("1. **非因果保證**：金融市場走勢受多重宏觀與微觀因素共同驅動，觀察到的漲跌幅不能單純歸因於單一事件。")
    lines.append("2. **跨市場交易時間差異**：美股、台股、外匯與商品市場有各自的交易時段與國定休市日，日期已自動校正至最近可取得交易日。")
    lines.append("3. **歷史樣本局限性**：歷史不會完全重演，低樣本統計（樣本數 < 5）可能存在高度偏誤，僅供決策結構化參考。")
    lines.append("4. **未完成時間窗**：距今未滿觀察窗之數據已明確標記為「尚未完成」，未作任何推估補值。\n")

    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="通用型事件分析工具 (AI第三組)")
    parser.add_argument("--preset", type=str, help="選擇內建預設事件 ID (如 fed_cut_2024_09)")
    parser.add_argument("--event", type=str, help="手動輸入事件名稱或新聞文本")
    parser.add_argument("--date", type=str, help="指定官方公布日期 (YYYY-MM-DD)")
    parser.add_argument("--output", type=str, default="report.md", help="輸出報告檔案路徑 (預設: report.md)")
    parser.add_argument("--list-presets", action="store_true", help="列出所有內建範例事件")

    args = parser.parse_args()

    if args.list_presets:
        print("\n【內建範例事件清單】")
        for ev in SAMPLE_EVENTS:
            print(f"  - [{ev['id']}] {ev['official_date']} | {ev['category']} / {ev['subcategory']} | {ev['event_name']}")
        return

    analyzer = EventAnalyzer()
    calculator = EventCalculator()
    comparator = HistoryComparator(calculator=calculator)

    # 1. 決定事件資料
    if args.preset:
        matched = [ev for ev in SAMPLE_EVENTS if ev["id"] == args.preset]
        if not matched:
            print(f"錯誤：找不到預設事件 ID '{args.preset}'，請使用 --list-presets 查看可用清單。")
            sys.exit(1)
        event_info = matched[0]
    elif args.event:
        print("正在進行 AI 事件分析與結構化解析...")
        event_info = analyzer.analyze_event(args.event)
        if args.date:
            event_info["official_date"] = args.date
            event_info["confidence"] = "使用者指定"
    else:
        # 預設使用 2024 聯準會降息作為展示範例
        event_info = SAMPLE_EVENTS[0]
        print(f"未指定參數，預設分析：{event_info['event_name']} ({event_info['official_date']})")

    # 2. 計算五大資產市場反應
    print(f"正在計算五大資產在事件 ({event_info['official_date']}) 後之 3/5/10/30/180 曆日反應...")
    analysis_res = calculator.analyze_event_all_assets(event_info["official_date"])

    # 3. 階層式歷史相似事件比對
    print(f"正在進行階層式歷史事件比對 ({event_info.get('category')} / {event_info.get('subcategory')})...")
    history_res = comparator.find_and_compare(
        target_category=event_info.get("category", "貨幣政策"),
        target_subcategory=event_info.get("subcategory", "降息"),
        exclude_date=event_info.get("official_date")
    )

    # 4. 生成並輸出報告
    report_md = format_markdown_report(event_info, analysis_res, history_res)
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(report_md)

    print(f"\n[成功] 分析完成！報告已儲存至：{args.output}")
    print("\n" + "="*50)
    print(report_md[:1200] + "\n...\n(完整內容請檢視輸出檔案)")


if __name__ == "__main__":
    main()
