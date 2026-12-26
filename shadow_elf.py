import sys
import io
import argparse
from random import choice, random

# Names are generated in romanized form. Anything not listed here is spelled the
# same in IPA (vowel digraphs are diphthongs).
# Note the lack of an /h/ phoneme prevents consonant digraphs from being ambiguous
ROMAN_TO_IPA = {
    'lh': 'ɬ',
    'ph': 'ɸ',
    'sh': 'ʃ',
    'th': 'θ',
}

stops = ['k', 'p', 't', '']
other_consonants = ['f', 'l', 'lh', 'm', 'n', 'ph', 'r', 's', 'sh', 'th', '']
vowels = ['a', 'ai', 'au', 'e', 'ei', 'eu', 'i', 'iu', 'o', 'oi', 'ou', 'u', 'ui']

def generate_word():
    """Return a one-syllable word as (romanized, IPA)."""
    segments = [choice(stops), choice(other_consonants), choice(vowels), choice(other_consonants), choice(stops)]
    return ''.join(segments), ''.join(ROMAN_TO_IPA.get(s, s) for s in segments)

def generate_name():
    """Return a name of one or two hyphenated words as (romanized, IPA)."""
    name, ipa_name = generate_word()
    name = name.capitalize()
    if random() < 0.5:
        word, ipa_word = generate_word()
        name += '-' + word
        ipa_name += '-' + ipa_word
    return name, ipa_name

if __name__ == "__main__":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

    parser = argparse.ArgumentParser(description="Generate shadow elf names")
    parser.add_argument("count", nargs="?", type=int, default=1,
                        help="number of names to generate (default: 1)")
    args = parser.parse_args()

    for _ in range(args.count):
        name, ipa_name = generate_name()
        print(f"{name:<20s}  (IPA: {ipa_name})")
