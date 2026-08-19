"""
核心計算模組 (calculator.py)
負責計算五大資產在 3 / 5 / 10 / 30 / 180 曆日的市場反應。
嚴格執行 PLAN.md 的時間與統計原則：
1. 曆日 (Calendar Days) 計算目標日期。
2. 遇休市日向後搜尋下一個交易日，並詳實記錄目標日期與實際採用資料日期。
3. 若時間窗尚未走完，明確標示「尚未完成」，絕不虛構數值。
4. 支援單一事件報酬計算，以及多事件的平均報酬率、漲跌機率、波動度統計。
"""

import datetime
from typing import Dict, List, Optional, Any
import numpy as np
import pandas as pd
from config import TIME_WINDOWS, DEFAULT_ASSETS
from market_data import MarketDataManager


class EventCalculator:
    def __init__(self, data_manager: Optional[MarketDataManager] = None):
        self.dm = data_manager or MarketDataManager()

    def analyze_single_asset_event(
        self,
        ticker: str,
        asset_key: str,
        asset_name: str,
        official_date_str: str,
        time_windows: List[int] = TIME_WINDOWS,
    ) -> Dict[str, Any]:
        """
        計算單一資產在指定事件發生後的各時間窗反應。
        """
        event_date = datetime.date.fromisoformat(official_date_str)
        
        # 1. 取得基準日與基準收盤價
        try:
            base_date, base_price = self.dm.get_baseline_price(ticker, official_date_str)
        except Exception as e:
            return {
                "asset_key": asset_key,
                "asset_name": asset_name,
                "ticker": ticker,
                "error": str(e),
                "windows": {}
            }

        windows_result = {}
        for w in time_windows:
            target_date = event_date + datetime.timedelta(days=w)
            actual_date, price, is_exact = self.dm.get_price_on_or_after(ticker, target_date)

            if price is not None and actual_date is not None:
                ret_pct = ((price - base_price) / base_price) * 100.0 if base_price > 0 else 0.0
                windows_result[w] = {
                    "target_date": target_date.isoformat(),
                    "actual_date": actual_date.isoformat(),
                    "is_exact_date": is_exact,
                    "date_diff_days": (actual_date - target_date).days,
                    "base_price": round(base_price, 4),
                    "end_price": round(price, 4),
                    "return_pct": round(ret_pct, 2),
                    "is_up": ret_pct > 0,
                    "is_down": ret_pct < 0,
                    "is_flat": ret_pct == 0,
                    "status": "COMPLETED"
                }
            else:
                windows_result[w] = {
                    "target_date": target_date.isoformat(),
                    "actual_date": None,
                    "is_exact_date": False,
                    "date_diff_days": None,
                    "base_price": round(base_price, 4),
                    "end_price": None,
                    "return_pct": None,
                    "is_up": None,
                    "is_down": None,
                    "is_flat": None,
                    "status": "PENDING"  # 尚未滿足觀察期間
                }

        return {
            "asset_key": asset_key,
            "asset_name": asset_name,
            "ticker": ticker,
            "base_date": base_date.isoformat(),
            "base_price": round(base_price, 4),
            "official_date": official_date_str,
            "windows": windows_result
        }

    def analyze_event_all_assets(
        self,
        official_date_str: str,
        custom_tickers: Optional[Dict[str, str]] = None,
        time_windows: List[int] = TIME_WINDOWS
    ) -> Dict[str, Any]:
        """
        對五大指定資產進行完整事件時間窗分析。
        """
        results = {}
        for key, info in DEFAULT_ASSETS.items():
            ticker = custom_tickers.get(key, info["ticker"]) if custom_tickers else info["ticker"]
            res = self.analyze_single_asset_event(
                ticker=ticker,
                asset_key=key,
                asset_name=info["name"],
                official_date_str=official_date_str,
                time_windows=time_windows
            )
            results[key] = res

        return {
            "official_date": official_date_str,
            "assets": results
        }

    @staticmethod
    def calculate_group_statistics(
        events_analysis_list: List[Dict[str, Any]],
        time_windows: List[int] = TIME_WINDOWS
    ) -> Dict[str, Dict[int, Dict[str, Any]]]:
        """
        計算多個事件集合在各資產、各時間窗下的統計指標：
        1. 平均報酬率 (Mean Return)
        2. 上漲機率 (Up Probability %)
        3. 下跌機率 (Down Probability %)
        4. 波動程度 (標準差 Std Dev, 最大值, 最小值)
        5. 有效樣本數 (Sample Count) 與可信度提示
        """
        stats: Dict[str, Dict[int, Dict[str, Any]]] = {}

        for asset_key in DEFAULT_ASSETS.keys():
            stats[asset_key] = {}
            for w in time_windows:
                returns = []
                up_count = 0
                down_count = 0
                flat_count = 0
                pending_count = 0

                for ev in events_analysis_list:
                    asset_res = ev.get("assets", {}).get(asset_key, {})
                    w_res = asset_res.get("windows", {}).get(w, {})
                    if w_res.get("status") == "COMPLETED" and w_res.get("return_pct") is not None:
                        r = w_res["return_pct"]
                        returns.append(r)
                        if r > 0:
                            up_count += 1
                        elif r < 0:
                            down_count += 1
                        else:
                            flat_count += 1
                    else:
                        pending_count += 1

                n = len(returns)
                if n > 0:
                    avg_ret = float(np.mean(returns))
                    std_dev = float(np.std(returns, ddof=1)) if n > 1 else 0.0
                    up_prob = (up_count / n) * 100.0
                    down_prob = (down_count / n) * 100.0
                    min_ret = float(np.min(returns))
                    max_ret = float(np.max(returns))
                    median_ret = float(np.median(returns))
                else:
                    avg_ret = None
                    std_dev = None
                    up_prob = None
                    down_prob = None
                    min_ret = None
                    max_ret = None
                    median_ret = None

                # 可信度評估
                if n >= 5:
                    reliability = "中等至高 (樣本數充足)"
                elif 2 <= n < 5:
                    reliability = "低至中 (小樣本僅供參考)"
                elif n == 1:
                    reliability = "單一歷史案例 (無統計代表性)"
                else:
                    reliability = "無有效資料"

                stats[asset_key][w] = {
                    "sample_count": n,
                    "pending_count": pending_count,
                    "avg_return_pct": round(avg_ret, 2) if avg_ret is not None else None,
                    "median_return_pct": round(median_ret, 2) if median_ret is not None else None,
                    "std_dev_pct": round(std_dev, 2) if std_dev is not None else None,
                    "up_prob_pct": round(up_prob, 1) if up_prob is not None else None,
                    "down_prob_pct": round(down_prob, 1) if down_prob is not None else None,
                    "min_return_pct": round(min_ret, 2) if min_ret is not None else None,
                    "max_return_pct": round(max_ret, 2) if max_ret is not None else None,
                    "reliability": reliability,
                    "raw_returns": returns
                }

        return stats
