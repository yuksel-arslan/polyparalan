# core/config.py
import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()


@dataclass
class Config:
    POLYGON_RPC: str = os.getenv("POLYGON_RPC", "https://polygon-rpc.com")
    PRIVATE_KEY: str = os.getenv("PRIVATE_KEY", "")
    API_KEY: str = os.getenv("POLYMARKET_API_KEY", "")

    # Risk Parametreleri
    MAX_POSITION_SIZE: float = 0.1  # Maksimum pozisyon büyüklüğü (portföyün %10'u)
    MAX_DAILY_LOSS: float = 0.05  # Günlük maksimum kayıp (%5)
    MIN_SPREAD: float = 0.02  # Minimum spread (%2)

    # Sprint Spesifik
    ENABLE_SPRINT1: bool = True
    ENABLE_SPRINT2: bool = True
    ENABLE_SPRINT3: bool = False
    ENABLE_SPRINT4: bool = False
    ENABLE_SPRINT5: bool = True
    ENABLE_SPRINT6: bool = False