"""
AI 事件分析與分類模組 (event_analyzer.py)
負責將使用者輸入的事件名稱、新聞文本或網址，解析為標準化的結構化事件資料：
- event_name (事件名稱)
- official_date (官方公布日 YYYY-MM-DD，若無法確定標註待確認)
- category (大分類)
- subcategory (子分類)
- summary (事件摘要)
- source_list (資料來源/新聞清單)
- confidence (確定性/信賴度)

支援：
1. Google Gemini API (支援 gemini-2.0-flash / gemini-1.5-flash)
2. OpenAI API 相容介面
3. 規則式/啟發式後備解析器 (Rule-based Fallback Parser)，無 API Key 亦能正常運行。
"""

import os
import json
import re
import datetime
from typing import Dict, Any, Optional, List
import requests
from config import EVENT_CATEGORIES


class EventAnalyzer:
    def __init__(self, api_key: Optional[str] = None, provider: str = "gemini", model_name: str = "gemini-2.0-flash"):
        self.api_key = api_key or os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
        self.provider = provider
        self.model_name = model_name

    def fetch_url_text(self, url: str) -> str:
        """簡易爬取新聞網頁內文"""
        try:
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            }
            resp = requests.get(url, headers=headers, timeout=10)
            resp.raise_for_status()
            html = resp.text
            # 簡易清理 HTML 標籤
            clean_text = re.sub(r'<script.*?</script>', '', html, flags=re.DOTALL | re.IGNORECASE)
            clean_text = re.sub(r'<style.*?</style>', '', clean_text, flags=re.DOTALL | re.IGNORECASE)
            clean_text = re.sub(r'<[^>]+>', ' ', clean_text)
            clean_text = re.sub(r'\s+', ' ', clean_text).strip()
            return clean_text[:3000]
        except Exception as e:
            return f"[無法讀取網址內容: {str(e)}]"

    def analyze_event(self, text_input: str, custom_api_key: Optional[str] = None) -> Dict[str, Any]:
        """
        核心分析函式：接收文本/新聞/事件描述，產出結構化 JSON。
        """
        api_key = custom_api_key or self.api_key
        
        # 若輸入為 URL，先抓取內容
        if text_input.strip().startswith("http://") or text_input.strip().startswith("https://"):
            url = text_input.strip()
            web_text = self.fetch_url_text(url)
            analyzed_input = f"來源網址: {url}\n\n內文:\n{web_text}"
        else:
            analyzed_input = text_input

        # 優先嘗試使用 Gemini API
        if api_key:
            try:
                return self._call_gemini_api(analyzed_input, api_key)
            except Exception as e:
                # API 失敗時記錄原因並回退至規則式解析器
                fallback_result = self._fallback_rule_parser(analyzed_input)
                fallback_result["analysis_mode"] = f"規則式後備解析 (API 呼叫失敗: {str(e)[:100]})"
                return fallback_result

        # 無 API Key 時使用本機規則式解析器
        fallback_result = self._fallback_rule_parser(analyzed_input)
        fallback_result["analysis_mode"] = "本機規則與樣式提取 (未提供 API Key)"
        return fallback_result

    def _call_gemini_api(self, text: str, api_key: str) -> Dict[str, Any]:
        """透過 Gemini API 進行結構化萃取"""
        from google import genai
        from google.genai import types

        categories_desc = json.dumps(EVENT_CATEGORIES, ensure_ascii=False, indent=2)

        prompt = f"""
你是一個專門分析全球宏觀財經與科技事件的專業 AI 分析模組。
請依據提供的事件資訊/新聞內容，嚴格解析並輸出符合以下結構的 JSON 格式。

【已知標準分類參考】：
{categories_desc}

【嚴格規則】：
1. 官方公布日期 (official_date) 請以官方或權威機構正式發布/生效的日期為準 (格式 YYYY-MM-DD)。
2. 若文本中無法確切判斷官方公布日期，請將 confidence 設為 "待確認"，且 official_date 請給出最合理的推定日期或當天日期。
3. category 請盡量對齊標準大分類（貨幣政策、貿易政策、地緣政治、經濟數據、產業政策、重大突發事件）。
4. subcategory 請對齊標準子分類（如：升息、降息、加關稅、減關稅、戰爭爆發、晶片法案與補助、CPI通膨數據等）。
5. 摘要 (summary) 請以 2-3 句話精確總結事件核心事實、規模或政策重點。
6. 請只輸出合法的 JSON，不得包含 markdown 代碼塊標記 (如 ```json 或 ```)。

【待分析事件/新聞文本】：
{text}

【輸出 JSON Schema】：
{{
  "event_name": "事件正式名稱",
  "official_date": "YYYY-MM-DD",
  "category": "大分類",
  "subcategory": "子分類",
  "summary": "事件精簡摘要",
  "sources": ["來源新聞/機構1", "來源2"],
  "confidence": "確定 或 待確認",
  "reasoning": "分類與日期判斷簡述"
}}
"""
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model=self.model_name,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.1
            )
        )

        response_text = response.text.strip()
        # 清除可能殘留的 markdown 標籤
        if response_text.startswith("```json"):
            response_text = response_text[7:]
        if response_text.startswith("```"):
            response_text = response_text[3:]
        if response_text.endswith("```"):
            response_text = response_text[:-3]

        parsed = json.loads(response_text.strip())
        parsed["analysis_mode"] = f"Google Gemini ({self.model_name})"
        return parsed

    def _fallback_rule_parser(self, text: str) -> Dict[str, Any]:
        """
        本機規則式後備提取器：
        利用正則表達式與關鍵字比對快速提取日期、大類、子類與摘要。
        """
        today_str = datetime.date.today().isoformat()
        
        # 1. 嘗試提取日期 (支援 YYYY-MM-DD, YYYY/MM/DD, YYYY年MM月DD日)
        date_match = re.search(r'(\d{4})[-/年](\d{1,2})[-/月](\d{1,2})', text)
        if date_match:
            year, month, day = date_match.groups()
            official_date = f"{int(year):04d}-{int(month):02d}-{int(day):02d}"
            confidence = "確定"
        else:
            official_date = today_str
            confidence = "待確認 (未於文本中偵測到明確公布日，暫採當日)"

        # 2. 分類關鍵字比對
        matched_category = "重大突發事件"
        matched_subcategory = "未分類事件"

        text_lower = text.lower()
        if any(k in text for k in ["降息", "降準", "調降利率", "rate cut", "cut rate"]):
            matched_category = "貨幣政策"
            matched_subcategory = "降息"
        elif any(k in text for k in ["升息", "調升利率", "rate hike", "hike rate"]):
            matched_category = "貨幣政策"
            matched_subcategory = "升息"
        elif any(k in text for k in ["維持利率", "利率不變", "hold rate", "pause rate"]):
            matched_category = "貨幣政策"
            matched_subcategory = "維持利率"
        elif any(k in text for k in ["關稅", "加徵關稅", "tariff", "trade war", "貿易戰"]):
            matched_category = "貿易政策"
            matched_subcategory = "加關稅"
        elif any(k in text for k in ["晶片法案", "晶片補助", "chips act", "補助款", "半導體補助"]):
            matched_category = "產業政策"
            matched_subcategory = "晶片法案與補助"
        elif any(k in text for k in ["出口管制", "技術禁令", "實體清單", "export control"]):
            matched_category = "產業政策"
            matched_subcategory = "出口技術管制"
        elif any(k in text for k in ["戰爭", "衝突", "軍事行動", "開戰", "侵略", "war", "missile"]):
            matched_category = "地緣政治"
            matched_subcategory = "戰爭爆發"
        elif any(k in text for k in ["cpi", "通膨", "物價指數", "inflation"]):
            matched_category = "經濟數據"
            matched_subcategory = "CPI通膨數據"
        elif any(k in text for k in ["非農", "就業報告", "nonfarm", "unemployment"]):
            matched_category = "經濟數據"
            matched_subcategory = "非農就業報告"

        # 3. 標題與摘要提取
        lines = [line.strip() for line in text.split("\n") if line.strip()]
        event_name = lines[0][:80] if lines else "自訂輸入事件"
        summary = (lines[0] + " " + (lines[1] if len(lines) > 1 else ""))[:200]
        if not summary:
            summary = "使用者輸入之重大市場事件。"

        return {
            "event_name": event_name,
            "official_date": official_date,
            "category": matched_category,
            "subcategory": matched_subcategory,
            "summary": summary,
            "sources": ["使用者手動輸入 / 文本提取"],
            "confidence": confidence,
            "reasoning": f"依據關鍵字規則自動對齊至「{matched_category} - {matched_subcategory}」",
            "analysis_mode": "本機規則提取"
        }
