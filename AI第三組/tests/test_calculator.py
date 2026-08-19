"""
單元測試：計算核心模組 (test_calculator.py)
"""

import datetime
import pytest
import pandas as pd
from unittest.mock import MagicMock

from config import TIME_WINDOWS
from calculator import EventCalculator
from market_data import MarketDataManager


@pytest.fixture
def mock_market_data_manager():
    dm = MagicMock(spec=MarketDataManager)
    
    # 模擬基準價與目標日
    def mock_get_baseline(ticker, date_str):
        # 基準價設為 100.0
        return datetime.date.fromisoformat(date_str), 100.0

    def mock_get_price_on_or_after(ticker, target_date, max_forward_days=14):
        # 若是週末（如週六日），向後遞補至週一
        actual_date = target_date
        is_exact = True
        if target_date.weekday() == 5:  # 週六
            actual_date = target_date + datetime.timedelta(days=2)
            is_exact = False
        elif target_date.weekday() == 6:  # 週日
            actual_date = target_date + datetime.timedelta(days=1)
            is_exact = False

        # 若超過 2025-01-01 視為尚未發生的未來日期
        if target_date > datetime.date(2025, 1, 1):
            return None, None, False

        # 模擬價格：基準 100 + 天數
        days_diff = (actual_date - datetime.date(2024, 1, 1)).days
        simulated_price = 100.0 + (days_diff % 10) * 1.5
        return actual_date, simulated_price, is_exact

    dm.get_baseline_price.side_effect = mock_get_baseline
    dm.get_price_on_or_after.side_effect = mock_get_price_on_or_after
    return dm


def test_analyze_single_asset_event(mock_market_data_manager):
    calc = EventCalculator(data_manager=mock_market_data_manager)
    res = calc.analyze_single_asset_event(
        ticker="TSM",
        asset_key="TSMC",
        asset_name="台積電",
        official_date_str="2024-01-01",
        time_windows=[3, 5, 10, 30, 180]
    )

    assert res["asset_key"] == "TSMC"
    assert res["base_price"] == 100.0
    assert len(res["windows"]) == 5
    
    # 檢查 3 曆日 (2024-01-01 + 3 = 2024-01-04 週四，exact date)
    w3 = res["windows"][3]
    assert w3["status"] == "COMPLETED"
    assert w3["target_date"] == "2024-01-04"
    assert w3["is_exact_date"] is True
    assert w3["return_pct"] is not None


def test_uncompleted_future_window(mock_market_data_manager):
    calc = EventCalculator(data_manager=mock_market_data_manager)
    # 事件發生在 2024-12-01，180日後會超過 2025-01-01，應標記 PENDING
    res = calc.analyze_single_asset_event(
        ticker="INTC",
        asset_key="INTEL",
        asset_name="英特爾",
        official_date_str="2024-12-01",
        time_windows=[3, 180]
    )
    
    w3 = res["windows"][3]
    w180 = res["windows"][180]
    assert w3["status"] == "COMPLETED"
    assert w180["status"] == "PENDING"
    assert w180["return_pct"] is None


def test_calculate_group_statistics():
    # 建立兩筆模擬事件結果
    ev1 = {
        "assets": {
            "TSMC": {
                "windows": {
                    3: {"status": "COMPLETED", "return_pct": 5.0},
                    5: {"status": "COMPLETED", "return_pct": -2.0}
                }
            }
        }
    }
    ev2 = {
        "assets": {
            "TSMC": {
                "windows": {
                    3: {"status": "COMPLETED", "return_pct": 10.0},
                    5: {"status": "COMPLETED", "return_pct": 4.0}
                }
            }
        }
    }

    stats = EventCalculator.calculate_group_statistics([ev1, ev2], time_windows=[3, 5])
    tsmc_3 = stats["TSMC"][3]
    assert tsmc_3["sample_count"] == 2
    assert tsmc_3["avg_return_pct"] == 7.5
    assert tsmc_3["up_prob_pct"] == 100.0

    tsmc_5 = stats["TSMC"][5]
    assert tsmc_5["avg_return_pct"] == 1.0
    assert tsmc_5["up_prob_pct"] == 50.0
    assert tsmc_5["down_prob_pct"] == 50.0
