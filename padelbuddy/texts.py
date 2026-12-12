"""
Every text the interface shows, in European Portuguese.

The pages read their words from here, never from string literals of their own,
so a change of wording, or a second language later, touches this file only.
"""

NAV = {
    "home": "Início",
    "tasks": "Tarefas",
    "expenses": "Despesas",
    "shopping": "Compras",
    "calendar": "Calendário",
    "assistant": "Assistente",
    "worker": "Área da empregada",
    "profile": "Perfil",
}

TAGLINE = "Tudo o que a tua casa partilhada precisa, num só lugar."
COMING_SOON = "Brevemente"

# AI Act, art. 50: shown wherever a person can talk to the agent.
AI_NOTICE = (
    "Estás a falar com um assistente de inteligência artificial. "
    "As ações que ele propõe só são guardadas depois de as confirmares."
)

PLACEHOLDERS = {
    "tasks": "Aqui vais ver as tarefas da casa, quem as faz e quando.",
    "expenses": "Aqui vais registar despesas partilhadas e ver quem deve a quem.",
    "shopping": "Aqui fica a lista de compras partilhada da casa.",
    "calendar": "Aqui ficam os eventos da casa e quem vai a cada um.",
    "assistant": "Aqui vais poder gerir a casa a conversar com o assistente.",
    "worker": "Aqui a empregada vê só as suas tarefas e pode deixar notas.",
    "profile": "Aqui vais ver o teu nome e o teu papel na casa.",
}
