"""
Every text the interface shows, in European Portuguese.

The pages read their words from here, never from string literals of their own,
so a change of wording, or a second language later, touches this file only.
"""

NAV = {
    "home": "Início",
    "players": "Jogadores",
    "matches": "Jogos",
    "coach": "Treinador",
    "profile": "Perfil",
}

TAGLINE = "Percebe como jogas, com quem jogas melhor e o que treinar a seguir."
COMING_SOON = "Brevemente"

# AI Act, art. 50: shown wherever a person can talk to the agent.
AI_NOTICE = (
    "Estás a falar com um assistente de inteligência artificial. "
    "As análises que ele faz baseiam-se nos dados dos jogos e podem conter erros."
)

PLACEHOLDERS = {
    "players": "Aqui vais ver o perfil de cada jogador e como evolui ao longo do tempo.",
    "matches": "Aqui vais ver os jogos gravados, ponto a ponto.",
    "coach": "Aqui vais poder perguntar ao treinador virtual sobre o teu jogo e o da tua dupla.",
    "profile": "Aqui vais ver o teu nome e o teu nível.",
}
