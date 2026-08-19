"""
單元測試：歷史階層式比較模組 (test_history_comparator.py)
"""

import pytest
from unittest.mock import MagicMock
from history_comparator import HistoryComparator
from calculator import EventCalculator


def test_hierarchical_comparison_expansion():
    # 建立 Mock Calculator
    calc = MagicMock(spec=EventCalculator)
    calc.analyze_event_all_assets.return_value = {
        "official_date": "2020-01-01",
        "assets": {
            "TSMC": {"windows": {3: {"status": "COMPLETED", "return_pct": 2.5}}},
            "USD": {"windows": {3: {"status": "COMPLETED", "return_pct": 0.5}}},
            "JPY": {"windows": {3: {"status": "COMPLETED", "return_pct": -0.8}}},
            "GOLD": {"windows": {3: {"status": "COMPLETED", "return_pct": 1.2}}},
            "INTEL": {"windows": {3: {"status": "COMPLETED", "return_pct": 3.0}}}
        }
    }
    calc.calculate_group_statistics.return_value = {
        "TSMC": {3: {"sample_count": 1, "avg_return_pct": 2.5, "up_prob_pct": 100.0}}
    }

    # 模擬事件庫：同大類有 3 筆，但該子類僅 1 筆
    custom_pool = [
        {"id": "e1", "category": "貨幣政策", "subcategory": "降息", "official_date": "2020-03-15", "event_name": "降息1"},
        {"id": "e2", "category": "貨幣政策", "subcategory": "升息", "official_date": "2022-03-16", "event_name": "升息1"},
        {"id": "e3", "category": "貨幣政策", "subcategory": "升息", "official_date": "2022-06-15", "event_name": "升息2"}
    ]

    comparator = HistoryComparator(calculator=calc, event_pool=custom_pool)

    # 搜尋「降息」：子類只有 1 筆 (< 3)，應觸發階層擴展
    res = comparator.find_and_compare(
        target_category="貨幣政策",
        target_subcategory="降息",
        min_samples=3
    )

    assert res["comparison_mode"] == "EXPANDED_CATEGORY"
    assert res["exact_sample_count"] == 1
    assert res["broad_sample_count"] == 3
    assert "擴大至大分類" in res["recommendation_note"]
