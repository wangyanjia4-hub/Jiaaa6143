"""
範例與歷史標竿事件庫 (sample_events.py)
內建重要歷史事件資訊，用於：
1. 階層式歷史事件比較與統計基準。
2. 快速展示與自動化測試。
3. 現場無網路或離線時的備用比對資料庫。
"""

from typing import List, Dict, Any

SAMPLE_EVENTS: List[Dict[str, Any]] = [
    # --- 貨幣政策 (Monetary Policy) ---
    {
        "id": "fed_cut_2024_09",
        "event_name": "美國聯準會啟動降息循環 (降息2碼 50bps)",
        "official_date": "2024-09-18",
        "category": "貨幣政策",
        "subcategory": "降息",
        "summary": "FOMC宣布降息50個基點至4.75%-5.00%，為2020年3月以來首次降息，標誌著緊縮週期結束。",
        "sources": ["聯準會官方聲明 (Federal Reserve Release)", "Reuters", "Bloomberg"],
        "confidence": "確定"
    },
    {
        "id": "fed_cut_2020_03_emergency",
        "event_name": "美國聯準會緊急降息至零利率",
        "official_date": "2020-03-15",
        "category": "貨幣政策",
        "subcategory": "降息",
        "summary": "為因應新冠疫情衝擊，聯準會緊急將聯邦基金基準利率目標區間調降至 0%-0.25%，並重啟量化寬鬆。",
        "sources": ["Federal Reserve Statement", "WSJ"],
        "confidence": "確定"
    },
    {
        "id": "fed_cut_2019_07",
        "event_name": "聯準會預防性降息1碼 (2019首次降息)",
        "official_date": "2019-07-31",
        "category": "貨幣政策",
        "subcategory": "降息",
        "summary": "聯準會宣布降息25個基點，為2008年金融海嘯以來的首次降息，定位為預防性降息。",
        "sources": ["Federal Reserve Statement", "CNBC"],
        "confidence": "確定"
    },
    {
        "id": "fed_hike_2022_03",
        "event_name": "美國聯準會啟動升息抗通膨 (升息1碼)",
        "official_date": "2022-03-16",
        "category": "貨幣政策",
        "subcategory": "升息",
        "summary": "FOMC宣布調升利率25個基點，正式啟動對抗40年來最高通膨的激進升息循環。",
        "sources": ["Federal Reserve Press Release", "FT"],
        "confidence": "確定"
    },
    {
        "id": "fed_hike_2022_06_75bps",
        "event_name": "聯準會單次升息3碼 (75bps激進緊縮)",
        "official_date": "2022-06-15",
        "category": "貨幣政策",
        "subcategory": "升息",
        "summary": "由於5月CPI爆表達到8.6%，聯準會自1994年以來首度單次升息75個基點。",
        "sources": ["Federal Reserve Statement", "Bloomberg"],
        "confidence": "確定"
    },
    {
        "id": "boj_end_negative_rate_2024",
        "event_name": "日本央行結束負利率政策 (17年來首度升息)",
        "official_date": "2024-03-19",
        "category": "貨幣政策",
        "subcategory": "升息",
        "summary": "日本央行 (BOJ) 宣布結束負利率政策，將無擔保隔夜拆款利率引導至0%至0.1%區間，並廢除殖利率曲線控制 (YCC)。",
        "sources": ["Bank of Japan Statement", "Nikkei Asia"],
        "confidence": "確定"
    },
    {
        "id": "boj_hike_2024_07",
        "event_name": "日本央行再度升息至0.25%引發日圓套利平倉",
        "official_date": "2024-07-31",
        "category": "貨幣政策",
        "subcategory": "升息",
        "summary": "日本央行將政策利率調升至0.25%，並公布縮減購債計畫，引發全球日圓套利交易劇烈平倉潮。",
        "sources": ["Bank of Japan Statement", "Reuters"],
        "confidence": "確定"
    },

    # --- 貿易政策 (Trade Policy) ---
    {
        "id": "us_china_tariff_2018_07",
        "event_name": "美國對中國340億美元商品加徵25%關稅生效",
        "official_date": "2018-07-06",
        "category": "貿易政策",
        "subcategory": "加關稅",
        "summary": "美國依據301條款正式對價值340億美元的中國進口產品課徵25%關稅，中美貿易戰正式開打。",
        "sources": ["USTR 官方公告", "Reuters"],
        "confidence": "確定"
    },
    {
        "id": "us_china_tariff_2019_05",
        "event_name": "美國將2000億美元中國商品關稅自10%上調至25%",
        "official_date": "2019-05-10",
        "category": "貿易政策",
        "subcategory": "加關稅",
        "summary": "談判陷入僵局後，美國正式將2000億美元中國商品的懲罰性關稅稅率由10%調升至25%。",
        "sources": ["Federal Register / USTR", "CNBC"],
        "confidence": "確定"
    },
    {
        "id": "us_china_phase1_2020_01",
        "event_name": "美中簽署第一階段經貿協議",
        "official_date": "2020-01-15",
        "category": "貿易政策",
        "subcategory": "簽署貿易協議",
        "summary": "美中兩國在白宮正式簽署第一階段經貿協議，暫緩進一步加徵關稅，中方承諾擴大採購美國商品。",
        "sources": ["White House Press Release", "Xinhua"],
        "confidence": "確定"
    },

    # --- 地緣政治 (Geopolitical) ---
    {
        "id": "russia_ukraine_war_2022_02",
        "event_name": "俄烏衝突爆發 (俄羅斯對烏克蘭發起軍事行動)",
        "official_date": "2022-02-24",
        "category": "地緣政治",
        "subcategory": "戰爭爆發",
        "summary": "俄羅斯正式向烏克蘭發起全面軍事行動，引發歐美對俄全面制裁及全球原物料、金價、能源劇烈波動。",
        "sources": ["UN Security Council", "Reuters", "BBC"],
        "confidence": "確定"
    },
    {
        "id": "israel_hamas_2023_10",
        "event_name": "以哈衝突爆發 (中東地緣局勢驟升)",
        "official_date": "2023-10-07",
        "category": "地緣政治",
        "subcategory": "戰爭爆發",
        "summary": "哈瑪斯突襲以色列南部引發全面軍事衝突，中東地緣政治風險劇增，避險資產如黃金與美元走揚。",
        "sources": ["Reuters", "AP News", "Al Jazeera"],
        "confidence": "確定"
    },

    # --- 產業政策 (Industrial Policy) ---
    {
        "id": "us_chips_act_2022_08",
        "event_name": "美國總統簽署《晶片與科學法案》(CHIPS Act)",
        "official_date": "2022-08-09",
        "category": "產業政策",
        "subcategory": "晶片法案與補助",
        "summary": "美國正式簽署晶片法案，提供527億美元直接資金與研發補助，扶植台積電、英特爾等半導體在美設廠製造。",
        "sources": ["The White House Statement", "Commerce Department"],
        "confidence": "確定"
    },
    {
        "id": "us_chip_export_control_2022_10",
        "event_name": "美國宣布全面限制對中國出口先進半導體與設備",
        "official_date": "2022-10-07",
        "category": "產業政策",
        "subcategory": "出口技術管制",
        "summary": "美國商務部BIS發布最嚴苛出口管制新規，限制先進AI運算晶片及半導體製造設備向中國銷售。",
        "sources": ["Bureau of Industry and Security (BIS) Rule", "WSJ"],
        "confidence": "確定"
    },
    {
        "id": "us_chips_grant_intel_2024_03",
        "event_name": "美國宣布提供英特爾85億美元晶片法案直接補助",
        "official_date": "2024-03-20",
        "category": "產業政策",
        "subcategory": "晶片法案與補助",
        "summary": "美國商務部宣布與英特爾達成初步協議，提供高達85億美元直接撥款與110億美元低利貸款。",
        "sources": ["US Department of Commerce", "Intel Newsroom"],
        "confidence": "確定"
    },
    {
        "id": "us_chips_grant_tsmc_2024_04",
        "event_name": "美國宣布提供台積電亞利桑那廠66億美元晶片補助",
        "official_date": "2024-04-08",
        "category": "產業政策",
        "subcategory": "晶片法案與補助",
        "summary": "美國商務部宣布依晶片法案給予台積電66億美元補助，台積電宣布擴大投資並興建第三座晶圓廠。",
        "sources": ["US Department of Commerce", "TSMC Press Release"],
        "confidence": "確定"
    },

    # --- 經濟數據 (Economic Data) ---
    {
        "id": "us_cpi_peak_2022_06",
        "event_name": "美國公布2022年5月CPI年增率9.1% (創40年新高)",
        "official_date": "2022-06-10",
        "category": "經濟數據",
        "subcategory": "CPI通膨數據",
        "summary": "美國勞工部公布5月消費者物價指數(CPI)年增率衝上8.6%（隨後6月達9.1%），大幅超出市場預期引發市場恐慌。",
        "sources": ["BLS (U.S. Bureau of Labor Statistics)", "CNBC"],
        "confidence": "確定"
    },
    {
        "id": "us_cpi_cooling_2022_11",
        "event_name": "美國公布10月CPI大幅降溫至7.7% (通膨見頂訊號)",
        "official_date": "2022-11-10",
        "category": "經濟數據",
        "subcategory": "CPI通膨數據",
        "summary": "美國公布10月CPI年增率降至7.7%，低於預期的8.0%，核心CPI同步放緩，市場押注升息步伐放慢。",
        "sources": ["BLS", "Bloomberg"],
        "confidence": "確定"
    }
]
