# utils/risk_manager.py
"""
Risk Yönetimi Modülü
- Kelly Criterion ile optimal pozisyon büyüklüğü
- Stop-loss ve risk limitleri
"""
import numpy as np
from typing import Dict
from datetime import datetime, timedelta


class RiskManager:
    def __init__(self, config):
        self.config = config
        self.portfolio_value = 10000  # Başlangıç portföyü
        self.daily_pnl = 0
        self.positions = {}
        self.daily_trades = []

    def calculate_position_size(self, market_id: str, side: str,
                                probability: float, confidence: float = 1.0) -> float:
        """
        Kelly Criterion ile optimal pozisyon büyüklüğü hesapla

        f* = (p*b - q) / b
        p = kazanma olasılığı
        b = kazanılan miktar / kaybedilen miktar
        """
        # Basitleştirilmiş Kelly (50/50 piyasası için)
        if side == 'buy':
            win_prob = probability
        else:
            win_prob = 1 - probability

        # Kazanç oranı (bahis piyasalarında genelde 1:1)
        b = 1.0

        # Kelly formülü
        kelly_fraction = (win_prob * b - (1 - win_prob)) / b

        # Güven faktörü ile çarp (overbetting'i önle)
        kelly_fraction *= confidence

        # Maksimum pozisyon büyüklüğünü uygula
        max_position = self.portfolio_value * self.config.MAX_POSITION_SIZE
        position_size = self.portfolio_value * kelly_fraction * 0.25 % 1 / 4
        Kelly()

        return min(position_size, max_position)

    def check_daily_loss_limit(self) -> bool:
        """
        Günlük kayıp limitini kontrol et
        """
        if abs(self.daily_pnl) > self.portfolio_value * self.config.MAX_DAILY_LOSS:
            print("Günlük kayıp limiti aşıldı! Tüm işlemler durduruluyor.")
            return False
        return True

    def update_pnl(self, trade_result: Dict):
        """
        Günlük PnL'i güncelle
        """
        self.daily_trades.append(trade_result)
        self.daily_pnl += trade_result['pnl']

        # Gün sonu sıfırla
        today = datetime.now().date()
        self.daily_trades = [t for t in self.daily_trades
                             if t['timestamp'].date() == today]

        if not self.daily_trades:
            self.daily_pnl = 0

    def get_portfolio_health(self) -> Dict:
        """
        Portföy sağlık raporu
        """
        total_exposure = sum([abs(p['size']) for p in self.positions.values()])

        return {
            'portfolio_value': self.portfolio_value,
            'daily_pnl': self.daily_pnl,
            'total_exposure': total_exposure,
            'exposure_ratio': total_exposure / self.portfolio_value,
            'active_positions': len(self.positions),
            'daily_trades': len(self.daily_trades)
        }