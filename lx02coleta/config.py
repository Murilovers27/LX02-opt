"""Configuração central: colunas da LX02, classes de estoque e tema visual.

Altere aqui para adaptar a novos layouts de exportação sem mexer no resto do código.
"""

APP_NAME = "LX02 Coleta"
APP_VERSION = "0.1.0"
MAX_SEARCH_ROWS = 20

# Campo interno -> cabeçalho da exportação LX02 (pt-BR).
LX02_COLUMNS = {
    "material": "Material",
    "centro": "Centro",
    "deposito": "Depósito",
    "tipo_estoque": "Tipo de estoque",
    "lote": "Lote",
    "estoque_especial": "Estoque especial",
    "num_especial": "Nº estoque especial",
    "descricao": "Texto breve de material",
    "tipo_deposito": "Tipo de depósito",
    "posicao": "Posição no depósito",
    "disponivel": "Estoque disponível",
    "um": "UM básica",
    "data_entrada": "Data da entrada de mercadorias",
}

# Colunas obrigatórias para o app funcionar.
REQUIRED_FIELDS = ("material", "centro", "deposito", "posicao", "disponivel")

# Código SAP de estoque especial -> classe exibida.
# Vazio = estoque livre. E = ordem de venda (OV). Q = projeto (PEP).
SPECIAL_STOCK_CLASSES = {
    "": "LIVRE",
    "E": "OV",
    "Q": "PROJETO",
    "K": "CONSIGNAÇÃO",
    "O": "TERCEIRO",
    "W": "CONSIG. CLIENTE",
}
CLASS_FILTER_OPTIONS = ("Todas", "LIVRE", "OV", "PROJETO")

# Tema visual: vermelho, branco e azul (padrão corporativo).
THEME = {
    "primary": "#FF000F",       # vermelho (ações principais, destaques)
    "primary_dark": "#CC000C",
    "blue": "#004C97",          # azul (navegação, ações secundárias)
    "blue_dark": "#00376E",
    "blue_soft": "#E6EEF7",
    "bg": "#F3F5F8",            # fundo da aplicação
    "card": "#FFFFFF",
    "row": "#F7F9FB",           # linhas dentro dos cards
    "border": "#E1E5EB",
    "grey": "#EDEDED",
    "text": "#1A1F29",
    "muted": "#6B7280",
    "white": "#FFFFFF",
    "font": "Segoe UI",
    # classe -> (fundo, texto) da etiqueta
    "class_colors": {
        "LIVRE": ("#E7F6EC", "#1E7B3A"),
        "OV": ("#FFF1E0", "#B45309"),
        "PROJETO": ("#E6EEF7", "#004C97"),
    },
}
