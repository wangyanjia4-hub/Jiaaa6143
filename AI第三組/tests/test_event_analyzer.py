"""
單元測試：事件分析模組 (test_event_analyzer.py)
"""

import pytest
from event_analyzer import EventAnalyzer


def test_fallback_rule_parser_date_and_category():
    analyzer = EventAnalyzer()
    
    # 測試降息關鍵字解析
    text_fed = "美國聯準會於 2024-09-18 宣布調降利率 2 碼至 4.75%-5.00%。"
    res = analyzer._fallback_rule_parser(text_fed)
    assert res["official_date"] == "2024-09-18"
    assert res["category"] == "貨幣政策"
    assert res["subcategory"] == "降息"
    assert res["confidence"] == "確定"

    # 測試關稅關鍵字解析
    text_tariff = "美國商務部於 2018年07月06日 宣布對外國進口商品加徵關稅。"
    res_t = analyzer._fallback_rule_parser(text_tariff)
    assert res_t["official_date"] == "2018-07-06"
    assert res_t["category"] == "貿易政策"
    assert res_t["subcategory"] == "加關稅"

    # 測試無明確日期時的標註
    text_no_date = "突發市場事件：某國宣布晶片補助與出口管制措施。"
    res_nd = analyzer._fallback_rule_parser(text_no_date)
    assert "待確認" in res_nd["confidence"]
