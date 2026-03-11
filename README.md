# Melhores Preços do TakeTakeIA — Bot Telegram

Bot que monitora preços de produtos em múltiplos e-commerces (Zoom.com.br + Mercado Livre) e envia alertas no canal Telegram sempre que um preço cair.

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
| `TELEGRAM_CHANNEL` | Username ou ID do canal (ex: `@MelhoresPrecosTakeTakeIA`) |
| `CHECK_INTERVAL_MINUTES` | Intervalo entre ciclos (padrão: 30) |
| `DB_PATH` | Caminho do banco SQLite (padrão: `data/prices.db`) |

### 3. Configurar o canal Telegram

1. Crie o bot via `@BotFather` e copie o token
2. Crie o canal **Melhores Preços do TakeTakeIA**
3. Adicione o bot como **administrador** do canal com permissão de postar mensagens

### 4. Editar lista de produtos

Edite `products.py` para adicionar os produtos que deseja monitorar:

```python
PRODUCTS = [
    {
        "name": "Nome do produto",
        "search_term": "termo de busca",
        "max_price": 999.00,  # opcional
    },
]
```

### 5. Rodar o bot

```bash
python main.py
```

## Estrutura do projeto

```
melhoresprecos-take/
├── bot/
│   ├── telegram_sender.py   # envio de alertas
│   ├── zoom_scraper.py      # busca no Zoom.com.br
│   ├── ml_scraper.py        # busca no Mercado Livre
│   ├── price_engine.py      # detecção de quedas
│   └── scheduler.py         # agendamento dos ciclos
├── db/
│   └── database.py          # SQLite: histórico e deduplicação
├── data/                    # banco de dados (gitignored)
├── config.py                # configurações centralizadas
├── products.py              # lista de produtos monitorados
├── main.py                  # entrypoint
└── requirements.txt
```

## Como funciona

1. A cada `CHECK_INTERVAL_MINUTES`, o bot busca os produtos nas APIs
2. Compara com o histórico salvo no SQLite
3. Se o preço caiu E o alerta ainda não foi enviado → dispara no canal
4. Tenta enviar com foto; se falhar, envia texto puro
5. Ordem de busca embaralhada a cada ciclo (anti-bloqueio)
