"""Text analysis shared by indexing and querying: accent folding, tokenizing, stop words and a light stemmer.

The same pipeline runs on documents and on queries, so a stem only has to be *consistent*, not linguistically right.
The stemmer is a deliberately small suffix stripper for English and Spanish (plurals, gender, -ing/-ed, -ción, -mente,
-ation…), not Porter or Snowball: it conflates the forms that matter in technical documentation without pulling in a
dependency.
"""
import functools
import re
import unicodedata

STOP_WORDS = frozenset("""
a about above after again all also an and any are as at be been before being below between both but by can could did
do does doing done down during each either every few for from had has have having he her here hers him his how i if
in into is it its itself just me more most my no nor not of off on once only or other our ours out over own same she
should so some such than that the their theirs them then there these they this those through to too under until up
us very was we were what when where which while who whom why will with would you your yours
al algo algun alguna algunas alguno algunos ante antes aqui asi aun cada como con contra cual cuales cuando de del
desde donde durante e el ella ellas ello ellos en entre era eran es esa esas ese eso esos esta estaba estan estar
estas este esto estos fue fueron ha han hasta hay la las le les lo los mas me mi mis mucho muy ni no nos nosotros o
otra otras otro otros para pero poco por porque que quien se ser si sin sobre son su sus tambien te tiene tienen
todo todos tu tus u un una unas uno unos y ya
""".split())

# Longest suffix first; each maps to its replacement. Applied once, after plural stripping, keeping a stem of 3+.
_SUFFIXES = sorted([
    ("ization", "iz"), ("isation", "iz"), ("ational", "at"), ("ation", "at"), ("ition", "it"), ("acion", "ac"),
    ("icion", "ic"), ("amiento", ""), ("imiento", ""), ("mente", ""), ("ments", ""), ("ment", ""), ("ness", ""),
    ("ingly", ""), ("edly", ""), ("ing", ""), ("ied", "y"), ("ed", ""), ("ly", ""), ("idad", ""), ("ancia", ""),
    ("encia", ""), ("ando", ""), ("iendo", ""), ("ado", ""), ("ada", ""), ("ido", ""), ("ida", ""),
], key=lambda pair: -len(pair[0]))
# These need 4+ letters left, so that "string", "need", "pedido" and "rápida" are not cut to "str", "ne", "ped", "rap".
_NEED_FOUR = {"ing", "ed", "ado", "ada", "ido", "ida", "ando", "iendo"}

_WORD = re.compile(r"[^\W_]+")
_CAMEL = re.compile(r"[A-Z]+(?=[A-Z][a-z])|[A-Z]?[a-z]+|[A-Z]+|\d+")
_URL = re.compile(r"\]\([^)]*\)|https?://\S+")


def fold(text):
    """Lower-case and strip accents (``Decisión`` -> ``decision``, ``año`` -> ``ano``)."""
    decomposed = unicodedata.normalize("NFKD", text)
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch)).lower()


def words(text):
    """Split text into lower-case, accent-free words, also splitting camelCase and snake_case identifiers.

    ``ClientRepository`` -> ``client repository``; ``pain.001`` -> ``pain 1`` (leading zeros dropped so ``ADR-0002``
    and ``ADR 2`` meet). Link targets and bare URLs are ignored.
    """
    out = []
    for match in _WORD.finditer(_URL.sub(" ", text)):
        raw = match.group()
        if not raw.isascii():
            raw = "".join(ch for ch in unicodedata.normalize("NFKD", raw) if not unicodedata.combining(ch))
        for part in _CAMEL.findall(raw) or [raw]:
            part = part.lower()
            if part.isdigit():
                part = part.lstrip("0") or "0"
            out.append(part)
    return out


@functools.lru_cache(maxsize=100_000)
def stem(word):
    """Reduce an English or Spanish word to a stem shared by its common inflections.

    ``transfers``/``transfer``, ``decisiones``/``decision``, ``validated``/``validation``/``validate``,
    ``cuentas``/``cuenta``, ``transferencias``/``transfer``.
    """
    if len(word) <= 3 or not word.isalpha():
        return word
    if word.endswith("ies") and len(word) > 4:
        word = word[:-3] + "y"
    elif word.endswith("sses"):
        word = word[:-2]
    elif word.endswith(("xes", "ches", "shes", "zes")):
        word = word[:-2]
    elif word.endswith("s") and not word.endswith(("ss", "us", "is")):
        word = word[:-1]
    for suffix, replacement in _SUFFIXES:
        if word.endswith(suffix):
            base = word[: -len(suffix)]
            if len(base) >= (4 if suffix in _NEED_FOUR else 3):
                word = base + replacement
            break
    if len(word) > 4 and word[-1] in "aeo":
        word = word[:-1]
    return word


def terms(text):
    """The searchable terms of a text: words without stop words, stemmed, in order (so phrases can be matched)."""
    return [stem(w) for w in words(text) if w not in STOP_WORDS]


def contains_sequence(haystack, needle):
    """True when ``needle`` appears in ``haystack`` as consecutive items."""
    n = len(needle)
    if n == 0 or n > len(haystack):
        return False
    first = needle[0]
    return any(haystack[i] == first and haystack[i:i + n] == needle for i in range(len(haystack) - n + 1))


def quoted_phrases(query):
    """Phrases the user put in double quotes: ``"money as bigdecimal" rounding`` -> ``['money as bigdecimal']``."""
    found = (straight or curly for straight, curly in re.findall(r'"([^"]+)"|“([^”]+)”', query))
    return [phrase for phrase in found if phrase.strip()]
