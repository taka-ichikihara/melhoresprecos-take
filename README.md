# Melhores Preços do TakeTakeIA — Bot Telegram + WhatsApp

Bot que monitora preços de eletrônicos em múltiplas lojas brasileiras e envia alertas no Telegram e WhatsApp sempre que um preço cair.

## Lojas monitoradas

| Loja | Produtos |
|------|----------|
| **Mercado Livre** | Amplo catálogo, múltiplos vendedores |
| **KaBuM!** | Hardware, games, periféricos, eletrônicos |
| **Americanas / Shoptime / Submarino** | Via Zoom.com.br — agregador de preços |
| **Magazine Luiza** | Via Zoom.com.br |
| **Ponto Frio / Casas Bahia** | Via Zoom.com.br |
| **Amazon Brasil** | Via Zoom.com.br |
| **Fast Shop** | Via Zoom.com.br |

> O bot busca simultaneamente em todas essas lojas a cada ciclo. Quando o preço cai em qualquer uma delas, o alerta é disparado com o link direto para o produto.

## Canais de alerta

- **Telegram** — canal com foto, preço, desconto e botão "Ver oferta"
- **WhatsApp** — grupo com foto, preço e link direto (via Evolution API)

## Requisitos

- Python 3.11+
- pip

## Setup

### 1. Instalar dependências

```bash
pip install -r requirements.txt
```

### 2. Configurar variáveis de ambiente

```bash
cp .env.example .env
```

Editar `.env` com:

| Variável | Descrição |
|----------|-----------|
| `TELEGRAM_TOKEN` | Token do bot (obter via @BotFather) |
| `TELEGRAM_CHANNEL` | Username ou ID do canal/chat |
| `CHECK_INTERVAL_MINUTES` | Intervalo entre ciclos (padrão: 30) |
| `WHATSAPP_ENABLED` | Ativar envio WhatsApp (`true`/`false`) |
| `EVOLUTION_BASE_URL` | URL da Evolution API |
| `EVOLUTION_API_KEY` | API Key da Evolution API |
| `EVOLUTION_INSTANCE` | Nome da instância WhatsApp |
| `WHATSAPP_GROUP_JID` | JID do grupo WhatsApp |

### 3. Rodar o bot

```bash
python main.py
```

## Como funciona

1. A cada `CHECK_INTERVAL_MINUTES` (padrão: 30 min), busca os produtos em todas as lojas
2. Compara com o histórico salvo no SQLite
3. Se o preço caiu → dispara alerta no Telegram e WhatsApp simultaneamente
4. A cada 12h, descobre automaticamente novos produtos de eletrônicos para monitorar
5. Ordem de busca embaralhada a cada ciclo (anti-bloqueio)

## Estrutura do projeto

```
melhoresprecos-take/
├── bot/
│   ├── telegram_sender.py      # alertas Telegram
│   ├── whatsapp_sender.py      # alertas WhatsApp (Evolution API)
│   ├── zoom_scraper.py         # Zoom.com.br (agrega: Americanas, ML, Magalu, etc.)
│   ├── ml_scraper.py           # Mercado Livre
│   ├── kabum_scraper.py        # KaBuM!
│   ├── description_generator.py # descrições automáticas por categoria
│   ├── product_discovery.py    # descoberta automática de produtos
│   ├── price_engine.py         # detecção de quedas de preço
│   └── scheduler.py            # agendamento dos ciclos
├── db/
│   └── database.py             # SQLite: histórico, deduplicação, produtos
├── data/                       # banco de dados (gitignored)
├── config.py                   # configurações centralizadas
├── products.py                 # lista seed de produtos
├── main.py                     # entrypoint
└── requirements.txt
```
