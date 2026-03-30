import sys
import io
from random import sample, choices

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

CONSONANTS = [
    'b', 'd', 'dˤ', 'g', 'h', 'j', 'k', 'l', 'm', 'n', 'p', 'q',
    'r', 's', 'sˤ', 't', 'tˤ', 'w', 'z', 'ð', 'ħ', 'ŋ', 'ʁ', 'ʃ',
    'ʔ', 'ʕ', 'θ', 'χ',
]

# Noun patterns weighted by how often they appear in real Semitic personal names.
# {0}=C1, {1}=C2, {2}=C3
NAME_PATTERNS = [
    ("{0}ā{1}i{2}",       25, "FāCiL"),      # active participle
    ("{0}a{1}ī{2}",       25, "FaCīL"),       # intensive adjective
    ("a{0}{1}a{2}",       12, "ʔaFCaL"),       # elative/superlative
    ("ma{0}{1}ū{2}",      12, "baFCūL"),      # passive participle
    ("{0}a{1}a{2}",        8, "FaCaL"),        # simple noun/adjective
    ("{0}a{1}{1}ā{2}",     6, "FaCCāL"),       # intensive
    ("{0}u{1}ay{2}",       5, "FuCayL"),       # diminutive
    ("mu{0}a{1}{1}a{2}",   4, "buFaCCaL"),     # derived form participle
    ("{0}a{1}ū{2}",        3, "FaCūL"),        # adjective pattern
]

TEMPLATES, WEIGHTS, LABELS = zip(*NAME_PATTERNS)


def generate_name(feminine=False):
    root = sample(CONSONANTS, 3)
    idx = choices(range(len(TEMPLATES)), WEIGHTS)[0]
    name = TEMPLATES[idx].format(*root)
    if feminine:
        name += "a"
    return root, LABELS[idx], name


if __name__ == "__main__":
    root, pattern, name = generate_name()
    print(f"Root:    {'-'.join(root)}")
    print(f"Pattern: {pattern}")
    print(f"Name:    {name}")
