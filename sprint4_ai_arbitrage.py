# strategies/sprint4_ai_arbitrage.py
"""
Sprint 4: AI Destekli Arbitraj Stratejisi
- AI ile haber analizi
- Piyasa fiyatı ile AI tahmini arasındaki farktan kazanç
"""
class AIArbitrageStrategy:
    def __init__(self, client, risk_manager, ai_analyzer):
        self.client = client
        self.risk_manager = risk_manager
        self.ai_analyzer = ai_analyzer
        self.min_confidence = 0.7
        self.min_discrepancy = 0.05  # %5 fark
        
    async def scan_markets(self):
        """
        Tüm aktif piyasaları tara
        """
        markets = await self.client.get_active_markets(limit=50)
        
        for market in markets:
            # Piyasa için AI analizi yap
            ai_result = await self.ai_analyzer.analyze_news_impact({
                'name': market['title'],
                'keywords': self._extract_keywords(market['title']),
                'current_price': market.get('price', 0.5)
            })
            
            if ai_result['confidence'] < self.min_confidence:
                continue
            
            # AI tahmini ile piyasa fiyatını karşılaştır
            current_price = await self._get_market_price(market['id'])
            ai_predicted_price = ai_result['impact']
            
            discrepancy = abs(ai_predicted_price - current_price)
            
            if discrepancy > self.min_discrepancy:
                await self._execute_trade(
                    market_id=market['id'],
                    current_price=current_price,
                    ai_price=ai_predicted_price,
                    confidence=ai_result['confidence']
                )
    
    def _extract_keywords(self, title: str) -> list:
        """
        Piyasa başlığından anahtar kelimeler çıkar
        """
        # Basit kelime çıkarma
        words = title.lower().split()
        return [w for w in words if len(w) > 3]
    
    async def _get_market_price(self, market_id: str) -> float:
        """
        Piyasanın güncel fiyatını al
        """
        orderbook = await self.client.get_orderbook(market_id)
        if orderbook['bids'] and orderbook['asks']:
            return (orderbook['bids'][0]['price'] + orderbook['asks'][0]['price']) / 2
        return 0.5
    
    async def _execute_trade(self, market_id: str, current_price: float, 
                           ai_price: float, confidence: float):
        """
        AI tahminine göre trade yap
        """
        size = self.risk_manager.calculate_position_size(
            market_id,
            probability=abs(ai_price - current_price),
            confidence=confidence
        )
        
        if ai_price > current_price:
            # AI, fiyatın artacağını düşünüyor -> al
            side = 'buy'
            expected_profit = (ai_price - current_price) * size
        else:
            # AI, fiyatın düşeceğini düşünüyor -> sat
            side = 'sell'
            expected_profit = (current_price - ai_price) * size
        
        print(f"AI Trade: {market_id} - {side} - Size: {size} - Expected: ${expected_profit:.2f}")
        
        # Market order yerleştir (hızlı olmak için)
        await self.client.place_market_order(
            market_id=market_id,
            side=side,
            size=size
        )
    
    async def run(self):
        """
        Her 2 dakikada bir tara
        """
        while True:
            try:
                await self.scan_markets()
                await asyncio.sleep(120)  # 2 dakika
            except Exception as e:
                print(f"AI Arbitraj Hatası: {e}")
                await asyncio.sleep(300)