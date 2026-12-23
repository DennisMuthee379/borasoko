"""Question matching (English + Kiswahili).
Strong hits score 3, weak hints score 1. Close scores trigger a clarifying
question instead of a wrong guess."""
import difflib
import re

from content import (CLARIFY_RESPONSE, DEFAULT_RESPONSE, SW_ANSWERS, SW_CLARIFY, SW_DEFAULT,
                     SW_HINTS, SW_TITLES, TOPICS)

BY_ID = {t["id"]: t for t in TOPICS}
MENU_IDS = [t["id"] for t in TOPICS if t.get("menu")]
_VOCAB = {}
for _t in TOPICS:
    if _t.get("smalltalk"):
        continue
    for _kw in _t["strong"] + _t["weak"]:
        if " " not in _kw:
            _VOCAB.setdefault(_kw, _t["id"])
_VOCAB_WORDS = list(_VOCAB)


def _words(text):
    return re.sub(r"[^a-z0-9\s]", " ", text.lower()).split()


def detect_lang(text):
    return "sw" if set(_words(text)) & SW_HINTS else "en"


def _title(t, lang):
    return SW_TITLES.get(t["id"], t["title"]) if lang == "sw" else t["title"]


def _answer(t, lang):
    return SW_ANSWERS.get(t["id"], t["answer"]) if lang == "sw" else t["answer"]


def related(ids, lang="en"):
    return [{"id": i, "title": _title(BY_ID[i], lang)} for i in ids if i in BY_ID]


def _reply(topic, lang):
    return {"id": topic["id"], "title": _title(topic, lang), "answer": _answer(topic, lang),
            "action": topic.get("action"), "link": topic.get("link"),
            "related": related(topic["related"], lang)}


def _score(topic, words, joined):
    wset = set(words)
    s = 0
    for kw in topic["strong"]:
        if " " in kw:
            if f" {kw} " in joined:
                s += 3 + kw.count(" ")
        elif kw in wset:
            s += 3
    for kw in topic["weak"]:
        if kw in wset:
            s += 1
    return s


def _none(text, lang):
    return {"id": None, "title": None, "answer": text, "action": None, "link": None,
            "related": related(MENU_IDS, lang)}


def get_reply(message, lang="en"):
    lang = "sw" if lang == "sw" else "en"
    default = SW_DEFAULT if lang == "sw" else DEFAULT_RESPONSE
    words = _words(message)
    if not words:
        return _none(default, lang)
    joined = " " + " ".join(words) + " "

    scored = sorted(((_score(t, words, joined), t) for t in TOPICS if not t.get("smalltalk")),
                    key=lambda x: -x[0])
    top, topic = scored[0]
    if top == 0:
        for w in words:                      # typo tolerance
            if len(w) >= 4:
                m = difflib.get_close_matches(w, _VOCAB_WORDS, n=1, cutoff=0.8)
                if m:
                    return _reply(BY_ID[_VOCAB[m[0]]], lang)
        small = sorted(((_score(t, words, joined), t) for t in TOPICS if t.get("smalltalk")),
                       key=lambda x: -x[0])
        if small[0][0] > 0:
            return _reply(small[0][1], lang)
        return _none(default, lang)

    close = [t for s, t in scored[:3] if s > 0 and top - s <= 1]
    if len(close) > 1 and top <= 3:
        out = _none(SW_CLARIFY if lang == "sw" else CLARIFY_RESPONSE, lang)
        out["related"] = related([t["id"] for t in close], lang)
        return out
    return _reply(topic, lang)


def topics_payload():
    """Everything the page needs, in both languages, loaded once."""
    return {
        "menu": MENU_IDS,
        "topics": [{"id": t["id"], "title": t["title"], "title_sw": SW_TITLES.get(t["id"], t["title"]),
                    "answer": t["answer"], "answer_sw": SW_ANSWERS.get(t["id"], t["answer"]),
                    "action": t.get("action"), "link": t.get("link"), "related": t["related"]}
                   for t in TOPICS if not t.get("smalltalk")],
    }
