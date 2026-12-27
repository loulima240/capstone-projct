"""
A name for each player, so the pages and the coach are easier to follow. The games data has only codes
(P01 to P80): these names were invented with AI and drawn at random, once, except three that we chose:
Lourenço Lima (P01), Afonso Fernandes (P52) and Miguel Cardoso (P80). They are written here so that a
player always keeps the same one, and they say nothing about the player, not even man or woman.

The code is still what identifies a player in the data, the goals and the saved results.
"""
import unicodedata

NAMES = {
    "P01": "Lourenço Lima", "P02": "Sara Faria", "P03": "Edgar Rego", "P04": "Lídia Campos",
    "P05": "Rui Prata", "P06": "Óscar Gomes", "P07": "Marco Pires", "P08": "Duarte Sales",
    "P09": "Rodrigo Cunha", "P10": "Jorge Matos", "P11": "Mateus Dias", "P12": "Fábio Serra",
    "P13": "Leonor Teles", "P14": "Catarina Pinto", "P15": "Vera Vaz", "P16": "Salvador Bastos",
    "P17": "Íris Amaral", "P18": "Clara Leal", "P19": "Bianca Reis", "P20": "Guilherme Melo",
    "P21": "Tânia Brito", "P22": "Mónica Castro", "P23": "Cecília Moura", "P24": "Camila Paiva",
    "P25": "Hugo Cruz", "P26": "Lucas Lopes", "P27": "Bruno Freire", "P28": "Jaime Morais",
    "P29": "Sérgio Barros", "P30": "Inês Farinha", "P31": "Paula Couto", "P32": "Raquel Torres",
    "P33": "Rafael Lobo", "P34": "Ivo Abreu", "P35": "Tiago Ramos", "P36": "Filipe Pacheco",
    "P37": "Telmo Seixas", "P38": "Vasco Neves", "P39": "César Maia", "P40": "Sílvia Nobre",
    "P41": "Alice Neves", "P42": "Eva Lobo", "P43": "Leonel Bastos", "P44": "Nuno Matos",
    "P45": "Artur Pires", "P46": "Marta Gomes", "P47": "Júlia Vaz", "P48": "Diana Sales",
    "P49": "Martim Couto", "P50": "Helena Teles", "P51": "Henrique Reis", "P52": "Afonso Fernandes",
    "P53": "Carla Prata", "P54": "Dinis Cruz", "P55": "Álvaro Castro", "P56": "Teresa Rego",
    "P57": "Alexandra Ramos", "P58": "Samuel Torres", "P59": "Daniel Pacheco", "P60": "Tomé Melo",
    "P61": "Olívia Maia", "P62": "Renato Leal", "P63": "Noémia Paiva", "P64": "Lara Amaral",
    "P65": "Carolina Pinto", "P66": "Beatriz Morais", "P67": "Joana Lopes", "P68": "Rita Brito",
    "P69": "Luísa Barros", "P70": "Núria Faria", "P71": "Madalena Campos", "P72": "Gabriela Nobre",
    "P73": "Xavier Viana", "P74": "Élio Serra", "P75": "Mafalda Dias", "P76": "Simão Abreu",
    "P77": "Valter Farinha", "P78": "Débora Cunha", "P79": "Matilde Moura", "P80": "Miguel Cardoso",
}


def name(player):
    """The name to show. A new player, saved by name from a photo, is already a name."""
    return NAMES.get(player, player)


def simple(text):
    """Small letters without accents: 'Inês' and 'ines' are the same."""
    letters = unicodedata.normalize("NFD", text.strip().lower())
    return "".join(letter for letter in letters if not unicodedata.combining(letter))


def code(text):
    """The code of a player given by code or by full name. Any other text comes back as it was."""
    for player, full_name in NAMES.items():
        if simple(text) in (simple(player), simple(full_name)):
            return player
    return text
