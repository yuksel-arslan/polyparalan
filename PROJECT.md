# Polymarket Pro Trading Bot

> Modüler, AI destekli, 6-sprint Polymarket trading platformu.  
> **Stack:** Python 3.11 · Node.js 22+ · Tailwind CSS · Dark/Light Mode  
> **Versiyon:** 1.0.0 · Son güncelleme: 6 Mart 2026

---

## İçindekiler

1. [Proje Özeti](#proje-özeti)
2. [Mimari](#mimari)
3. [Mikroservisler](#mikroservisler)
4. [Sprint Planı](#sprint-planı)
5. [Risk Yönetimi](#risk-yönetimi)
6. [Ortam Değişkenleri](#ortam-değişkenleri)
7. [Kurulum & Çalıştırma](#kurulum--çalıştırma)
8. [Performans Hedefleri](#performans-hedefleri)
9. [Strateji Kombinasyonları](#strateji-kombinasyonları)
10. [Yasal Uyarı](#yasal-uyarı)

---

## Proje Özeti

Polymarket'teki 6 farklı kazanç stratejisini tek platformda toplayan, 7/24 çalışan otomasyon botu.

| Metrik | Hedef |
|---|---|
| Günlük getiri | Portföyün %0.5–2'si |
| Aylık net kazanç | %15–25 |
| Günlük max kayıp | %5 |
| Uptime | 7/24 |

---

## Mimari

```
polymarket_bot/
├── core/
│   ├── config.py           # API anahtarları, global ayarlar
│   ├── client.py           # Polymarket CLOB & Gamma API istemcisi
│   └── models.py           # Pydantic veri modelleri
├── strategies/
│   ├── sprint1_market_maker.py
│   ├── sprint2_correlation_arb.py
│   ├── sprint3_contrarian.py
│   ├── sprint4_ai_arbitrage.py
│   ├── sprint5_airdrop_farmer.py
│   └── sprint6_time_decay.py
├── utils/
│   ├── risk_manager.py     # Kelly Criterion, pozisyon limitleri
│   ├── logger.py           # Structured logging (JSON)
│   └── notifications.py    # Telegram + Discord
├── data/
│   ├── market_data.py      # Piyasa veri toplayıcı
│   └── ai_analyzer.py      # OpenAI GPT-4o entegrasyonu
├── docs/                   # Her modülün .md dosyası
├── tests/
├── .env.example
├── requirements.txt
└── main.py
```

**Teknoloji Seçimleri:**

- **Python 3.11** — asyncio, tip anotasyonları, performans iyileştirmeleri
- **Node.js 22+** — Dashboard & bildirim servisleri (LTS)
- **Tailwind CSS** — Dashboard UI, dark/light mod desteği
- **Redis** — Cache, rate limiting, pub/sub
- **Polygon RPC** — On-chain işlemler

---

## Mikroservisler

Her mikroservisin detaylı dokümantasyonu `docs/` klasöründe ayrı `.md` olarak bulunur.

---

### `core/client.py` — Polymarket API İstemcisi

**Sorumluluk:** Tüm Polymarket API iletişimini yönetir (CLOB + Gamma API).

**Bağımlılıklar:** `aiohttp`, `web3`, `python-dotenv`

**Temel Metotlar:**

| Metot | Açıklama |
|---|---|
| `get_markets()` | Aktif piyasaları listeler |
| `place_order(market_id, side, price, size)` | Limit emir gönderir |
| `cancel_order(order_id)` | Emri iptal eder |
| `get_order_book(market_id)` | Order book snapshot |
| `get_positions()` | Açık pozisyonlar |

**Notlar:**
- Tüm işlemler `async/await` ile asenkron
- Rate limit: 100 req/dk, otomatik backoff uygulanır
- Polygon mainnet & Mumbai testnet desteği

📄 Detay: [`docs/CLIENT.md`](docs/CLIENT.md)

---

### `core/models.py` — Veri Modelleri

**Sorumluluk:** Tüm veri yapılarını Pydantic ile tanımlar, tip güvenliği sağlar.

**Ana Modeller:**

```python
class Market(BaseModel):
    id: str
    question: str
    yes_price: float      # 0.0 – 1.0
    no_price: float
    volume_24h: float
    end_date: datetime

class Order(BaseModel):
    market_id: str
    side: Literal["BUY", "SELL"]
    outcome: Literal["YES", "NO"]
    price: float
    size: float
    status: OrderStatus

class Position(BaseModel):
    market_id: str
    outcome: str
    shares: float
    avg_price: float
    current_price: float
    pnl: float
```

📄 Detay: [`docs/MODELS.md`](docs/MODELS.md)

---

### `utils/risk_manager.py` — Risk Yönetimi

**Sorumluluk:** Kelly Criterion ile pozisyon büyüklüğü hesaplar, kayıp limitlerini uygular.

**Temel Parametreler:**

| Parametre | Değer |
|---|---|
| Max pozisyon (portföy) | %10 |
| Günlük kayıp limiti | %5 |
| Max kaldıraç | 2x |
| Stop-loss per işlem | %5–10 |
| Kelly katsayısı | 1/4 Kelly |

**Kelly Formülü:**

```python
def kelly_criterion(win_prob: float, win_loss_ratio: float) -> float:
    """
    f* = (p·b − q) / b
    1/4 Kelly uygulanır (daha muhafazakâr)
    """
    q = 1 - win_prob
    kelly = (win_prob * win_loss_ratio - q) / win_loss_ratio
    return max(0.0, min(kelly, 0.25))
```

📄 Detay: [`docs/RISK_MANAGER.md`](docs/RISK_MANAGER.md)

---

### `utils/notifications.py` — Bildirim Servisi

**Sorumluluk:** Telegram ve Discord üzerinden anlık bildirim gönderir.

**Desteklenen Kanallar:** Telegram Bot API, Discord Webhook

**Bildirim Tipleri:**

- `TRADE_OPENED` — Yeni pozisyon
- `TRADE_CLOSED` — Kapatılan pozisyon + PnL
- `RISK_ALERT` — Limit aşımı uyarısı
- `DAILY_SUMMARY` — Günlük performans özeti
- `ERROR` — Kritik hata bildirimi

**Örnek Mesaj:**
```
🤖 Yeni Trade Açıldı
Strateji: AI Arbitraj
Piyasa: BTC $100K 2024
Yön: AL | Büyüklük: $500
Beklenen Kar: $25 (5%)
Confidence: 85%
```

📄 Detay: [`docs/NOTIFICATIONS.md`](docs/NOTIFICATIONS.md)

---

### `data/market_data.py` — Piyasa Veri Toplayıcı

**Sorumluluk:** Polymarket piyasa verilerini toplar, normalizer ve Redis'e yazar.

**Veri Kaynakları:**
- Polymarket Gamma API (piyasa metadata)
- Polymarket CLOB API (order book, işlem geçmişi)
- CoinGecko / CryptoCompare (fiyat korelasyonu için)

**Güncelleme Frekansı:**

| Veri | Frekans |
|---|---|
| Order book | 5 saniye |
| Piyasa listesi | 1 dakika |
| Geçmiş işlemler | 15 dakika |
| Korelasyon matrisi | 1 saat |

📄 Detay: [`docs/MARKET_DATA.md`](docs/MARKET_DATA.md)

---

### `data/ai_analyzer.py` — AI Analiz Modülü

**Sorumluluk:** GPT-4o ile haber ve piyasa analizi yapar, ticaret sinyali üretir.

**Pipeline:**

```
Haber Akışı → Relevance Filter → GPT-4o Analizi → Olasılık Skoru → Sinyal Üretimi
```

**Desteklenen Haber Kaynakları:** Reuters, Associated Press, NewsAPI

**Çıktı Formatı:**

```python
class AISignal(BaseModel):
    market_id: str
    direction: Literal["BUY_YES", "BUY_NO", "SKIP"]
    confidence: float        # 0.0 – 1.0
    reasoning: str
    source_article: str
    latency_ms: int
```

**Hedef Performans:**
- Haber → sinyal gecikmesi: < 2 saniye
- Model doğruluk oranı: > %70

📄 Detay: [`docs/AI_ANALYZER.md`](docs/AI_ANALYZER.md)

---

## Sprint Planı

### Sprint 1 — Market Making (Hafta 1–2)

**Risk:** Düşük | **Getiri:** İstikrarlı %0.5–1/gün

Çift taraflı limit emirlerle spread'den kazanç.

**Özellikler:**
- Dinamik spread hesaplama (volatilite bazlı)
- 60 saniyelik emir timeout
- Kelly Criterion pozisyon büyüklüğü

**Başarı Kriterleri:**

| KPI | Hedef |
|---|---|
| Emir doldurulma oranı | > %60 |
| Günlük spread geliri | Portföyün %0.5–1'i |
| Max drawdown | < %2 |

📄 Detay: [`docs/SPRINT1_MARKET_MAKER.md`](docs/SPRINT1_MARKET_MAKER.md)

---

### Sprint 2 — Korelasyon Arbitrajı (Hafta 3–4)

**Risk:** Düşük | **Getiri:** %2–3 per işlem

Mantıksal olarak bağlantılı piyasalar arasındaki fiyat tutarsızlıklarını yakalar.

**Örnek:**
```
Trump 2028 kazanır: %35
Cumhuriyetçiler 2028 Başkanlığı: %32
→ %3 risksiz arbitraj
```

**Başarı Kriterleri:** Haftada 3–5 fırsat, > %80 başarı oranı

📄 Detay: [`docs/SPRINT2_CORRELATION_ARB.md`](docs/SPRINT2_CORRELATION_ARB.md)

---

### Sprint 3 — Contrarian (Hafta 5)

**Risk:** Orta | **Getiri:** %15–20 per işlem

Aşırı fiyatlanmış piyasalara tersine pozisyon.

**Sinyal Kaynakları:** Twitter hacmi, Google Trends, Reddit sentiment

**Stop-loss:** %5 per pozisyon

📄 Detay: [`docs/SPRINT3_CONTRARIAN.md`](docs/SPRINT3_CONTRARIAN.md)

---

### Sprint 4 — AI Destekli Arbitraj (Hafta 6–7)

**Risk:** Yüksek | **Getiri:** Değişken, yüksek potansiyel

Gerçek zamanlı haber analizi ile milisaniyelik execution.

**Hedef:** Aylık 50–100 işlem, < 2 sn tepki süresi

📄 Detay: [`docs/SPRINT4_AI_ARBITRAGE.md`](docs/SPRINT4_AI_ARBITRAGE.md)

---

### Sprint 5 — Airdrop Farming (Hafta 8)

**Risk:** Düşük (uzun vadeli) | **Getiri:** Tahmini $50k+ POLY airdrop

Çoklu cüzdan ile airdrop metriklerini optimize eder.

**Formül:**
```
Puan = (İşlem Hacmi × 0.4) + (Likidite × 0.3) + (Kârlılık × 0.2) + (Çeşitlilik × 0.1)
```

**Hedef:** 50+ aktif cüzdan, $1M+ toplam hacim

📄 Detay: [`docs/SPRINT5_AIRDROP_FARMER.md`](docs/SPRINT5_AIRDROP_FARMER.md)

---

### Sprint 6 — Time Decay (Hafta 9)

**Risk:** Düşük | **Getiri:** %30–50, 3–6 ay tutma süresi

Uzun vadeli piyasalardaki belirsizlik priminden kazanır.

**Model:**
```
Fiyat(t) = Gerçek Olasılık + (Belirsizlik × e^(−λt))
```

📄 Detay: [`docs/SPRINT6_TIME_DECAY.md`](docs/SPRINT6_TIME_DECAY.md)

---

## Risk Yönetimi

```
Maksimum Pozisyon:    Portföyün %10'u
Günlük Kayıp Limiti: Portföyün %5'i
Max Kaldıraç:        2x
Stop-Loss:           %5–10 per işlem
Kelly Katsayısı:     1/4 Kelly
```

---

## Ortam Değişkenleri

```bash
# .env — polymarket_bot

# Polymarket
PRIVATE_KEY=
POLYMARKET_API_KEY=
POLYGON_RPC=https://polygon-rpc.com

# AI
OPENAI_API_KEY=

# Haberler
NEWS_API_KEY=
REUTERS_API_KEY=

# Bildirimler
TELEGRAM_BOT_TOKEN=
TELEGRAM_CHAT_ID=
DISCORD_WEBHOOK=

# Cache
REDIS_URL=redis://localhost:6379
```

---

## Kurulum & Çalıştırma

```bash
# 1. Kurulum
git clone https://github.com/yourusername/polymarket-bot.git
cd polymarket-bot
python3.11 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env

# 2. Test
pytest tests/
python backtest.py --strategy all --period 90d

# 3. Paper trading (risksiz test)
python main.py --paper-mode

# 4. Canlı — tek strateji
python main.py --sprints 1,2

# 5. Canlı — tüm stratejiler
python main.py --all
```

---

## Performans Hedefleri

| Metrik | Hedef |
|---|---|
| Sharpe Ratio | > 2.0 |
| Max Drawdown | < %5 |
| Günlük PnL (avg) | +%0.75 |
| Aylık net kazanç | %15–25 |
| Win rate (genel) | > %65 |

---

## Strateji Kombinasyonları

| Profil | S1 | S2 | S3 | S4 | S5 | S6 |
|---|---|---|---|---|---|---|
| **Düşük Risk** | %60 | %30 | — | — | — | %10 |
| **Balanced** | %40 | %20 | — | %30 | %10 | — |
| **Agresif** | — | — | %30 | %50 | %20 | — |

---

## Yasal Uyarı

Bu proje **eğitim amaçlıdır**. Tahmin piyasaları yüksek risk içerir. Gerçek parayla kullanmadan önce backtest yapın, paper trading ile test edin ve küçük miktarlarla başlayın.

---

*MIT License · Hazırlayan: Trading Bot Ekibi · v1.0.0*
