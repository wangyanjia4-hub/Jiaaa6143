"""
配置模組 (config.py)
定義五大資產標的、觀察時間窗、階層式事件分類以及全域常數。
遵循 PLAN.md、MEMORY.md 與 QUESTIONS.md 規範。
"""

import os
from typing import Dict, List, Any

# 觀察時間窗（單位：曆日）
TIME_WINDOWS: List[int] = [3, 5, 10, 30, 180]

# 五大指定分析資產配置
# 預設標的代號使用 yfinance 格式
DEFAULT_ASSETS: Dict[str, Dict[str, Any]] = {
    "USD": {
        "name": "美元 (USD Index)",
        "ticker": "DX-Y.NYB",
        "alt_ticker": "UUP",
        "description": "美元指數 (DXY)，反映美元對一籃子主要貨幣的相對強弱",
        "unit": "點",
        "direction_note": "上漲代表美元走強，下跌代表美元走弱"
    },
    "JPY": {
        "name": "日圓 (USD/JPY)",
        "ticker": "JPY=X",
        "alt_ticker": "FXY",
        "description": "美元兌日圓匯率 (1美元兌多少日圓)",
        "unit": "JPY",
        "direction_note": "數值上升代表美元升值/日圓貶值；數值下降代表日圓升值"
    },
    "GOLD": {
        "name": "黃金 (Gold Futures)",
        "ticker": "GC=F",
        "alt_ticker": "GLD",
        "description": "COMEX 黃金期貨價格，作為避險與通膨指標",
        "unit": "USD/oz",
        "direction_note": "上漲代表金價攀升（避險/通膨需求），下跌代表金價回落"
    },
    "TSMC": {
        "name": "台積電 (TSMC ADR)",
        "ticker": "TSM",
        "alt_ticker": "2330.TW",
        "description": "台積電美股存託憑證 (ADR) 或台股現貨 (2330.TW)，半導體製造風向球",
        "unit": "USD",
        "direction_note": "上漲代表市值擴張，下跌代表市值回調"
    },
    "INTEL": {
        "name": "英特爾 (Intel)",
        "ticker": "INTC",
        "alt_ticker": None,
        "description": "英特爾美股現貨 (INTC)，美國晶片與 IDM 指標",
        "unit": "USD",
        "direction_note": "上漲代表股價攀升，下跌代表股價走跌"
    }
}

# 階層式事件分類定義
EVENT_CATEGORIES: Dict[str, List[str]] = {
    "貨幣政策": ["升息", "降息", "維持利率", "量化寬鬆 (QE)", "量化緊縮 (QT)"],
    "貿易政策": ["加關稅", "減關稅", "出口管制", "進口配額", "簽署貿易協議"],
    "地緣政治": ["戰爭爆發", "軍事衝突", "經濟制裁", "外交抗議", "地緣軍演"],
    "經濟數據": ["CPI通膨數據", "GDP經濟成長", "非農就業報告", "PMI採購經理人指數", "零售銷售數據"],
    "產業政策": ["晶片法案與補助", "科技反壟斷與調查", "出口技術管制", "能源補貼與轉型"],
    "重大突發事件": ["公衛疫情擴散", "重大自然災害", "金融機構流動性危機", "供應鏈中斷"]
}

# 歷史相似比對參數
MIN_SUB_CATEGORY_SAMPLES = 3  # 子分類最低推薦樣本數，不足時自動擴展至大類

# 最大向後搜尋交易天天數（當目標日期遇假日或資料缺失時）
MAX_FORWARD_SEARCH_DAYS = 14

# 本地快取路徑
CACHE_DIR = os.path.join(os.path.dirname(__file__), ".cache")
