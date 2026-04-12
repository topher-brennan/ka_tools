import sys
import io
import argparse
from random import sample, choices, random
from math import comb
from collections import OrderedDict

CONSONANTS = [
    'b', 'd', 'dˤ', 'g', 'h', 'j', 'k', 'l', 'm', 'n', 'p', 'q',
    'r', 's', 'sˤ', 't', 'tˤ', 'w', 'z', 'ð', 'ħ', 'ŋ', 'ʁ', 'ʃ',
    'ʔ', 'ʕ', 'θ', 'χ',
]

# Weighted noun patterns for personal names, grounded in Semitic linguistics.
# Includes Akkadian-influenced short-vowel patterns (*qatil, *qatul, *qital)
# alongside the dominant West Semitic long-vowel patterns.
# Prefix adaptations: Proto-Semitic *ma- → pa-, *mu- → pu-
# {0}=C1, {1}=C2, {2}=C3
NAME_PATTERNS = [
    ("{0}a{1}ī{2}",       22, "FaCīL"),       # *qatīl intensive adj — most productive
    ("{0}ā{1}i{2}",       15, "FāCiL"),        # active participle
    ("{0}a{1}i{2}",       14, "FaCiL"),         # *qatil patiens adj, Akkadian-common
    ("{0}a{1}ū{2}",       13, "FaCūL"),         # *qatūl adjective
    ("pa{0}{1}ū{2}",       8, "paFCūL"),        # passive participle (< *maqtūl)
    ("ʔa{0}{1}a{2}",       5, "ʔaFCaL"),       # elative/superlative
    ("{0}a{1}a{2}",         5, "FaCaL"),         # simple noun/adj (*qatal)
    ("{0}a{1}{1}ā{2}",     5, "FaCCāL"),        # intensive/occupational
    ("{0}u{1}ay{2}",        4, "FuCayL"),        # diminutive
    ("pu{0}a{1}{1}a{2}",   3, "puFaCCaL"),      # Form II pass. participle (< *muqattal)
    ("{0}a{1}u{2}",         2, "FaCuL"),         # *qatul stative, rare
    ("{0}i{1}a{2}",         2, "FiCaL"),         # *qital, scattered reflexes, rare
    ("{0}i{1}ū{2}",         1, "FiCūL"),         # lengthened *qitul variant
    ("{0}a{1}{1}ū{2}",     1, "FaCCūL"),        # intensive + long ū, rare
]

TEMPLATES, WEIGHTS, LABELS = zip(*NAME_PATTERNS)

# Observed pattern distribution in the existing name corpus.
# Excludes place names, compound words, and acknowledged outliers (Balṣar, Ghantūr).
EXISTING_CORPUS = {
    "FaCiL":   7,   # Qadir, Lathir, Ranis, Ṣadin, Bahir, Sahira, Nawitha
    "FaCīL":   5,   # Razīm, Ganīm, Qanīr, Ḍarīm, Thalīra
    "FaCūL":   4,   # Marūr, Marūra, Zadūr, Kadhūm
    "FāCiL":   1,   # Rōmis (ā→ō shifted)
    "FaCCāL":  1,   # Qavvāk
    "FaCaL":   1,   # Zahar (from Mirzahar)
    "paFCūL":  1,   # Parzūs
    "FaCuL":   1,   # Ghathur
    "FiCaL":   1,   # Mikhal
    "FiCūL":   1,   # Tirūm (pending edit from Tirum)
}
CORPUS_SIZE = sum(EXISTING_CORPUS.values())


def generate_name(feminine=False):
    root = sample(CONSONANTS, 3)
    idx = choices(range(len(TEMPLATES)), WEIGHTS)[0]
    name = TEMPLATES[idx].format(*root)
    if feminine and random() < 0.8:
        name += "a"
    return root, LABELS[idx], name


def binom_pmf(k, n, p):
    return comb(n, k) * p**k * (1 - p) ** (n - k)


def tail_probability(obs, n, p):
    """One-sided tail: P(X >= obs) if obs above expected, P(X <= obs) if below."""
    exp = n * p
    if obs >= exp:
        return sum(binom_pmf(k, n, p) for k in range(obs, n + 1))
    else:
        return sum(binom_pmf(k, n, p) for k in range(0, obs + 1))


def analyze():
    """Show how well the proposed weights fit the existing name corpus."""
    total_w = sum(WEIGHTS)
    n = CORPUS_SIZE

    print(f"Compatibility analysis: {n} existing names vs proposed weights")
    print(f"Tail P = P(result this extreme or more under proposed weights)")
    print(f"Values above ~5% indicate comfortable fit.\n")
    header = f"{'Pattern':<11} {'Wt':>3}  {'Prob':>5}  {'Exp':>5}  {'Obs':>3}  {'Tail P':>7}"
    print(header)
    print("─" * len(header))

    for _, weight, label in NAME_PATTERNS:
        p = weight / total_w
        obs = EXISTING_CORPUS.get(label, 0)
        exp = n * p
        tp = tail_probability(obs, n, p)
        print(f"{label:<11} {weight:>3}  {p:>5.1%}  {exp:>5.1f}  {obs:>3}  {tp:>7.1%}")


# --- Romanization ---

IPA_TO_ROMAN = OrderedDict([
    ('dˤ', 'ḍ'), ('sˤ', 'ṣ'), ('tˤ', 'ṭ'),
    ('j', 'y'),
    ('ð', 'dh'), ('ħ', 'ḥ'), ('ŋ', 'ng'), ('ʁ', 'gh'), ('ʃ', 'sh'),
    ('ʔ', '\u02bc'), ('ʕ', '\u02bb'), ('θ', 'th'), ('χ', 'kh'),
])

AMBIGUOUS_DIGRAPHS = {'dh', 'gh', 'kh', 'ng', 'sh', 'th'}


def _tokenize_ipa(s):
    """Split an IPA string into segments, keeping pharyngealized consonants intact."""
    tokens = []
    i = 0
    while i < len(s):
        if i + 1 < len(s) and s[i + 1] == 'ˤ':
            tokens.append(s[i:i + 2])
            i += 2
        else:
            tokens.append(s[i])
            i += 1
    return tokens


def romanize(ipa_name):
    """Convert an IPA name to romanized orthography with first letter capitalized.

    Digraph consonants (ð→dh, ʁ→gh, χ→kh, ŋ→ng, ʃ→sh, θ→th) are expanded.
    When two separate consonants would accidentally form one of those digraphs
    (e.g. /d/ adjacent to /h/), a hyphen is inserted to disambiguate.
    """
    tokens = _tokenize_ipa(ipa_name)
    roman = [IPA_TO_ROMAN.get(t, t) for t in tokens]

    if not roman:
        return ''

    parts = [roman[0]]
    for i in range(1, len(roman)):
        prev, curr = roman[i - 1], roman[i]
        if prev[-1:] + curr[:1] in AMBIGUOUS_DIGRAPHS:
            parts.append('-')
        parts.append(curr)

    result = ''.join(parts)

    for i, c in enumerate(result):
        if c.lower() != c.upper():
            return result[:i] + c.upper() + result[i + 1:]
    return result


if __name__ == "__main__":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

    parser = argparse.ArgumentParser(description="Generate triliteral root names")
    parser.add_argument("count", nargs="?", type=int, default=1,
                        help="number of names to generate (default: 1)")
    parser.add_argument("--fem", action="store_true",
                        help="generate feminine name (~80%% chance of -a suffix)")
    parser.add_argument("--analyze", action="store_true",
                        help="show compatibility analysis with existing corpus")
    args = parser.parse_args()

    if args.analyze:
        analyze()
    else:
        for _ in range(args.count):
            root, pattern, ipa_name = generate_name(feminine=args.fem)
            name = romanize(ipa_name)
            print(f"{name:<20s}  ({pattern}, IPA: {ipa_name}, root {'-'.join(root)})")
