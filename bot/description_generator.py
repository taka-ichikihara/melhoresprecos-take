import logging

from db import database as db

logger = logging.getLogger(__name__)

CATEGORY_RULES = [
    # Periféricos específicos primeiro (evitar falsos positivos com ps5/rx)
    {
        "keywords": ["dualsense", "dualshock", "controle ps", "controle xbox", "joystick", "gamepad"],
        "description": "Controle sem fio com feedback háptico e gatilhos adaptáveis para máxima imersão.",
    },
    {
        "keywords": ["headset", "fone gamer", "headphone gamer", "hyperx", "razer kraken", "logitech g pro"],
        "description": "Headset gamer com áudio surround e microfone para comunicação clara nas partidas.",
    },
    # GPUs — "radeon rx" em vez de "rx " para evitar "hyperx"
    {
        "keywords": ["rtx", "gtx", "radeon rx", "radeon", "geforce", "placa de video", "placa de vídeo", "gpu"],
        "description": "Placa de vídeo para jogos e criação de conteúdo com alto desempenho gráfico.",
    },
    {
        "keywords": ["ps5", "playstation 5", "xbox series", "nintendo switch"],
        "description": "Console de última geração para jogos em alta resolução e experiências imersivas.",
    },
    {
        "keywords": ["jogo", "game", "spider-man", "spider man", "fifa", "call of duty", "god of war", "horizon", "zelda"],
        "description": "Jogo imperdível com gráficos incríveis e horas de entretenimento garantido.",
    },
    {
        "keywords": ["ssd", "nvme", "m.2", "hd ", "hdd", "pendrive"],
        "description": "Armazenamento rápido e confiável para acelerar seu sistema e guardar seus dados.",
    },
    {
        "keywords": ["headset", "fone", "headphone", "hyperx", "razer kraken", "logitech g"],
        "description": "Headset gamer com áudio surround e microfone para comunicação clara nas partidas.",
    },
    {
        "keywords": ["notebook", "laptop", "ultrabook"],
        "description": "Notebook potente para trabalho, estudos e entretenimento em qualquer lugar.",
    },
    {
        "keywords": ["iphone", "samsung galaxy", "smartphone", "celular"],
        "description": "Smartphone moderno com câmera de alta resolução e bateria de longa duração.",
    },
    {
        "keywords": ["monitor", "tela 4k", "tela 144hz"],
        "description": "Monitor com imagem nítida e tempo de resposta rápido para jogos e trabalho.",
    },
    {
        "keywords": ["teclado", "mousepad"],
        "description": "Periférico gamer de alta precisão para melhorar sua performance.",
    },
    {
        "keywords": ["mouse gamer", "mouse sem fio"],
        "description": "Mouse de alta precisão com sensor óptico avançado para jogos competitivos.",
    },
    {
        "keywords": ["cadeira gamer", "cadeira ergon"],
        "description": "Cadeira ergonômica para longas sessões de jogo ou trabalho com máximo conforto.",
    },
]

GENERIC_DESCRIPTION = "Produto em oferta com excelente custo-benefício. Aproveite enquanto dura!"


def generate_description(product_name: str) -> str:
    cached = db.get_product_description(product_name)
    if cached:
        return cached

    name_lower = product_name.lower()
    description = GENERIC_DESCRIPTION

    for rule in CATEGORY_RULES:
        if any(kw in name_lower for kw in rule["keywords"]):
            description = rule["description"]
            break

    db.save_product_description(product_name, description)
    logger.debug(f"[Description] Gerada para '{product_name[:40]}': {description[:50]}...")
    return description
