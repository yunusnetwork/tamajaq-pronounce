# tamajaq-pronounce

Rule-based pronunciation for Tamajaq (Tuareg of Niger) written in Prasse's spelling: a **"say it like" respelling** for readers and **IPA**, separately for the two Niger dialects, **Tayərt** (`Y`, Aïr) and **Tawəlləmmət** (`W`, Azawagh). JavaScript and Python implementations that produce byte-identical output.

```js
globalThis.PRON_TABLES = require("./pron_tables.json");
const PRON = require("./pron.js");
PRON.pron("təməẓẓuk", "Y", "noun");
// { r: "tə-MƏẒ-ẓook", i: "tɜˤˈmɜˤzˤ.zˤʊˤk", e: true, n: ["emph"] }
PRON.phrase("ad yəktəb", "Y").r;   // "ah-jək-təb": Tayərt sandhi, the words melt together
```

```python
from ipa import pron, pron_phrase
pron("tidət", "Y")["r"]    # palatalised: "chee-dət"
pron("tidət", "W")["r"]    # "tee-dət"
```

`r` = respelling, stressed syllable in capitals. `i` = IPA. `e` = the word is emphatic (pharyngealised). `n` = ids of the rules that fired, so a UI can explain why a word is not said as written.

## What it models

From Prasse's introduction (pp. XI-XXII) and Kossmann, *A Grammar of Ayer Tuareg* (2011), ch. 2, checked against the spelling of two New Testament translations:

* 7 vowels `a e i o u ă ə`; unstressed word-final `a` is `ă`; accented vowels Prasse prints (`â ê î ô û`, acute).
* Emphasis: dotted consonants, and every word with `ɣ x q`, pharyngealise the whole word: vowels shift (`i ɪˤ`, `u ʊˤ`, `ə ɜˤ` ...).
* Tayərt palatalisation: `t d` before `i`/`y` become `č ǧ` (with the dictionary's exceptions `tedist`, `di`, `din`).
* Tayərt sandhi between words (Kossmann 2.1.3): `ad yəktəb` is said `aǧəktəb`, `as tət yəsla` is `aščəčəslă`, with spreading back over `ə` and voice assimilation.
* Tawəlləmmət: final `əy`/`əw` become `i`/`u`, final `e`/`o` become `ăy`/`ăw` (also before a feminine `-t`).
* Both: `nb` becomes `mb`, final geminates shorten, `-ayt`/`-awt` become `-ăyt`/`-ăwt`.
* Stress for nouns (penult, antepenult after a final vowel) and verbs (antepenult), syllabified.

Not modelled, because no reliable rule exists: Tayərt syncope of `ə`, loss of `h`, accents of the intensive imperfect.

## Tests

```bash
python ipa.py vectors      # 20,000 random words and sentences, both dialects
node tests/parity.mjs      # pron.js must match ipa.py exactly (respelling, IPA, emphasis, rule ids)
```

The engine runs on every entry of [Awalăn](https://awalan.tdina.org) and was used to grade synthetic voice clips: the IPA of what a speech recogniser heard is compared with the IPA of the word.

MIT licence.
