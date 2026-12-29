"""
A name for each player, so that the pages and the coach are easier to follow. The games data only has
codes (P01 to P80). We made up these names with AI and gave them out at random, once, except for three
that we chose, Lourenço Lima (P01), Afonso Lince (P52) and Miguel Cardoso (P80). They are written here so
that a player always has the same name. The data doesn't say who is a man or a woman. We used 72 men's
names and 8 women's names, and gave the women's names to players who often meet, so that most of their
matches are mixed, with one woman in each pair.

The data, the goals and the saved results still use the code to identify a player.
"""
import unicodedata

NAMES = {
    "P01": "Lourenço Lima", "P02": "Dário Faria", "P03": "Edgar Rego", "P04": "Lídia Campos",
    "P05": "Rui Prata", "P06": "Óscar Gomes", "P07": "Marco Pires", "P08": "Duarte Sales",
    "P09": "Rodrigo Cunha", "P10": "Jorge Matos", "P11": "Mateus Dias", "P12": "Fábio Serra",
    "P13": "Cristiano Teles", "P14": "Abel Pinto", "P15": "Luís Vaz", "P16": "Salvador Bastos",
    "P17": "Leandro Amaral", "P18": "Virgílio Leal", "P19": "Raimundo Reis", "P20": "Guilherme Melo",
    "P21": "Tânia Brito", "P22": "Isaac Castro", "P23": "Gonçalo Moura", "P24": "Hélder Paiva",
    "P25": "Hugo Cruz", "P26": "Lucas Lopes", "P27": "Bruno Freire", "P28": "Jaime Morais",
    "P29": "Sérgio Barros", "P30": "Tomás Farinha", "P31": "Adriano Couto", "P32": "Raquel Torres",
    "P33": "Rafael Lobo", "P34": "Ivo Abreu", "P35": "Tiago Ramos", "P36": "Filipe Pacheco",
    "P37": "Telmo Seixas", "P38": "Vasco Neves", "P39": "César Maia", "P40": "Frederico Nobre",
    "P41": "Ruben Neves", "P42": "Roberto Lobo", "P43": "Leonel Bastos", "P44": "Nuno Matos",
    "P45": "Artur Pires", "P46": "Sandro Gomes", "P47": "André Vaz", "P48": "Paulo Sales",
    "P49": "Martim Couto", "P50": "Raul Teles", "P51": "Henrique Reis", "P52": "Afonso Lince",
    "P53": "Nelson Prata", "P54": "Dinis Cruz", "P55": "Álvaro Castro", "P56": "Vítor Rego",
    "P57": "António Ramos", "P58": "Samuel Torres", "P59": "Daniel Pacheco", "P60": "Tomé Melo",
    "P61": "Baltazar Maia", "P62": "Catarina Leal", "P63": "Ângelo Paiva", "P64": "Lara Amaral",
    "P65": "Diogo Pinto", "P66": "David Morais", "P67": "Joaquim Lopes", "P68": "Bernardo Brito",
    "P69": "Ricardo Barros", "P70": "José Faria", "P71": "Madalena Campos", "P72": "Marcelo Nobre",
    "P73": "Xavier Viana", "P74": "Élio Serra", "P75": "Joel Dias", "P76": "Mafalda Abreu",
    "P77": "Valter Farinha", "P78": "Emanuel Cunha", "P79": "Matilde Moura", "P80": "Miguel Cardoso",
}


def name(player):
    """Returns the name to show. A new player, saved by name from a photo, already has a name."""
    return NAMES.get(player, player)


def simple(text):
    """Returns the text in small letters without accents, so 'Inês' and 'ines' are the same."""
    letters = unicodedata.normalize("NFD", text.strip().lower())
    return "".join(letter for letter in letters if not unicodedata.combining(letter))


def code(text):
    """Returns the code of a player, from the code or the full name. Any other text is returned as it
    is."""
    for player, full_name in NAMES.items():
        if simple(text) in (simple(player), simple(full_name)):
            return player
    return text
