"""
歷史事件階層式比較模組 (history_comparator.py)
依據 PLAN.md 第 4 與第 8 節規範：
1. 階層式比較：完全相同「子分類」優先，同「大分類」作為較寬鬆的參考。
2. 若精準子分類樣本不足（< 3 個），自動擴展至大分類，並明確標記擴大後的分類與樣本數。
3. 產生結構化的歷史事件平均報酬率、漲跌機率、波動度統計與可信度提示。
"""

from typing import Dict, List, Any, Optional
from config import MIN_SUB_CATEGORY_SAMPLES, TIME_WINDOWS
from sample_events import SAMPLE_EVENTS
from calculator import EventCalculator


class HistoryComparator:
    def __init__(self, calculator: Optional[EventCalculator] = None, event_pool: Optional[List[Dict[str, Any]]] = None):
        self.calculator = calculator or EventCalculator()
        self.event_pool = list(event_pool) if event_pool is not None else list(SAMPLE_EVENTS)

    def add_custom_event(self, event_dict: Dict[str, Any]):
        """動態加入使用者提供的歷史事件"""
        self.event_pool.append(event_dict)

    def find_and_compare(
        self,
        target_category: str,
        target_subcategory: str,
        exclude_date: Optional[str] = None,
        min_samples: int = MIN_SUB_CATEGORY_SAMPLES,
        time_windows: List[int] = TIME_WINDOWS
    ) -> Dict[str, Any]:
        """
        執行階層式搜尋與比較：
        1. 搜尋相同子分類 (Exact Subcategory)
        2. 若樣本不足 min_samples，擴大搜尋同大類 (Broader Category)
        3. 計算各資產在指定時間窗的平均報酬、漲跌機率與波動度
        """
        exact_events = []
        broad_events = []

        for ev in self.event_pool:
            # 排除當前正在分析的同日事件（避免重複計入）
            if exclude_date and ev.get("official_date") == exclude_date:
                continue

            if ev.get("category") == target_category:
                broad_events.append(ev)
                if ev.get("subcategory") == target_subcategory:
                    exact_events.append(ev)

        # 計算精準子分類之市場表現
        exact_analyses = []
        for ev in exact_events:
            calc_res = self.calculator.analyze_event_all_assets(
                official_date_str=ev["official_date"],
                time_windows=time_windows
            )
            exact_analyses.append({
                "event_info": ev,
                "assets": calc_res["assets"]
            })

        exact_stats = self.calculator.calculate_group_statistics(exact_analyses, time_windows=time_windows)

        # 計算廣義大分類之市場表現
        broad_analyses = []
        for ev in broad_events:
            calc_res = self.calculator.analyze_event_all_assets(
                official_date_str=ev["official_date"],
                time_windows=time_windows
            )
            broad_analyses.append({
                "event_info": ev,
                "assets": calc_res["assets"]
            })

        broad_stats = self.calculator.calculate_group_statistics(broad_analyses, time_windows=time_windows)

        # 決定比較策略與標註
        exact_count = len(exact_events)
        broad_count = len(broad_events)

        if exact_count >= min_samples:
            comparison_mode = "EXACT_SUBCATEGORY"
            recommendation_note = f"精準子分類「{target_subcategory}」樣本數充足 ({exact_count}筆)，優先參考精準比對結果。"
            primary_stats = exact_stats
            primary_events = exact_analyses
        elif exact_count > 0:
            comparison_mode = "EXPANDED_CATEGORY"
            recommendation_note = (
                f"精準子分類「{target_subcategory}」樣本僅 {exact_count} 筆（低於建議門檻 {min_samples} 筆）。"
                f"已同時提供擴大至大分類「{target_category}」({broad_count}筆) 作為宏觀輔助參考，請留意擴大分類之可信度。"
            )
            primary_stats = exact_stats
            primary_events = exact_analyses
        elif broad_count > 0:
            comparison_mode = "EXPANDED_ONLY"
            recommendation_note = (
                f"未找到相同子分類「{target_subcategory}」之歷史事件，"
                f"自動擴大至同大類「{target_category}」({broad_count}筆) 進行統計。"
            )
            primary_stats = broad_stats
            primary_events = broad_analyses
        else:
            comparison_mode = "NO_MATCH"
            recommendation_note = f"在歷史樣本庫中未找到與「{target_category}」相關之事件。"
            primary_stats = {}
            primary_events = []

        return {
            "target_category": target_category,
            "target_subcategory": target_subcategory,
            "comparison_mode": comparison_mode,
            "recommendation_note": recommendation_note,
            "exact_sample_count": exact_count,
            "broad_sample_count": broad_count,
            "exact_events": exact_analyses,
            "broad_events": broad_analyses,
            "exact_statistics": exact_stats,
            "broad_statistics": broad_stats,
            "primary_statistics": primary_stats,
            "primary_events": primary_events
        }
