"""Preprocessing teks Indonesia untuk eksperimen HOTELINS."""

import re
import unicodedata
from functools import lru_cache


def normalize_text(text):
    return " ".join(unicodedata.normalize("NFKC", text).split())


def baseline_text(text):
    return re.sub(r"https?://\S+|www\.\S+", " url ", normalize_text(text).casefold())


@lru_cache(maxsize=1)
def _resources():
    from Sastrawi.Stemmer.StemmerFactory import StemmerFactory
    from Sastrawi.StopWordRemover.StopWordRemoverFactory import StopWordRemoverFactory

    negations = {"tidak", "bukan", "belum", "jangan", "kurang", "gak", "nggak"}
    return StemmerFactory().create_stemmer(), set(
        StopWordRemoverFactory().get_stop_words()
    ) - negations


@lru_cache(maxsize=50000)
def _stem(word):
    return _resources()[0].stem(word)


def ablation_text(text):
    _, stopwords = _resources()
    return " ".join(
        _stem(w) for w in re.findall(r"\w+", baseline_text(text)) if w not in stopwords
    )
