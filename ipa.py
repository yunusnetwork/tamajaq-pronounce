"""
ipa.py - written pronunciation for Tamajaq words in Prasse's spelling: a 'say it like' respelling for readers + IPA, per dialect
==============================================================================================================================
pron(form, dia, kind)  ->  {"r": respelling (syllables, stressed syllable in CAPITALS), "i": IPA, "e": emphatic word?, "n": [rule ids that applied]}
pron_phrase(text, dia) ->  the same for a whole sentence (word by word; sandhi between words in Tayərt)
ipa(form, dia, kind)   ->  the IPA string only (older callers)

Sources
  Prasse, Dictionnaire touareg-français, Introduction pp. XI-XXII: the 7 vowels a e i o u ă ə, emphatics = dotted letters (and every word with ɣ x q is emphatic),
      nb > mb, final geminates shortened, Tayərt: t ṭ d ḍ before i or y are palatalised (written ty dy ḍy only when not predictable), W: final əy/əw -> i/u
      before a consonant or pause, final e/o -> ăy/ăw (also before a feminine -t), final -ayt/-awt -> -ăyt/-ăwt (both dialects), accent on the
      penultimate (nouns; antepenultimate when the word ends in a, e, o) and the antepenultimate (verbs), accent marks of the intensive perfect (â ê î ô û, acute).
  Kossmann, A Grammar of Ayer Tuareg (2011) ch. 2: palatalised t = č, d = ǧ (Ayer: ti- = či; Iwellemmeden ši-), pharyngealised vowel allophones
      (i ɪˤ, u ʊˤ, ə ɜˤ, ă ɐˤ, e ɛˤ, o ɔˤ, a ɑˤ), accented plain vowels are lengthened, unaccented word-final a is ă, default accent on the antepenultimate.
  Checked against the New Testaments: Tayərt writes ti- as ci- (17 of 17 attested words), d + i/y as dj (emədji), exceptions tedist, di, din stay;
      Tawəlləmmət writes final e/o as ay/aw (17 of 18 attested words).
Not modelled (no reliable rule): Tayərt syncope of ə, loss of h, sandhi assimilations such as ɣ+t > qq, accents of the intensive imperfect.
Letter values and the key shown to readers are in pron_tables.json (shared with pron.js).
"""
import os as _os
import json
import re
import unicodedata

with open(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "pron_tables.json"), encoding="utf-8") as _f:
    T = json.load(_f)
CONS = T["cons"]
VOWELS = T["vowels"]
ALIAS = T["vowel_alias"]
UVULAR = set(T["uvular"])
PALATALISE = T["palatalise"]
NO_PAL_D = set(T["no_palatal_d"])
DOT, ACUTE, CIRC, BREVE, CARON, DOTABOVE, DIAER = "̣", "́", "̂", "̆", "̌", "̇", "̈"
CARON_MAP = {"s": "š", "z": "ž", "c": "č", "g": "ǧ"}
PALATAL_SRC = set("tdsz")          # (emphatic ṭ ḍ ṣ ẓ are the same letters with the emphatic flag)


class Seg:
    __slots__ = ("kind", "ch", "emph", "stress", "ipa_force", "resp_force", "ord", "wb")

    def __init__(self, kind, ch, emph=False, stress=False):
        self.kind, self.ch, self.emph, self.stress = kind, ch, emph, stress
        self.ipa_force = self.resp_force = None
        self.ord = -1
        self.wb = False                                             # a word boundary (sandhi group joined with '_') comes just before this sound


def split_letters(s):
    s = unicodedata.normalize("NFD", unicodedata.normalize("NFC", s))
    out = []
    for ch in s:
        if unicodedata.category(ch) == "Mn" and out:
            out[-1] += ch
        else:
            out.append(ch)
    return out


def to_segs(word):
    """Prasse spelling -> list of Seg; '-' keeps nothing (a clitic boundary is not a sound)."""
    w = re.sub(r"\(([^)]*)\)", r"\1", word)                     # (ăṭ)ṭăw: the bracketed sound is pronounced
    w = re.sub(r"^\d+\)", "", w).strip(" -[]{}+:?!.,;'‘’\"«»")
    w = w.replace("’", "").replace("'", "")
    segs = []
    wb = False
    for g in split_letters(w):
        if g[0] == "_":                                             # '_' = word boundary inside a sandhi group (pron_phrase)
            wb = True
            continue
        n0 = len(segs)
        base, marks = g[0], set(g[1:])
        low = base.lower()
        if low in ALIAS:
            low = ALIAS[low]
        if low == "a" and (BREVE in marks or DIAER in marks or CARON in marks):
            low = "ă"
        if low in VOWELS:
            segs.append(Seg("V", low, stress=bool(marks & {ACUTE, CIRC})))
        elif low in CONS or low == "ɣ":
            emph = DOT in marks
            if CARON in marks and low in CARON_MAP:
                low = CARON_MAP[low]
            if DOTABOVE in marks and low == "g":
                low = "ɣ"
            segs.append(Seg("C", low, emph=emph))
        elif low.isalpha():
            segs.append(Seg("C", low))                              # unknown letter: kept as it is
        if wb and len(segs) > n0:
            segs[n0].wb = True
            wb = False
    return segs


def palatalise(seg):
    seg.ch = PALATALISE[seg.ch]


def apply_rules(segs, dia, form_key):
    notes = []
    # nb > mb
    for k in range(len(segs) - 1):
        if segs[k].kind == "C" and segs[k].ch == "n" and segs[k + 1].kind == "C" and segs[k + 1].ch == "b":
            segs[k].ch = "m"
            notes.append("nb")
    # Tayərt: t d (s z) before i or y are palatalised; ty dy ḍy: the y is absorbed
    if dia == "Y":
        out = []
        k = 0
        while k < len(segs):
            s = segs[k]
            nxt = segs[k + 1] if k + 1 < len(segs) else None
            trig = False
            if s.kind == "C" and (s.ch in PAL_BEFORE_VOWEL | PAL_BEFORE_Y or s.ch == "n") and nxt is not None:
                if s.ch in PAL_BEFORE_VOWEL and nxt.kind == "V" and nxt.ch == "i" and not (s.ch == "d" and form_key in NO_PAL_D):
                    palatalise(s)
                    notes.append("pal")
                    trig = nxt.wb
                elif s.ch in ("s", "z") and nxt.kind == "V" and nxt.ch == "i" and nxt.wb:
                    palatalise(s)                                   # across a word boundary: das in = daši… (Kossmann 2.1.3)
                    notes.append("pal")
                    trig = True
                elif s.ch in PAL_BEFORE_VOWEL and nxt.kind == "C" and nxt.ch == s.ch and k + 2 < len(segs) and segs[k + 2].kind == "V" and segs[k + 2].ch == "i":
                    palatalise(s)                                   # geminate before i: both parts (the second one gets it in its own turn)
                    notes.append("pal")
                elif (s.ch != "n" or nxt.wb) and nxt.kind == "C" and nxt.ch == "y" and k + 2 < len(segs) and segs[k + 2].kind == "V":
                    palatalise(s)
                    notes.append("pal")
                    trig = nxt.wb
                    k += 1                                          # the y is absorbed (ty, dy, ḍy; s + y, z + y across a hyphen; n + y between words = ny)
            out.append(s)
            if trig:
                spread(out)
                notes.append("sandhi")
            k += 1
        segs = out
    # final geminate shortened
    if len(segs) >= 2 and segs[-1].kind == "C" and segs[-2].kind == "C" and segs[-1].ch == segs[-2].ch and segs[-1].emph == segs[-2].emph:
        segs.pop()
        notes.append("gem")
    # final -ayt / -awt > -ăyt / -ăwt (both dialects)
    if len(segs) >= 3 and segs[-1].kind == "C" and segs[-1].ch == "t" and segs[-2].kind == "C" and segs[-2].ch in ("y", "w") and segs[-3].kind == "V" and segs[-3].ch == "a":
        segs[-3].ch = "ă"
        notes.append("ayt")
    if dia == "W":
        res = []
        k = 0
        while k < len(segs):
            s = segs[k]
            # əy, əw before a consonant or a pause -> i, u (not before a vowel, not əyy / əww)
            if s.kind == "V" and s.ch == "ə" and k + 1 < len(segs) and segs[k + 1].kind == "C" and segs[k + 1].ch in ("y", "w"):
                glide = segs[k + 1].ch
                after = segs[k + 2] if k + 2 < len(segs) else None
                if after is None or (after.kind == "C" and after.ch != glide):
                    ns = Seg("V", "i" if glide == "y" else "u", stress=s.stress)
                    res.append(ns)
                    notes.append("vocW")
                    k += 2
                    continue
            res.append(s)
            k += 1
        segs = res
        # final e, o -> ăy, ăw (also before the feminine -t)
        if segs:
            j = len(segs) - 1
            if segs[j].kind == "C" and segs[j].ch == "t" and j >= 1 and segs[j - 1].kind == "V" and segs[0].kind == "C" and segs[0].ch == "t":   # feminine t-…-t only (ăket, -net keep e)
                j -= 1
            if segs[j].kind == "V" and segs[j].ch in ("e", "o") and not (j == 0):
                glide = "y" if segs[j].ch == "e" else "w"
                segs[j].ch = "ă"
                segs.insert(j + 1, Seg("C", glide))
                notes.append("dipW")
    return segs, notes


ALVEOLAR = {"t", "d", "s", "z", "n"}
VOICED = {"š": "ž", "č": "ǧ"}
DEVOICED = {"ž": "š", "ǧ": "č"}


def spread(out):
    """Kossmann 2.1.3: a palatalisation made between words spreads back to the alveolars before it, even over a ə
    (as d yoṣa = ažǧoṣă, as tət yəsla = aščəčəslă); a consonant right before takes the voice of the next one (2.1.4)."""
    j, right = len(out) - 2, out[-1]
    while j >= 0:
        c = out[j]
        if c.kind == "V" and c.ch == "ə" and j >= 1 and out[j - 1].kind == "C" and out[j - 1].ch in ALVEOLAR:
            j -= 1
            c, right = out[j], None
        elif not (c.kind == "C" and c.ch in ALVEOLAR):
            break
        new = PALATALISE[c.ch]
        if right is not None and right.ch in ("ǧ", "ž"):
            new = VOICED.get(new, new)
        elif right is not None and right.ch in ("č", "š"):
            new = DEVOICED.get(new, new)
        c.ch = new
        right = c
        j -= 1


PAL_BEFORE_VOWEL = {"t", "d"}       # i: written palatalisation is š ž for s z (Prasse writes them), so only t and d are rewritten before i
PAL_BEFORE_Y = {"t", "d", "s", "z"}


def is_emphatic(segs):
    cons = [s for s in segs if s.kind == "C"]
    for s in cons:
        if s.emph:
            return True
    for idx, s in enumerate(segs):
        if s.kind == "C" and s.ch in UVULAR:
            # the -ɣ of the 1st and 2nd person of verbs (…ăɣ, …eɣ) has no emphatic effect (Prasse p. XVII)
            if s.ch == "ɣ" and idx == len(segs) - 1 and idx >= 2 and segs[idx - 1].kind == "V" and segs[idx - 1].ch in ("ă", "e"):
                continue
            return True
    return False


def syllabify(segs):
    """-> list of (start, end) index ranges, one per syllable. (C)V(C)(C): a consonant run between two vowels is split after its first consonant
    (a geminate is split in the middle), a single consonant goes with the following vowel."""
    nuc = [k for k, s in enumerate(segs) if s.kind == "V"]
    if not nuc:
        return [(0, len(segs))]
    cuts = []
    for a, b in zip(nuc, nuc[1:]):
        run = b - a - 1
        if run == 0:
            cuts.append(b)
        elif run == 1:
            cuts.append(a + 1)
        else:
            cuts.append(b - 1)
    bounds = [0] + cuts + [len(segs)]
    return [(bounds[i], bounds[i + 1]) for i in range(len(bounds) - 1)]


def stress_syllable(n_syl, kind, last_vowel):
    if kind == "noun":
        if n_syl < 2:
            return None
        return max(0, n_syl - 3) if last_vowel in ("a", "e", "o") else max(0, n_syl - 2)
    if kind == "verb":
        return max(0, n_syl - 3)
    return None


def cons_ipa(s):
    base = CONS[s.ch][0] if s.ch in CONS else s.ch
    if s.ch == "h" and s.emph:
        return "ħ"
    return base + ("ˤ" if s.emph else "")


def cons_resp(s):
    base = CONS[s.ch][1] if s.ch in CONS else s.ch
    if s.emph:
        if len(base) == 1 and base != "j":
            return unicodedata.normalize("NFC", base + DOT)
        return base
    return base


def vowel_ipa(s, word_emph, stressed):
    row = VOWELS[s.ch]
    v = row[2] if word_emph else row[0]
    if stressed and s.ch in "aeiou":
        v += "ː"
    return v


def render(segs, word_emph, stress_idx):
    sylls = syllabify(segs)
    ipa_parts, resp_parts = [], []
    for si, (a, b) in enumerate(sylls):
        stressed = (stress_idx == si) and len(sylls) > 1
        ip, rs = "", ""
        j = a
        while j < b:
            s = segs[j]
            if s.kind == "V":
                ip += vowel_ipa(s, word_emph, stressed or s.stress)
                rv = VOWELS[s.ch][1]
                # a glide after the vowel: ai, ow
                nxt = segs[j + 1] if j + 1 < b else None
                if nxt is not None and nxt.kind == "C" and nxt.ch == "y" and s.ch == "a" and (j + 2 >= b or segs[j + 2].kind != "V"):
                    rv, nxt_skip = "ai", True
                elif nxt is not None and nxt.kind == "C" and nxt.ch == "w" and s.ch == "a" and (j + 2 >= b or segs[j + 2].kind != "V"):
                    rv, nxt_skip = "ow", True
                else:
                    nxt_skip = False
                rs += rv
                if nxt_skip:
                    ip += cons_ipa(nxt)
                    j += 1
            else:
                ip += cons_ipa(s)
                rs += cons_resp(s)
            j += 1
        if stressed or any(segs[k].stress for k in range(a, b)):
            rs = rs.upper()
            ip = "ˈ" + ip
        ipa_parts.append(ip)
        resp_parts.append(rs)
    ipa_s = ".".join(ipa_parts).replace(".ˈ", "ˈ")
    return "-".join(resp_parts), ipa_s


def number_consonants(segs):
    k = 0
    for s in segs:
        if s.kind == "C":
            s.ord = k
            k += 1


def pal_map(form):
    """Tayərt: which consonants (by position among the consonants) of this form are softened t / d: [(position, 't' | 'd')]"""
    form_key = re.sub(r"^\d+\)", "", form).strip().lower()
    segs = to_segs(form)
    number_consonants(segs)
    segs, _ = apply_rules(segs, "Y", form_key)
    return [(s.ord, "t" if s.ch == "č" else "d") for s in segs if s.kind == "C" and s.ch in ("č", "ǧ")]


def pron(form, dia, kind=None, like=None):
    """Prasse form -> {"r", "i", "e", "n"}; dia 'Y' (Tayərt) or 'W' (Tawəlləmmət).
    like: the singular of a plural: in Tayərt a softened t / d of the singular stays softened in the plural (idi = idji, plural iḍan = idjan;
    Prasse p. XIV: the softened consonants also appear by analogy where i or y is no longer next to them)."""
    form_key = re.sub(r"^\d+\)", "", form).strip().lower()
    segs = to_segs(form)
    if not any(s.kind == "V" or s.kind == "C" for s in segs):
        return {"r": "", "i": "", "e": False, "n": []}
    number_consonants(segs)
    if dia == "Y" and like:
        for o, letter in pal_map(like):
            for s in segs:
                if s.kind == "C" and s.ord == o and s.ch == letter:
                    palatalise(s)
    segs, notes = apply_rules(segs, dia, form_key)
    if dia == "Y" and like and any(s.ch in ("č", "ǧ") for s in segs if s.kind == "C") and "pal" not in notes:
        notes.append("pal")
    nuc = [s for s in segs if s.kind == "V"]
    explicit = [i for i, (a, b) in enumerate(syllabify(segs)) if any(segs[k].stress for k in range(a, b))]
    st = None
    last_letter = None
    base = re.sub(r"^\d+\)", "", form).strip(" -")
    gl = [g for g in split_letters(base) if g[0].isalpha()]
    if gl:
        last_letter = gl[-1][0].lower()
    if not explicit and kind in ("noun", "verb") and nuc:
        st = stress_syllable(len(nuc), kind, last_letter)
    # an unaccented final a is ă (Kossmann 2.2.1)
    if segs and segs[-1].kind == "V" and segs[-1].ch == "a" and not segs[-1].stress and (len(nuc) > 1) and not (st is not None and st == len(nuc) - 1):
        segs[-1].ch = "ă"
        notes.append("finA")
    emph = is_emphatic(segs)
    if emph:
        notes.append("emph")
    r, i = render(segs, emph, st)
    return {"r": r, "i": i, "e": emph, "n": sorted(set(notes))}


def ipa(form, dia, kind=None):
    return pron(form, dia, kind)["i"]


def kind_of(pos):
    pos = pos or ""
    if pos.startswith("cj.") or re.match(r"^(caus|pass|réfl|réc)", pos):
        return "verb"
    if re.match(r"^(m|f)([.:]|$)|^m:f|^nv", pos):
        return "noun"
    return None


def _nfd(x):
    return unicodedata.normalize("NFD", x)


SANDHI_Y = re.compile(r"^y[aăəeiouâêîôû]", re.I)
SANDHI_SPREAD = re.compile(r"^[tdszn]̣?(ə[tdszn]̣?)?_?y[aăəeiouâêîôû]", re.I)
SANDHI_END = re.compile(r"[tdszn]̣?$", re.I)
SANDHI_END_I = re.compile(r"[tdsz]̣?$", re.I)


def merge_sandhi(tokens, dia):
    """Tayərt (Kossmann 2.1.3, Prasse p. XIV): words that melt together, joined with '_' (a word boundary the rules can see):
    a final t d s z + a word starting y- (ad yəktəb = aǧəktəb), a short word ending n + y- (in yəlkəm = iɲəlkəm); a short word ending t d s z + a word starting i-
    (das in = daši…); a word ending in an alveolar before a group whose first sound becomes palatal (as d yoṣa = ažǧoṣă)."""
    if dia != "Y":
        return tokens
    out = []
    for tk in tokens:
        prev = out[-1] if out else ""
        pc = _nfd(re.sub(r"[.,;:!?\"»)]+$", "", prev))
        t = _nfd(tk)
        ok = bool(out) and not re.search(r"[.,;:!?]$", prev) and not re.match(r"^[¿¡«\"'(\[]", tk)
        letters = len([c for c in pc.split("_")[-1] if c.isalpha()])      # the last word of a group
        if ok and ((SANDHI_Y.match(t) and SANDHI_END_I.search(pc)) or (SANDHI_Y.match(t) and letters <= 3 and pc[-1:].lower() == "n")
                   or (letters <= 3 and t[:1].lower() == "i" and SANDHI_END_I.search(pc))):
            out[-1] = prev + "_" + tk
        else:
            out.append(tk)
    k = len(out) - 1                                                # second pass: the spread reaches back into the word before a group
    while k >= 1:
        prev, t = out[k - 1], _nfd(out[k])
        pc = _nfd(re.sub(r"[.,;:!?\"»)]+$", "", prev))
        short = len([c for c in pc.split("_")[-1] if c.isalpha()]) <= 3
        if "_" in t and SANDHI_SPREAD.match(t) and (SANDHI_END_I.search(pc) or (short and pc[-1:].lower() == "n")) and not re.search(r"[.,;:!?]$", prev):
            out[k - 1:k + 1] = [prev + "_" + out[k]]
        k -= 1
    return out


def pron_phrase(text, dia):
    """A sentence: respelling and IPA word by word (no accent marks except those Prasse prints), words joined by spaces; punctuation kept."""
    toks = merge_sandhi(re.findall(r"\S+", text or ""), dia)
    rs, ips, emph, notes, said = [], [], False, set(), []
    for tk in toks:
        core = re.sub(r"^[^\ẁ-ͯ]+|[^\ẁ-ͯ]+$", "", tk)
        lead = tk[:len(tk) - len(tk.lstrip("¿¡«\"'(["))] if tk else ""
        trail = re.search(r"[.,;:!?»\")\]]+$", tk)
        trail = trail.group(0) if trail else ""
        if not core or not re.search(r"[^\W\d_]", core):
            rs.append(tk)
            ips.append(tk)
            continue
        if re.search(r"\d", core):
            rs.append(tk)
            ips.append(tk)
            continue
        p = pron(core, dia, None)
        rs.append(lead + p["r"] + trail)
        ips.append(lead + p["i"] + trail)
        emph = emph or p["e"]
        notes.update(p["n"])
        if "sandhi" in p["n"]:
            said.append([core.replace("_", " "), p["r"]])
    return {"r": " ".join(rs), "i": " ".join(ips), "e": emph, "n": sorted(notes), "s": said}



def vectors(n=20000, seed=7):
    """Random Tamajaq-like words and phrases -> tests/vectors.json for tests/parity.mjs (pron.js must agree exactly)."""
    import random
    r = random.Random(seed)
    cons = list("bdḍfgɣhklmnqrsṣštṭwxyzẓžŋ") + ["ty", "dy", "tty", "ṃ", "ṇ", "ḷ", "ḳ"]
    vows = list("aăâeəiouêîôû")
    def w():
        s = "" if r.random() < .4 else r.choice(vows)
        for _ in range(r.randint(1, 5)):
            c = r.choice(cons)
            s += c + (c if r.random() < .15 else "") + (r.choice(vows) if r.random() < .7 else "")
        return s
    out = []
    for i in range(n):
        d = r.choice("YW")
        if r.random() < .25:
            txt = " ".join(w() for _ in range(r.randint(2, 5))) + r.choice(["", " ?", "."])
            p = pron_phrase(txt, d)
            out.append({"p": txt, "d": d, "r": p["r"], "i": p["i"], "e": p["e"], "n": p["n"]})
        else:
            f, k = w(), r.choice([None, "noun", "verb"])
            p = pron(f, d, k)
            out.append({"f": f, "d": d, "k": k, "r": p["r"], "i": p["i"], "e": p["e"], "n": p["n"]})
    path = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "tests", "vectors.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False)
    print(len(out), "vectors written")


if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1:] == ["vectors"]:
        vectors()
        sys.exit()
    tests = [("akătab", "Y", "noun"), ("abăray", "Y", "noun"), ("agoru", "Y", "noun"), ("ăkala", "Y", "noun"), ("tegătemt", "Y", "noun"),
             ("ălməd", "Y", "verb"), ("ănṣu", "Y", "verb"), ("səkkərəs", "Y", "verb"), ("tidət", "Y", None), ("tidət", "W", None), ("edag", "W", "noun"),
             ("ənbəɣ", "Y", "verb"), ("əgməy", "W", "verb"), ("əgməy", "Y", "verb"), ("azăngo", "W", "noun"), ("azăngo", "Y", "noun"), ("imtyak", "Y", "verb"), ("tamažəqq", "Y", None),
             ("ăẓẓăru", "Y", "noun"), ("əɣrəs", "Y", "verb"), ("tazdăyt", "Y", None), ("ədəmi", "Y", "noun"), ("emədi", "Y", "noun"), ("emədi", "W", "noun"), ("tedist", "Y", "noun"),
             ("yabdâg", "Y", None), ("əṇăyăɣ", "Y", None), ("ăyăw", "Y", None), ("tazăngot", "W", None), ("tazăngot", "Y", None)]
    for w, d, k in tests:
        p = pron(w, d, k)
        print(f"{w:12} {d} {k or '':5} {p['r']:22} [{p['i']}] {'EMPH' if p['e'] else ''} {','.join(p['n'])}")
    for s, d in (("a t yəlməd", "Y"), ("wər d yəlmed", "Y"), ("a das in yəlkəm", "Y"), ("as d yoṣa", "Y"), ("as tət yəsla", "Y"), ("as tət yəsla", "W"), ("ad yəktəb", "Y"), ("ad yəktəb", "W"), ("ma təgăm d aɣora ?", "Y"), ("tidət ɣur-əs", "Y")):
        print(s, d, pron_phrase(s, d))
