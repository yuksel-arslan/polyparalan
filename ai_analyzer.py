# data/ai_analyzer.py
"""
AI destekli haber analizi ve fiyat tahmini
"""
import aiohttp
import asyncio
from typing import Dict, Optional
import json
from datetime import datetime


class AIAnalyzer:
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.news_sources = [
            "https://api.reuters.com/v3/news/",
            "https://newsapi.org/v2/everything"
        ]
        self.cache = {}

    async def analyze_news_impact(self, market_keywords: Dict) -> Dict:
        """
        Son haberleri analiz et ve piyasa etkisini tahmin et
        """
        # Son haberleri topla
        news_items = await self._fetch_recent_news(market_keywords['keywords'])

        if not news_items:
            return {'impact': 0, 'confidence': 0}

        # AI ile haber analizi
        prompt = self._create_analysis_prompt(news_items[0], market_keywords)

        async with aiohttp.ClientSession() as session:
            async with session.post(
                    "https://api.openai.com/v1/chat/completions",
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json"
                    },
                    json={
                        "model": "gpt-4",
                        "messages": [
                            {"role": "system",
                             "content": "Sen bir finansal haber analistsin. Haberlerin olasılıklara etkisini 0-1 arası sayısal olarak değerlendir."},
                            {"role": "user", "content": prompt}
                        ],
                        "temperature": 0.3
                    }
            ) as response:
                result = await response.json()
                ai_analysis = self._parse_ai_response(result)

                return {
                    'impact': ai_analysis.get('impact', 0),
                    'confidence': ai_analysis.get('confidence', 0.5),
                    'reasoning': ai_analysis.get('reasoning', ''),
                    'timestamp': datetime.now()
                }

    async def _fetch_recent_news(self, keywords: list) -> list:
        """
        İlgili haberleri topla
        """
        # Gerçek implementasyonda API'ler kullanılır
        # Şimdilik mock data dönüyoruz
        return [
            {
                'title': f'{keywords[0]} ile ilgili son dakika gelişmesi',
                'content': 'Haber detayları...',
                'source': 'Reuters',
                'timestamp': datetime.now()
            }
        ]

    def _create_analysis_prompt(self, news_item: Dict, market_keywords: Dict) -> str:
        """
        AI analizi için prompt oluştur
        """
        return f"""
        Haber: {news_item['title']}
        İçerik: {news_item['content'][:500]}

        Piyasa: {market_keywords['name']}
        Mevcut fiyat: {market_keywords.get('current_price', 0.5)}

        Sorular:
        1. Bu haber {market_keywords['name']} piyasasında "Evet" olasılığını nasıl etkiler? (0-1 arası sayı)
        2. Etkinin büyüklüğüne ne kadar güveniyorsun? (0-1 arası)
        3. Kısa bir gerekçe yaz.

        JSON formatında yanıt ver: {{"impact": 0.xx, "confidence": 0.xx, "reasoning": "..."}}
        """

    def _parse_ai_response(self, response: Dict) -> Dict:
        """
        AI yanıtını parse et
        """
        try:
            content = response['choices'][0]['message']['content']
            return json.loads(content)
        except:
            return {'impact': 0, 'confidence': 0, 'reasoning': 'Parse hatası'}