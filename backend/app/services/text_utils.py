"""Language-neutral text helpers shared by the parsers and the matcher."""
import re

_TR_FOLD = str.maketrans({
    "ç": "c", "ğ": "g", "ı": "i", "ö": "o", "ş": "s", "ü": "u",
    "Ç": "c", "Ğ": "g", "İ": "i", "I": "i", "Ö": "o", "Ş": "s", "Ü": "u",
    "â": "a", "î": "i", "û": "u",
    "’": "'", "‘": "'", "–": "-", "—": "-", "•": "-",
})

_TR_STOPWORDS = {
    "ve", "ile", "bir", "bu", "da", "de", "icin", "olarak", "olan", "gibi", "en", "az", "veya",
    "ya", "cok", "daha", "her", "ki", "mi", "ne", "o", "su", "ise", "kadar", "sahip", "konusunda",
    "olmak", "tercihen", "tercih", "bilgi", "bilgisi", "deneyim", "deneyimi", "iyi", "yil",
}
_EN_STOPWORDS = {
    "the", "and", "a", "an", "of", "to", "in", "for", "with", "on", "at", "by", "or", "is", "are",
    "be", "as", "we", "you", "our", "your", "will", "that", "this", "from", "have", "has", "it",
    "experience", "knowledge", "ability", "strong", "good", "work", "working", "years", "year",
}
STOPWORDS = _TR_STOPWORDS | _EN_STOPWORDS

# Characters that are unique to Turkish, plus very frequent Turkish function words.
_TR_CHARS = set("çğıöşüÇĞİÖŞÜ")
_TR_MARKERS = {"ve", "ile", "bir", "için", "olarak", "deneyim", "eğitim", "üniversitesi", "bilgisi", "projeler"}
_EN_MARKERS = {"the", "and", "with", "for", "experience", "education", "university", "skills", "projects"}


def fold(text: str) -> str:
    """Lowercase and map Turkish characters to ASCII so TR and EN spellings compare equal.

    Plain str.lower() would turn the English 'I' into 'i' but the Turkish 'İ' into 'i̇';
    translating first avoids both problems.
    """
    return text.translate(_TR_FOLD).lower()


def detect_language(text: str) -> str:
    """Return 'tr' or 'en' using a light heuristic (Turkish letters + common function words)."""
    words = re.findall(r"[^\W\d_]+", text.lower())
    if not words:
        return "en"
    tr_chars = sum(1 for ch in text if ch in _TR_CHARS)
    tr_hits = sum(1 for w in words if w in _TR_MARKERS)
    en_hits = sum(1 for w in words if w in _EN_MARKERS)
    tr_score = tr_hits * 2 + tr_chars / max(len(words), 1) * 40
    en_score = en_hits * 2
    return "tr" if tr_score > en_score else "en"


def tokenize(text: str) -> list[str]:
    folded = fold(text)
    tokens = re.findall(r"[a-z0-9][a-z0-9+#.]*[a-z0-9+#]|[a-z0-9]", folded)
    return [t for t in tokens if t not in STOPWORDS and len(t) > 1]


def split_lines(text: str) -> list[str]:
    lines = [ln.strip(" \t-*·▪●◦") for ln in text.replace("\r", "\n").split("\n")]
    return [ln for ln in lines if ln]
