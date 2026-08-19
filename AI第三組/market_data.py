"""
市場資料獲取與快取模組 (market_data.py)
負責透過 yfinance 獲取五大資產之歷史價格，處理時區、休市日、本地快取與目標日向後遞補搜尋。
嚴格遵守 PLAN.md 的時間與價格規則：
1. 基準價格：事件發生前最近一個交易日的收盤價。
2. 目標日期若無交易資料（如週末或假日），往後尋找下一個可取得資料。
3. 標記「目標日期」與「實際採用資料日期」。
4. 距今尚未發生的時間窗不虛構資料。
"""

import os
import datetime
from typing import Dict, Optional, Tuple, Any
import pandas as pd
import yfinance as yf
from config import DEFAULT_ASSETS, CACHE_DIR, MAX_FORWARD_SEARCH_DAYS

# 確保快取目錄存在
os.makedirs(CACHE_DIR, exist_ok=True)


class MarketDataManager:
    def __init__(self, cache_dir: str = CACHE_DIR, use_cache: bool = True):
        self.cache_dir = cache_dir
        self.use_cache = use_cache
        self._memory_cache: Dict[str, pd.DataFrame] = {}

    def get_cache_path(self, ticker: str) -> str:
        safe_ticker = ticker.replace("^", "_").replace("=", "_").replace(".", "_")
        return os.path.join(self.cache_dir, f"{safe_ticker}.csv")

    def fetch_history(
        self, ticker: str, start_date: str = "2015-01-01", force_refresh: bool = False
    ) -> pd.DataFrame:
        """
        獲取指定標的之歷史收盤資料，優先使用快取。
        回傳 DataFrame 索引為 datetime.date，包含 'Close', 'Open', 'High', 'Low', 'Volume' 等欄位。
        """
        if not force_refresh and ticker in self._memory_cache:
            return self._memory_cache[ticker]

        cache_path = self.get_cache_path(ticker)

        # 嘗試讀取本地快取
        if not force_refresh and self.use_cache and os.path.exists(cache_path):
            try:
                df = pd.read_csv(cache_path, index_col=0, parse_dates=True)
                # 確保 index 為 date 物件
                df.index = [d.date() if isinstance(d, pd.Timestamp) else pd.to_datetime(d).date() for d in df.index]
                self._memory_cache[ticker] = df
                return df
            except Exception:
                pass

        # 線上下載
        try:
            # yfinance 下載歷史資料
            ticker_obj = yf.Ticker(ticker)
            df = ticker_obj.history(start=start_date, auto_adjust=True)
            if df.empty:
                # 備用嘗試 download
                df = yf.download(ticker, start=start_date, progress=False)

            if df.empty:
                raise ValueError(f"無法取得標的 {ticker} 之歷史資料")

            # 清理時區資訊並轉為 date 索引
            if isinstance(df.columns, pd.MultiIndex):
                # 針對部分 yfinance 版本回傳 multi-index 扁平化
                df.columns = df.columns.get_level_values(0)

            # 去除時區並將索引標準化為 date
            df.index = pd.to_datetime(df.index).tz_localize(None)
            df.index = [d.date() for d in df.index]
            df = df[~df.index.duplicated(keep="last")]
            df = df.sort_index()

            # 儲存至本地快取
            if self.use_cache:
                df.to_csv(cache_path)

            self._memory_cache[ticker] = df
            return df
        except Exception as e:
            # 若線上下載失敗且本地快取存在，退回使用快取
            if os.path.exists(cache_path):
                df = pd.read_csv(cache_path, index_col=0, parse_dates=True)
                df.index = [d.date() if isinstance(d, pd.Timestamp) else pd.to_datetime(d).date() for d in df.index]
                self._memory_cache[ticker] = df
                return df
            raise RuntimeError(f"下載標的 {ticker} 歷史資料失敗: {str(e)}")

    def get_baseline_price(
        self, ticker: str, event_date_str: str
    ) -> Tuple[datetime.date, float]:
        """
        依 PLAN.md 規則：
        基準價格：事件發生前最近一個交易日的收盤價。
        回傳: (基準交易日期, 收盤價)
        """
        df = self.fetch_history(ticker)
        event_date = datetime.date.fromisoformat(event_date_str)

        # 篩選 <= event_date 的所有交易日
        valid_trading_days = [d for d in df.index if d <= event_date]
        if not valid_trading_days:
            raise ValueError(f"標的 {ticker} 在事件日期 {event_date} 前無可用交易日資料")

        base_date = max(valid_trading_days)
        base_price = float(df.loc[base_date, "Close"])
        return base_date, base_price

    def get_price_on_or_after(
        self, ticker: str, target_date: datetime.date, max_forward_days: int = MAX_FORWARD_SEARCH_DAYS
    ) -> Tuple[Optional[datetime.date], Optional[float], bool]:
        """
        依 PLAN.md 規則：
        目標日期若沒有該資產的交易資料（週末/假日），往後尋找下一個可取得資料。
        若目標日期已超過現有最新資料日期（即尚未發生），則回傳 None。

        回傳: (實際資料日期, 收盤價, 是否為目標當日)
        """
        df = self.fetch_history(ticker)
        if df.empty:
            return None, None, False

        latest_available_date = max(df.index)

        # 若目標日期大於最新資料日期，表示尚未發生
        if target_date > latest_available_date:
            return None, None, False

        # 往後搜尋下一個交易日
        cur_date = target_date
        search_limit = target_date + datetime.timedelta(days=max_forward_days)

        while cur_date <= search_limit and cur_date <= latest_available_date:
            if cur_date in df.index:
                price = float(df.loc[cur_date, "Close"])
                is_exact = (cur_date == target_date)
                return cur_date, price, is_exact
            cur_date += datetime.timedelta(days=1)

        return None, None, False

    def preload_all_assets(self, custom_tickers: Optional[Dict[str, str]] = None) -> Dict[str, bool]:
        """
        預先載入五大指定資產的歷史資料，確保展示或計算時流暢。
        """
        assets = DEFAULT_ASSETS
        results = {}
        for key, info in assets.items():
            ticker = custom_tickers.get(key, info["ticker"]) if custom_tickers else info["ticker"]
            try:
                self.fetch_history(ticker)
                results[key] = True
            except Exception:
                results[key] = False
        return results
