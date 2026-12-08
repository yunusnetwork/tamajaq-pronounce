/* pron.js - written pronunciation of Tamajaq words (Prasse's spelling): a 'say it like' respelling + IPA, per dialect.
   Port of ipa.py (the same rules; tests/parity.mjs compares the two).
   PRON.pron(form, 'Y'|'W', kind)  -> {r, i, e, n}   r = respelling (stressed syllable in CAPITALS), i = IPA, e = emphatic word?, n = rule ids that applied
   PRON.phrase(text, 'Y'|'W')      -> {r, i, e, n, s} a sentence, word by word; s = [[written words, said as]] for Tayərt sandhi (ad yəktəb = aǧəktəb, as tət yəsla = aščəčəslă)
   Needs PRON_TABLES (pron_tables.json loaded as a global).  Sources: see ipa.py. */
(function (root) {
  'use strict';
  const DOT = '̣', ACUTE = '́', CIRC = '̂', BREVE = '̆', CARON = '̌', DOTABOVE = '̇', DIAER = '̈';
  const CARON_MAP = { s: 'š', z: 'ž', c: 'č', g: 'ǧ' };
  const PAL_BEFORE_VOWEL = new Set(['t', 'd']);
  const PAL_BEFORE_Y = new Set(['t', 'd', 's', 'z']);
  const isMark = ch => /\p{Mn}/u.test(ch);
  const isLetter = ch => /\p{L}/u.test(ch);
  let T = null, CONS, VOWELS, ALIAS, UVULAR, PALATALISE, NO_PAL_D;
  function init() {
    if (T) return;
    T = root.PRON_TABLES;
    if (!T) throw new Error('PRON_TABLES missing');
    CONS = T.cons; VOWELS = T.vowels; ALIAS = T.vowel_alias; UVULAR = new Set(T.uvular); PALATALISE = T.palatalise; NO_PAL_D = new Set(T.no_palatal_d);
  }

  function splitLetters(s) {
    s = s.normalize('NFC').normalize('NFD');
    const out = [];
    for (const ch of s) {
      if (isMark(ch) && out.length) out[out.length - 1] += ch; else out.push(ch);
    }
    return out;
  }
  const seg = (kind, ch, emph, stress) => ({ kind, ch, emph: !!emph, stress: !!stress, ord: -1, wb: false });
  const has = (marks, ...ms) => ms.some(m => marks.includes(m));

  function toSegs(word) {
    let w = word.replace(/\(([^)]*)\)/g, '$1');
    w = w.replace(/^\d+\)/, '').replace(/^[ \-\[\]{}+:?!.,;'‘’"«»]+|[ \-\[\]{}+:?!.,;'‘’"«»]+$/g, '');
    w = w.replace(/’/g, '').replace(/'/g, '');
    const segs = [];
    let wb = false;
    for (const g of splitLetters(w)) {
      const chars = Array.from(g);
      if (chars[0] === '_') { wb = true; continue; }          // '_' = word boundary inside a sandhi group (phrase)
      const n0 = segs.length;
      const base = chars[0], marks = chars.slice(1);
      let low = base.toLowerCase();
      if (ALIAS[low]) low = ALIAS[low];
      if (low === 'a' && has(marks, BREVE, DIAER, CARON)) low = 'ă';
      if (VOWELS[low]) {
        segs.push(seg('V', low, false, has(marks, ACUTE, CIRC)));
      } else if (CONS[low] || low === 'ɣ') {
        const emph = marks.includes(DOT);
        if (marks.includes(CARON) && CARON_MAP[low]) low = CARON_MAP[low];
        if (marks.includes(DOTABOVE) && low === 'g') low = 'ɣ';
        segs.push(seg('C', low, emph));
      } else if (isLetter(low)) {
        segs.push(seg('C', low));
      }
      if (wb && segs.length > n0) { segs[n0].wb = true; wb = false; }
    }
    return segs;
  }

  /* Kossmann 2.1.3: a palatalisation made between words spreads back to the alveolars before it, even over a ə
     (as d yoṣa = ažǧoṣă, as tət yəsla = aščəčəslă); a consonant right before takes the voice of the next one (2.1.4) */
  const ALVEOLAR = new Set(['t', 'd', 's', 'z', 'n']);
  const VOICED = { 'š': 'ž', 'č': 'ǧ' }, DEVOICED = { 'ž': 'š', 'ǧ': 'č' };
  function spread(out) {
    let j = out.length - 2, right = out[out.length - 1];
    while (j >= 0) {
      let c = out[j];
      if (c.kind === 'V' && c.ch === 'ə' && j >= 1 && out[j - 1].kind === 'C' && ALVEOLAR.has(out[j - 1].ch)) { j -= 1; c = out[j]; right = null; }
      else if (!(c.kind === 'C' && ALVEOLAR.has(c.ch))) break;
      let nw = PALATALISE[c.ch];
      if (right && (right.ch === 'ǧ' || right.ch === 'ž')) nw = VOICED[nw] || nw;
      else if (right && (right.ch === 'č' || right.ch === 'š')) nw = DEVOICED[nw] || nw;
      c.ch = nw; right = c; j -= 1;
    }
  }

  function applyRules(segs, dia, formKey) {
    const notes = [];
    for (let k = 0; k < segs.length - 1; k++) {
      if (segs[k].kind === 'C' && segs[k].ch === 'n' && segs[k + 1].kind === 'C' && segs[k + 1].ch === 'b') { segs[k].ch = 'm'; notes.push('nb'); }
    }
    if (dia === 'Y') {
      const out = [];
      let k = 0;
      while (k < segs.length) {
        const s = segs[k];
        const nxt = k + 1 < segs.length ? segs[k + 1] : null;
        let trig = false;
        if (s.kind === 'C' && (PAL_BEFORE_VOWEL.has(s.ch) || PAL_BEFORE_Y.has(s.ch) || s.ch === 'n') && nxt) {
          if (PAL_BEFORE_VOWEL.has(s.ch) && nxt.kind === 'V' && nxt.ch === 'i' && !(s.ch === 'd' && NO_PAL_D.has(formKey))) {
            s.ch = PALATALISE[s.ch]; notes.push('pal'); trig = nxt.wb;
          } else if ((s.ch === 's' || s.ch === 'z') && nxt.kind === 'V' && nxt.ch === 'i' && nxt.wb) {
            s.ch = PALATALISE[s.ch]; notes.push('pal'); trig = true;
          } else if (PAL_BEFORE_VOWEL.has(s.ch) && nxt.kind === 'C' && nxt.ch === s.ch && k + 2 < segs.length && segs[k + 2].kind === 'V' && segs[k + 2].ch === 'i') {
            s.ch = PALATALISE[s.ch]; notes.push('pal');
          } else if ((s.ch !== 'n' || nxt.wb) && nxt.kind === 'C' && nxt.ch === 'y' && k + 2 < segs.length && segs[k + 2].kind === 'V') {
            s.ch = PALATALISE[s.ch]; notes.push('pal'); trig = nxt.wb;
            k += 1;
          }
        }
        out.push(s);
        if (trig) { spread(out); notes.push('sandhi'); }
        k += 1;
      }
      segs = out;
    }
    const n = segs.length;
    if (n >= 2 && segs[n - 1].kind === 'C' && segs[n - 2].kind === 'C' && segs[n - 1].ch === segs[n - 2].ch && segs[n - 1].emph === segs[n - 2].emph) { segs.pop(); notes.push('gem'); }
    const m = segs.length;
    if (m >= 3 && segs[m - 1].kind === 'C' && segs[m - 1].ch === 't' && segs[m - 2].kind === 'C' && (segs[m - 2].ch === 'y' || segs[m - 2].ch === 'w') && segs[m - 3].kind === 'V' && segs[m - 3].ch === 'a') { segs[m - 3].ch = 'ă'; notes.push('ayt'); }
    if (dia === 'W') {
      const res = [];
      let k = 0;
      while (k < segs.length) {
        const s = segs[k];
        if (s.kind === 'V' && s.ch === 'ə' && k + 1 < segs.length && segs[k + 1].kind === 'C' && (segs[k + 1].ch === 'y' || segs[k + 1].ch === 'w')) {
          const glide = segs[k + 1].ch;
          const after = k + 2 < segs.length ? segs[k + 2] : null;
          if (!after || (after.kind === 'C' && after.ch !== glide)) {
            res.push(seg('V', glide === 'y' ? 'i' : 'u', false, s.stress));
            notes.push('vocW');
            k += 2;
            continue;
          }
        }
        res.push(s);
        k += 1;
      }
      segs = res;
      if (segs.length) {
        let j = segs.length - 1;
        if (segs[j].kind === 'C' && segs[j].ch === 't' && j >= 1 && segs[j - 1].kind === 'V' && segs[0].kind === 'C' && segs[0].ch === 't') j -= 1;   // feminine t-…-t only
        if (segs[j].kind === 'V' && (segs[j].ch === 'e' || segs[j].ch === 'o') && j !== 0) {
          const glide = segs[j].ch === 'e' ? 'y' : 'w';
          segs[j].ch = 'ă';
          segs.splice(j + 1, 0, seg('C', glide));
          notes.push('dipW');
        }
      }
    }
    return [segs, notes];
  }

  function isEmphatic(segs) {
    for (const s of segs) if (s.kind === 'C' && s.emph) return true;
    for (let idx = 0; idx < segs.length; idx++) {
      const s = segs[idx];
      if (s.kind === 'C' && UVULAR.has(s.ch)) {
        if (s.ch === 'ɣ' && idx === segs.length - 1 && idx >= 2 && segs[idx - 1].kind === 'V' && (segs[idx - 1].ch === 'ă' || segs[idx - 1].ch === 'e')) continue;
        return true;
      }
    }
    return false;
  }

  function syllabify(segs) {
    const nuc = [];
    segs.forEach((s, k) => { if (s.kind === 'V') nuc.push(k); });
    if (!nuc.length) return [[0, segs.length]];
    const cuts = [];
    for (let q = 0; q + 1 < nuc.length; q++) {
      const a = nuc[q], b = nuc[q + 1], run = b - a - 1;
      cuts.push(run === 0 ? b : run === 1 ? a + 1 : b - 1);
    }
    const bounds = [0, ...cuts, segs.length];
    const out = [];
    for (let i = 0; i + 1 < bounds.length; i++) out.push([bounds[i], bounds[i + 1]]);
    return out;
  }

  function stressSyllable(nSyl, kind, lastVowel) {
    if (kind === 'noun') {
      if (nSyl < 2) return null;
      return ['a', 'e', 'o'].includes(lastVowel) ? Math.max(0, nSyl - 3) : Math.max(0, nSyl - 2);
    }
    if (kind === 'verb') return Math.max(0, nSyl - 3);
    return null;
  }

  function consIpa(s) {
    const base = CONS[s.ch] ? CONS[s.ch][0] : s.ch;
    if (s.ch === 'h' && s.emph) return 'ħ';
    return base + (s.emph ? 'ˤ' : '');
  }
  function consResp(s) {
    const base = CONS[s.ch] ? CONS[s.ch][1] : s.ch;
    if (s.emph && Array.from(base).length === 1 && base !== 'j') return (base + DOT).normalize('NFC');
    return base;
  }
  function vowelIpa(s, wordEmph, stressed) {
    const row = VOWELS[s.ch];
    let v = wordEmph ? row[2] : row[0];
    if (stressed && 'aeiou'.includes(s.ch)) v += 'ː';
    return v;
  }

  function render(segs, wordEmph, stressIdx) {
    const sylls = syllabify(segs);
    const ipaParts = [], respParts = [];
    sylls.forEach(([a, b], si) => {
      const stressed = stressIdx === si && sylls.length > 1;
      let ip = '', rs = '';
      let j = a;
      while (j < b) {
        const s = segs[j];
        if (s.kind === 'V') {
          let anyStress = false; for (let k = a; k < b; k++) if (segs[k].stress) anyStress = true;
          ip += vowelIpa(s, wordEmph, stressed || s.stress);
          let rv = VOWELS[s.ch][1];
          const nxt = j + 1 < b ? segs[j + 1] : null;
          let skip = false;
          if (nxt && nxt.kind === 'C' && nxt.ch === 'y' && s.ch === 'a' && (j + 2 >= b || segs[j + 2].kind !== 'V')) { rv = 'ai'; skip = true; }
          else if (nxt && nxt.kind === 'C' && nxt.ch === 'w' && s.ch === 'a' && (j + 2 >= b || segs[j + 2].kind !== 'V')) { rv = 'ow'; skip = true; }
          rs += rv;
          if (skip) { ip += consIpa(nxt); j += 1; }
        } else {
          ip += consIpa(s);
          rs += consResp(s);
        }
        j += 1;
      }
      let anyS = false; for (let k = a; k < b; k++) if (segs[k].stress) anyS = true;
      if (stressed || anyS) { rs = rs.toUpperCase(); ip = 'ˈ' + ip; }
      ipaParts.push(ip); respParts.push(rs);
    });
    return [respParts.join('-'), ipaParts.join('.').replace(/\.ˈ/g, 'ˈ')];
  }

  function numberConsonants(segs) { let k = 0; for (const s of segs) if (s.kind === 'C') s.ord = k++; }
  /* Tayərt: which consonants (by position among the consonants) of this form are softened t / d */
  function palMap(form) {
    const formKey = form.replace(/^\d+\)/, '').trim().toLowerCase();
    let segs = toSegs(form);
    numberConsonants(segs);
    [segs] = applyRules(segs, 'Y', formKey);
    return segs.filter(s => s.kind === 'C' && (s.ch === 'č' || s.ch === 'ǧ')).map(s => [s.ord, s.ch === 'č' ? 't' : 'd']);
  }

  /* like = the singular of a plural: a softened t / d of the singular stays softened in the Tayərt plural (idi = idji, iḍan = idjan) */
  function pron(form, dia, kind, like) {
    init();
    const formKey = form.replace(/^\d+\)/, '').trim().toLowerCase();
    let segs = toSegs(form);
    if (!segs.length) return { r: '', i: '', e: false, n: [] };
    numberConsonants(segs);
    if (dia === 'Y' && like) {
      for (const [o, letter] of palMap(like)) for (const s of segs) if (s.kind === 'C' && s.ord === o && s.ch === letter) s.ch = PALATALISE[s.ch];
    }
    let notes;
    [segs, notes] = applyRules(segs, dia, formKey);
    if (dia === 'Y' && like && segs.some(s => s.kind === 'C' && (s.ch === 'č' || s.ch === 'ǧ')) && !notes.includes('pal')) notes.push('pal');
    const nuc = segs.filter(s => s.kind === 'V');
    const sy = syllabify(segs);
    const explicit = [];
    sy.forEach(([a, b], i) => { for (let k = a; k < b; k++) if (segs[k].stress) { explicit.push(i); break; } });
    let st = null;
    const base = form.replace(/^\d+\)/, '').replace(/^[ \-]+|[ \-]+$/g, '');
    const gl = splitLetters(base).filter(g => isLetter(Array.from(g)[0]));
    const lastLetter = gl.length ? Array.from(gl[gl.length - 1])[0].toLowerCase() : null;
    if (!explicit.length && (kind === 'noun' || kind === 'verb') && nuc.length) st = stressSyllable(nuc.length, kind, lastLetter);
    const last = segs[segs.length - 1];
    if (last && last.kind === 'V' && last.ch === 'a' && !last.stress && nuc.length > 1 && !(st !== null && st === nuc.length - 1)) { last.ch = 'ă'; notes.push('finA'); }
    const emph = isEmphatic(segs);
    if (emph) notes.push('emph');
    const [r, i] = render(segs, emph, st);
    return { r, i, e: emph, n: Array.from(new Set(notes)).sort() };
  }

  const SANDHI_Y = /^y[aăəeiouâêîôû]/i, SANDHI_SPREAD = /^[tdszn]̣?(ə[tdszn]̣?)?_?y[aăəeiouâêîôû]/i, SANDHI_END = /[tdszn]̣?$/i, SANDHI_END_I = /[tdsz]̣?$/i;
  /* Tayərt words that melt together, joined with '_' (see ipa.merge_sandhi) */
  function mergeSandhi(tokens, dia) {
    if (dia !== 'Y') return tokens;
    const out = [];
    for (const tk of tokens) {
      const prev = out.length ? out[out.length - 1] : '';
      const pc = prev.replace(/[.,;:!?"»)]+$/, '').normalize('NFD');
      const t = tk.normalize('NFD');
      const ok = out.length > 0 && !/[.,;:!?]$/.test(prev) && !/^[¿¡«"'(\[]/.test(tk);
      const letters = Array.from(pc.split('_').pop()).filter(c => /\p{L}/u.test(c)).length;
      if (ok && ((SANDHI_Y.test(t) && SANDHI_END_I.test(pc)) || (SANDHI_Y.test(t) && letters <= 3 && pc.slice(-1).toLowerCase() === 'n') || (letters <= 3 && t.slice(0, 1).toLowerCase() === 'i' && SANDHI_END_I.test(pc)))) out[out.length - 1] = prev + '_' + tk;
      else out.push(tk);
    }
    for (let k = out.length - 1; k >= 1; k--) {
      const prev = out[k - 1], t = out[k].normalize('NFD');
      const pc = prev.replace(/[.,;:!?"»)]+$/, '').normalize('NFD');
      const short = Array.from(pc.split('_').pop()).filter(c => /\p{L}/u.test(c)).length <= 3;
      if (t.includes('_') && SANDHI_SPREAD.test(t) && (SANDHI_END_I.test(pc) || (short && pc.slice(-1).toLowerCase() === 'n')) && !/[.,;:!?]$/.test(prev)) out.splice(k - 1, 2, prev + '_' + out[k]);
    }
    return out;
  }

  function phrase(text, dia) {
    init();
    const toks = mergeSandhi((text || '').match(/\S+/g) || [], dia);
    const rs = [], ips = [], notes = new Set(), said = [];
    let emph = false;
    for (const tk of toks) {
      const core = tk.replace(/^[^\p{L}\p{M}\p{N}_]+|[^\p{L}\p{M}\p{N}_]+$/gu, '');
      const lead = (tk.match(/^[¿¡«"'(\[]+/) || [''])[0];
      const trail = (tk.match(/[.,;:!?»")\]]+$/) || [''])[0];
      if (!core || !/\p{L}/u.test(core) || /\d/.test(core)) { rs.push(tk); ips.push(tk); continue; }
      const p = pron(core, dia, null);
      rs.push(lead + p.r + trail); ips.push(lead + p.i + trail);
      emph = emph || p.e;
      p.n.forEach(x => notes.add(x));
      if (p.n.includes('sandhi')) said.push([core.replace(/_/g, ' '), p.r]);
    }
    return { r: rs.join(' '), i: ips.join(' '), e: emph, n: Array.from(notes).sort(), s: said };
  }

  root.PRON = { pron, phrase, init };
  if (typeof module !== 'undefined' && module.exports) module.exports = root.PRON;
})(typeof window !== 'undefined' ? window : globalThis);
