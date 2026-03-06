# main.py
"""
Ana orchestrator - tüm sprintleri yönetir
"""
import asyncio
import logging
from datetime import datetime
from typing import List

# Core imports
from core.config import Config
from core.client import PolymarketClient

# Strategy imports
from strategies.sprint1_market_maker import MarketMakerStrategy
from strategies.sprint2_correlation_arb import CorrelationArbitrageStrategy
from strategies.sprint3_contrarian import ContrarianStrategy
from strategies.sprint4_ai_arbitrage import AIArbitrageStrategy
from strategies.sprint5_airdrop_farmer import AirdropFarmerStrategy
from strategies.sprint6_time_decay import TimeDecayStrategy

# Utils
from utils.risk_manager import RiskManager
from utils.logger import setup_logger
from data.ai_analyzer import AIAnalyzer


class PolymarketBot:
    def __init__(self, config: Config):
        self.config = config
        self.logger = setup_logger()

        # Core components
        self.client = PolymarketClient(config)
        self.risk_manager = RiskManager(config)
        self.ai_analyzer = AIAnalyzer(config.OPENAI_API_KEY)

        # Strategies
        self.strategies = []
        self._initialize_strategies()

        # Performance tracking
        self.performance_metrics = {
            'total_trades': 0,
            'winning_trades': 0,
            'total_pnl': 0,
            'start_time': datetime.now()
        }

    def _initialize_strategies(self):
        """Sprintleri yapılandırmaya göre başlat"""
        if self.config.ENABLE_SPRINT1:
            self.strategies.append(
                MarketMakerStrategy(self.client, self.risk_manager)
            )
            self.logger.info("Sprint 1 (Market Maker) aktif")

        if self.config.ENABLE_SPRINT2:
            self.strategies.append(
                CorrelationArbitrageStrategy(self.client, self.risk_manager)
            )
            self.logger.info("Sprint 2 (Correlation Arbitrage) aktif")

        if self.config.ENABLE_SPRINT3:
            self.strategies.append(
                ContrarianStrategy(self.client, self.risk_manager)
            )
            self.logger.info("Sprint 3 (Contrarian) aktif")

        if self.config.ENABLE_SPRINT4:
            self.strategies.append(
                AIArbitrageStrategy(self.client, self.risk_manager, self.ai_analyzer)
            )
            self.logger.info("Sprint 4 (AI Arbitrage) aktif")

        if self.config.ENABLE_SPRINT5:
            self.strategies.append(
                AirdropFarmerStrategy(self.client, self.risk_manager)
            )
            self.logger.info("Sprint 5 (Airdrop Farmer) aktif")

        if self.config.ENABLE_SPRINT6:
            self.strategies.append(
                TimeDecayStrategy(self.client, self.risk_manager)
            )
            self.logger.info("Sprint 6 (Time Decay) aktif")

    async def run_strategy_safely(self, strategy, strategy_name: str):
        """
        Bir stratejiyi hata yönetimi ile çalıştır
        """
        try:
            self.logger.info(f"{strategy_name} başlatılıyor...")
            await strategy.run()
        except Exception as e:
            self.logger.error(f"{strategy_name} hatası: {e}")
            await asyncio.sleep(60)  # 1 dakika bekle ve devam et

    async def monitor_performance(self):
        """
        Performans monitörü - her 5 dakikada bir rapor ver
        """
        while True:
            await asyncio.sleep(300)  # 5 dakika

            health = self.risk_manager.get_portfolio_health()
            runtime = datetime.now() - self.performance_metrics['start_time']

            win_rate = (self.performance_metrics['winning_trades'] /
                        self.performance_metrics['total_trades'] * 100
                        if self.performance_metrics['total_trades'] > 0 else 0)

            log_message = f"""
            ===== PERFORMANS RAPORU =====
            Çalışma Süresi: {runtime}
            Portföy Değeri: ${health['portfolio_value']:.2f}
            Günlük PnL: ${health['daily_pnl']:.2f}
            Toplam Trade: {self.performance_metrics['total_trades']}
            Win Rate: %{win_rate:.1f}
            Toplam PnL: ${self.performance_metrics['total_pnl']:.2f}
            Risk Maruziyeti: %{health['exposure_ratio'] * 100:.1f}
            ==============================
            """

            self.logger.info(log_message)

            # Günlük kayıp limiti kontrolü
            if not self.risk_manager.check_daily_loss_limit():
                self.logger.warning("Günlük kayıp limiti aşıldı! Durduruluyor...")
                break

    async def run(self):
        """
        Ana döngü - tüm aktif stratejileri çalıştır
        """
        self.logger.info("Polymarket Bot başlatılıyor...")

        # Her strateji için ayrı bir task oluştur
        tasks = []
        for strategy in self.strategies:
            task = asyncio.create_task(
                self.run_strategy_safely(strategy, strategy.__class__.__name__)
            )
            tasks.append(task)

        # Performans monitörü task'i
        monitor_task = asyncio.create_task(self.monitor_performance())
        tasks.append(monitor_task)

        # Tüm task'leri bekle
        await asyncio.gather(*tasks)


# requirements.txt
"""
aiohttp==3.9.1
web3==6.15.1
numpy==1.24.3
pandas==2.1.4
python-dotenv==1.0.0
openai==1.6.1
asyncio==3.4.3
logging==0.4.9.6
schedule==1.2.0
"""

# .env (Örnek)
"""
PRIVATE_KEY=your_private_key_here
POLYMARKET_API_KEY=your_api_key_here
OPENAI_API_KEY=your_openai_key_here
POLYGON_RPC=https://polygon-rpc.com
"""

if __name__ == "__main__":
    # Konfigürasyonu yükle
    config = Config()

    # Bot'u başlat
    bot = PolymarketBot(config)

    # Asyncio döngüsünü çalıştır
    asyncio.run(bot.run())