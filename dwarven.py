"""Generate dwarven names.

Dwarven is treated as an invented branch of Indo-European. Each name starts as
a made-up noun obeying (most of) the rules reconstructed for Proto-Indo-European
(PIE): root + gendered nominative ending. An ordered list of sound changes then
turns it into Dwarven. The changes are nearly all borrowed from real branches,
mostly Slavic and Indo-Iranian, but no real language has this combination.

To change how names look, edit the weights. To change how the language *sounds*,
edit SOUND_CHANGES.
"""

import sys
import io
import re
import argparse
from random import choice, choices, random

# --- Proto-language ---
# h₁, h₂, h₃ are the "laryngeals"; ʷ marks lip-rounding, ʰ aspiration, and a
# ring below (r̥) a consonant acting as a vowel. ḱ and ǵ are "palatal" velars.

VOICELESS = ['p', 't', 'ḱ', 'k', 'kʷ']
VOICED = ['d', 'ǵ', 'g', 'gʷ']            # *b was vanishingly rare in PIE
ASPIRATED = ['bʰ', 'dʰ', 'ǵʰ', 'gʰ', 'gʷʰ']
STOPS = VOICELESS + VOICED + ASPIRATED
LIQUIDS = ['r', 'l']
SONORANTS = ['r', 'l', 'n', 'm', 'w', 'y']
LARYNGEALS = ['h₁', 'h₂', 'h₃']

# Three-consonant onsets must begin with *s, and *s is only followed by
# voiceless stops. PIE had no roots in plain *r-, only *Hr-.
ONSETS = [
    (lambda: [choice(STOPS)],                                             26),
    (lambda: [choice(STOPS), choice(['r', 'r', 'l', 'w'])],               26),
    (lambda: ['s', choice(['p', 't', 'k'])],                               6),
    (lambda: choice([['s', 'p', 'r'], ['s', 't', 'r'], ['s', 'k', 'r'],
                     ['s', 'p', 'l'], ['s', 'k', 'l'], ['s', 'k', 'w']]),  7),
    (lambda: ['s', choice(['r', 'l', 'n', 'm', 'w'])],                     7),
    (lambda: choice([['w', 'r'], ['w', 'l'], ['m', 'r'], ['m', 'l']]),     6),
    (lambda: [choice(['m', 'n', 'l', 'w', 'w', 'y', 's'])],               12),
    (lambda: [choice(LARYNGEALS)],                                         9),
    (lambda: ['h₂', choice(['r', 'r', 'w', 'n', 'l'])],                    5),
    (lambda: ['t', 'ḱ'],                                                   1),  # "thorn cluster"
]

CODAS = [
    (lambda: [choice(STOPS)],                                             22),
    (lambda: [choice(['r', 'r', 'l', 'n']), choice(STOPS)],               26),
    (lambda: [choice(['y', 'w']), choice(STOPS)],                         14),
    (lambda: [choice(['r', 'l', 'n', 'm'])],                              18),
    (lambda: [choice(['y', 'w'])],                                         3),
    (lambda: [choice(LARYNGEALS)],                                         5),
    (lambda: choice([['s'], ['r', 's'], ['w', 's'], ['k', 's']]),          8),
    (lambda: choice([['s', 't'], ['s', 'k'], ['s', 'd']]),                 4),
]

# Ablaut: the vowel of a root varied by word. '' is the "zero grade".
GRADES = [('e', 40), ('o', 28), ('', 24), ('ē', 4), ('ō', 4)]

# Nominative singular endings. The *-s of the masculines never survives.
ENDINGS = {
    'masculine': [
        ('os', 12), ('ros', 13), ('nos', 13), ('los', 7), ('mos', 5),
        ('inos', 10), ('is', 7), ('us', 8),
        ('ōn', 12), ('mōn', 4), ('ēn', 7),    # n-stems, as in Latin Catō
        ('tēr', 4), ('tōr', 7), ('ēr', 3),    # agents, as in Latin victor
    ],
    'feminine': [
        ('eh₂', 22), ('yeh₂', 11), ('ineh₂', 10), ('neh₂', 9), ('reh₂', 7),
        ('leh₂', 5),
        ('ih₂', 13), ('nih₂', 8), ('trih₂', 8),   # as in Sanskrit devī
        ('uh₂', 4), ('ōr', 5),                    # *swesōr "sister"
    ],
    'neuter': [
        ('om', 30), ('nom', 14), ('rom', 10), ('trom', 12),
        ('mn̥', 14), ('wr̥', 8), ('u', 8), ('i', 4),
    ],
}

COMPOUND_CHANCE = 0.12   # two-root names, like Slavic Vladimir or Greek Patroklos


def pick(table):
    values, weights = zip(*table)
    return choices(values, weights)[0]


def legal_root(onset, coda):
    """Apply the PIE restrictions on which consonants share a root."""
    segments = onset + coda
    voiced = sum(c in VOICED for c in segments)
    aspirated = any(c in ASPIRATED for c in segments)
    voiceless = any(c in VOICELESS for c in segments)
    if voiced > 1:
        return False
    if aspirated and voiceless and onset[0] != 's':
        return False
    if sum(c in LIQUIDS for c in segments) > 1:
        return False
    # No repeated consonants (*mem-, *kek-)
    return len(set(segments)) == len(segments)


def generate_root():
    """Return a root as a string, e.g. 'dʰrewgʰ'."""
    while True:
        onset, coda = pick(ONSETS)(), pick(CODAS)()
        if legal_root(onset, coda):
            break

    grade = pick(GRADES)
    if grade in ('ē', 'ō') and coda[0] in ['y', 'w'] + LARYNGEALS:
        grade = 'e'
    if grade == '':
        # With no vowel, a neighboring sonorant has to carry the syllable.
        if coda[0] in SONORANTS:
            coda[0] = syllabic(coda[0])
        elif len(onset) > 1 and onset[-1] in SONORANTS and coda[0] not in LARYNGEALS:
            onset[-1] = syllabic(onset[-1])
        else:
            grade = 'e'
    return ''.join(onset) + grade + ''.join(coda)


def syllabic(sonorant):
    return {'y': 'i', 'w': 'u'}.get(sonorant, sonorant + '\u0325')


# --- Sound changes ---

V = 'aeiouāēīōū'
LONG = dict(zip('aeiou', 'āēīōū'))
SHORT = {long: short for short, long in LONG.items()}
DEVOICE = {'d': 't', 'g': 'k', 'ǵ': 'ḱ'}

# Applied strictly in order; reordering them changes the language.
SOUND_CHANGES = [
    # Laryngeals color a neighboring short *e, then lengthen a preceding vowel.
    # At the start of a word h₂ and h₃ survive as x and xw; otherwise all vanish.
    (r'h₂e', 'h₂a'), (r'eh₂', 'ah₂'), (r'h₃e', 'h₃o'), (r'eh₃', 'oh₃'),
    (r'([aeiou])h[₁₂₃]', lambda m: LONG[m[1]]),
    (rf'^h₂(?=[{V}])', 'x'), (rf'^h₃(?=[{V}])', 'xw'), (r'h[₁₂₃]', ''),
    # Szemerényi's law, last step: final -n drops after ō
    (r'ōn$', 'ō'),
    # Syllabic consonants gain a vowel: u after labials and velars, else i
    # (Balto-Slavic has a similar i/u split)
    ('([pbmwkgxʷ]ʰ?)([rlnm])\u0325', r'\1u\2'), ('([rlnm])\u0325', r'i\1'),
    # Grassmann's law (Sanskrit, Greek): of two aspirates, the first loses its puff
    (r'([bdgǵ]ʷ?)ʰ(?=.*ʰ)', r'\1'),
    # Bartholomae's law (Indo-Iranian): bʰ+t > bdʰ, as in budh- + -ta > Buddha
    (r'([bdgǵ])ʷ?ʰt', r'\1dʰ'), (r'ddʰ', 'zdʰ'),
    (r'([dgǵ])ʷ?t', lambda m: DEVOICE[m[1]] + 't'),
    # "Ruki" law (Slavic, Indo-Iranian): s > ʃ after r, u, k, i
    (r'(?<=[ruūkiīwyʷ])s(?!r|$)', 'ʃ'),
    # Thorn cluster, as in Sanskrit kṣ
    (r'tḱ', 'kʃ'),
    # Two dentals in contact > st (Slavic, Iranian, Greek)
    (r's?tt', 'st'), (r'ʃtt', 'ʃt'),
    # Plain velars soften before front vowels (Slavic, Indo-Iranian)
    (r'(?<![sʃ])k(?=[eēiīy])', 'tʃ'), (r'g(?=ʰ?[eēiīy])', 'dʒ'),
    # Satem shift: "palatal" velars become sibilants (as in Slavic and Avestan)
    (r'ḱ', 's'), (r'ǵʰ?', 'z'),
    # Labiovelars: kʷ > kw before unrounded vowels and o, otherwise plain k
    (r'ʷʰ', 'ʰʷ'), (r'ʷ(?![aeioāēīō])', ''), (r'ʷ', 'w'),
    # Glides fill gaps between vowels, then diphthongs simplify
    (rf'(?<=[uū])(?=[{V}])', 'w'), (rf'(?<=[{V}])(?=[{V}])', 'y'),
    (rf'ey(?![{V}])', 'ī'), (rf'ew(?![{V}])', 'ū'),
    (rf'[ao]y(?![{V}])', 'ai'), (rf'[ao]w(?![{V}])', 'au'),
    # Nominative *-s disappears. After r, l, n, m the whole *-os goes, and a new
    # vowel appears if needed (compare Latin *agros > ager)
    (rf'(?<=[{V}])([rlnm])os$', r'\1'), (r'([rlnm])os$', r'a\1'),
    (r'(o|u)s$', 'u'), (r'is$', 'i'),
    # Consonants accommodate their neighbors; nr > ndr as in Greek andros
    (r'm(?=[tdkgszʃ])', 'n'), (r'n(?=[pb])', 'm'),
    (rf'(?<=[{V}])nr', 'ndr'), (rf'(?<=[{V}])m(?=[rl])', 'mb'),
    (r's(?=[bdg])', 'z'), (r'ʃ(?=[bdg])', 'ʒ'),
    (r'([^aeiou])\1', r'\1'),
    # Long and short vowels merge. Length existed in PIE and still matters to the
    # changes above, but Dwarven itself has only a, e, i, o, u, ai, au.
    (r'[āēīōū]', lambda m: SHORT[m[0]]),
    # Notation
    (r'w', 'ʋ'), (r'y', 'j'), (r'ʰ', 'ʱ'),
]


def apply_sound_changes(proto):
    word = proto.replace('-', '')
    for pattern, replacement in SOUND_CHANGES:
        word = re.sub(pattern, replacement, word)
    return word


def syllable_count(ipa):
    return len(re.findall(rf'ai|au|[{V}]', ipa))


def pronounceable(ipa):
    """Reject the pile-ups PIE roots and endings sometimes produce together."""
    bare = ipa.replace('ʱ', '').replace('tʃ', 'c').replace('dʒ', 'c')
    if re.search(rf'[^{V}]{{4}}', bare):
        return False
    if re.search(r'[rlmnʋj]{3}|[rl][rl]|n[lm]|mn[^aeiouāēīōū]|j[^aeiouāēīōū]', bare):
        return False
    # Three stops/fricatives in a row, with no sonorant among them
    if re.search(r'[^aeiouāēīōūrlmnʋj]{3}', bare):
        return False
    # Clusters with ʋ in the middle (rʋn, dʋr) and nasal + stop + nasal
    if re.search(rf'[^{V}]ʋ[^{V}]|[mn][^{V}][mn]', bare):
        return False
    return len(re.sub('[aeiou]{2}', 'a', bare)) >= 3


def generate_name(gender='masculine'):
    """Return (proto-form, IPA)."""
    while True:
        ending = pick(ENDINGS[gender])
        if random() < COMPOUND_CHANCE:
            proto = '-'.join([generate_root(), choice('ooi'), generate_root(), ending])
            max_syllables, max_length = 4, 10
        else:
            proto = f'{generate_root()}-{ending}'
            max_syllables, max_length = 3, 10
        ipa = apply_sound_changes(proto)
        if (pronounceable(ipa) and syllable_count(ipa) <= max_syllables
                and len(ipa.replace('ʱ', '')) <= max_length):
            return proto, ipa


# --- Romanization ---
# Dwarven has no plain /h/, so digraphs with h are never ambiguous.

IPA_TO_ROMAN = [
    ('j', 'y'),   # must come before dʒ becomes j
    ('tʃ', 'ch'), ('dʒ', 'j'), ('ʃ', 'sh'), ('ʒ', 'zh'), ('x', 'kh'),
    ('ʋ', 'v'), ('ʱ', 'h'),
]


def romanize(ipa):
    for symbol, roman in IPA_TO_ROMAN:
        ipa = ipa.replace(symbol, roman)
    return ipa[0].upper() + ipa[1:]


if __name__ == "__main__":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

    parser = argparse.ArgumentParser(description="Generate dwarven names")
    parser.add_argument("count", nargs="?", type=int, default=1,
                        help="number of names to generate (default: 1)")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--fem", action="store_true",
                       help="generate feminine names (default: masculine)")
    group.add_argument("--neut", action="store_true",
                       help="generate neuter names (rare for people)")
    args = parser.parse_args()

    gender = 'feminine' if args.fem else 'neuter' if args.neut else 'masculine'
    for _ in range(args.count):
        proto, ipa = generate_name(gender)
        print(f"{romanize(ipa):<20s}  (IPA: {ipa}, from *{proto})")
