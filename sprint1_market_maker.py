# strategies/sprint1_market_maker.py
"""
Sprint 1: Piyasa Yapıcılık Stratejisi
- Limit emirleriyle spread'den kazanç
- Düşük risk, istikrarlı getiri
"""
import asyncio
from typing import Dict, List, Optional
import numpy as np
from datetime import datetime


class MarketMakerStrategy:
    def __init__(self, client, risk_manager):
        self.client = client
        self.risk_manager = risk_manager
        self.active_orders = {}
        self.target_markets = []

    async def analyze_market(self, market_id: str) -> Dict:
        """
        Bir piyasayı analiz et ve uygun spread'i belirle
        """
        # Piyasa verilerini al
        orderbook = await self.client.get_orderbook(market_id)
        market_info = await self.client.get_market_info(market_id)

        # Mevcut spread'i hesapla
        best_bid = max(orderbook['bids'][0]['price'] if orderbook['bids'] else 0)
        best_ask = min(orderbook['asks'][0]['price'] if orderbook['asks'] else 1)
        current_spread = best_ask - best_bid

        # Piyasa derinliğini analiz et
        bid_volume = sum([o['size'] for o in orderbook['bids'][:5]])
        ask_volume = sum([o['size'] for o in orderbook['asks'][:5]])

        # Optimal spread'i hesapla (Kelly Criterion tabanlı)
        volatility = self._calculate_volatility(market_id)
        optimal_spread = self._kelly_optimal_spread(volatility, bid_volume, ask_volume)

        return {
            'market_id': market_id,
            'best_bid': best_bid,
            'best_ask': best_ask,
            'current_spread': current_spread,
            'optimal_spread': optimal_spread,
            'bid_volume': bid_volume,
            'ask_volume': ask_volume,
            'volatility': volatility
        }

    def _kelly_optimal_spread(self, volatility: float, bid_volume: float, ask_volume: float) -> float:
        """
        Kelly Kriteri'ne göre optimal spread'i hesapla
        """
        # Temel spread (volatilite arttıkça spread artar)
        base_spread = 0.01 + (volatility * 0.5)

        # Likidite faktörü (düşük likidite -> yüksek spread)
        liquidity_factor = 1 / (1 + min(bid_volume, ask_volume) / 1000)

        # Kelly optimal spread
        kelly_spread = base_spread * liquidity_factor

        # Spread'i makul aralıkta tut
        return min(max(kelly_spread, 0.005), 0.05)

    def _calculate_volatility(self, market_id: str) -> float:
        """
        1 saatlik fiyat volatilitesini hesapla
        """
        # Gerçek implementasyonda geçmiş fiyat verileri kullanılır
        return np.random.random() * 0.1

    async def place_two_way_orders(self, market_id: str, analysis: Dict):
        """
        Hem alış hem satış emri yerleştir
        """
        mid_price = (analysis['best_bid'] + analysis['best_ask']) / 2
        half_spread = analysis['optimal_spread'] / 2

        # Bid (alış) emri
        bid_price = mid_price - half_spread
        bid_size = self.risk_manager.calculate_position_size(
            market_id,
            side='buy',
            probability=bid_price
        )

        # Ask (satış) emri
        ask_price = mid_price + half_spread
        ask_size = self.risk_manager.calculate_position_size(
            market_id,
            side='sell',
            probability=ask_price
        )

        # Emirleri yerleştir
        bid_order = await self.client.place_limit_order(
            market_id=market_id,
            side='buy',
            price=bid_price,
            size=bid_size,
            post_only=True
        )

        ask_order = await self.client.place_limit_order(
            market_id=market_id,
            side='sell',
            price=ask_price,
            size=ask_size,
            post_only=True
        )

        self.active_orders[market_id] = {
            'bid': bid_order,
            'ask': ask_order,
            'timestamp': datetime.now()
        }

        return bid_order, ask_order

    async def run(self):
        """
        Ana döngü - her 5 saniyede bir çalışır
        """
        while True:
            try:
                # Aktif piyasaları al
                markets = await self.client.get_active_markets(limit=10)

                for market in markets:
                    # Piyasa analizi
                    analysis = await self.analyze_market(market['id'])

                    # Eğer mevcut spread optimal'den büyükse, emir yerleştir
                    if analysis['current_spread'] > analysis['optimal_spread']:
                        await self.place_two_way_orders(market['id'], analysis)

                    # Eski emirleri kontrol et ve iptal et
                    await self.cleanup_old_orders(market['id'])

                # Rate limiting - 5 saniye bekle
                await asyncio.sleep(5)

            except Exception as e:
                print(f"Hata (Sprint1): {e}")
                await asyncio.sleep(10)

    async def cleanup_old_orders(self, market_id: str):
        """
        1 dakikadan eski doldurulmamış emirleri iptal et
        """
        if market_id in self.active_orders:
            order_info = self.active_orders[market_id]
            age = (datetime.now() - order_info['timestamp']).seconds

            if age > 60:  # 1 dakika
                # Emirleri iptal et
                await self.client.cancel_order(order_info['bid']['id'])
                await self.client.cancel_order(order_info['ask']['id'])
                del self.active_orders[market_id]