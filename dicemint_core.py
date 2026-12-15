"""Pure, GUI-independent Diceware logic (no tkinter imports)."""

__version__ = "1.2.0"

import itertools
import math
import secrets
from collections import Counter

DICE_COUNT = 5
KEY_SPACE = 6 ** DICE_COUNT          # 7776 possible five-d6 keys
MIN_WORD_COUNT = 6
MAX_WORD_COUNT = 12
DEFAULT_WORD_COUNT = 8
DEFAULT_SPECIALS = "@#$&?"
MAX_REGENERATIONS = 100

# Hard password-length cap (services with a 100-character limit or less).
MIN_PASSWORD_LENGTH = 40
MAX_PASSWORD_LENGTH = 100
DEFAULT_PASSWORD_LENGTH = 40
# Strength tiers: threshold in bits -> tier key (colour and label live in the GUI).
TIER_BEST = "best"
TIER_STRONG = "strong"
TIER_FAIR = "fair"
TIER_WEAK = "weak"
TIER_FAIL = "fail"
TIER_THRESHOLDS = (
    (120.0, TIER_BEST),
    (100.0, TIER_STRONG),
    (72.0, TIER_FAIR),
    (62.0, TIER_WEAK),
)

# Wordlist identifiers and the key length (dice count) of each one.
WORDLIST_LONG = "long"
WORDLIST_SHORT_1 = "short1"
WORDLIST_SHORT_2 = "short2"
WORDLIST_DICE = {
    WORDLIST_LONG: 5,
    WORDLIST_SHORT_1: 4,
    WORDLIST_SHORT_2: 4,
}

LEET_MAP = {
    "a": "4", "e": "3", "i": "1", "o": "0", "s": "5",
    "t": "7", "b": "8", "g": "6", "z": "2",
}


class WordlistError(Exception):
    """Wordlist is missing, unreadable, or does not cover the keyspace."""


class LimitFitError(WordlistError):
    """No phrase could be fitted under the active length limit and rules."""


def parse_wordlist(text):
    """Parse "key<TAB>word" lines into a {key: word} mapping."""
    mapping = {}
    seen_at = {}
    for line_no, line in enumerate(text.splitlines(), 1):
        line = line.strip().lstrip("\ufeff")
        if not line or line.startswith("#"):
            continue
        parts = line.split()
        if len(parts) >= 2:
            key = parts[0]
            if key in mapping:
                raise WordlistError(
                    "Duplicate Diceware key %r on lines %d and %d."
                    % (key, seen_at[key], line_no)
                )
            seen_at[key] = line_no
            mapping[key] = parts[1]
    return mapping


def keyspace(dice_count=DICE_COUNT):
    """Every legal Diceware key for the given dice count, as a set."""
    return {
        "".join(roll)
        for roll in itertools.product("123456", repeat=dice_count)
    }


def validate_wordmap(mapping, dice_count=DICE_COUNT):
    """Reject wordlists whose keys are not exactly the 6^dice_count keyspace."""
    expected = keyspace(dice_count)
    actual = set(mapping)
    if actual != expected:
        missing = sorted(expected - actual)
        unexpected = sorted(actual - expected)
        raise WordlistError(
            "Wordlist must cover all %d Diceware keys (6^%d); "
            "missing %d %s, unexpected %d %s."
            % (len(expected), dice_count, len(missing), missing[:3],
               len(unexpected), unexpected[:3])
        )
    repeated = [word for word, count in Counter(mapping.values()).items()
                if count > 1]
    if repeated:
        raise WordlistError(
            "Wordlist must use %d distinct words; found duplicates: %s."
            % (len(mapping), sorted(repeated)[:3])
        )
    return mapping


def roll_key(dice_count=DICE_COUNT, rng=None):
    """Return a diceware key such as '31426' using a CSPRNG."""
    rng = rng or secrets.SystemRandom()
    return "".join(str(rng.randint(1, 6)) for _ in range(dice_count))


def roll_five_d6_key(rng=None):
    """Backward-compatible wrapper for the five-d6 large wordlist."""
    return roll_key(DICE_COUNT, rng)


def generate_phrase(num_words, separator, wordmap, rng=None,
                    max_attempts=None, dice_count=DICE_COUNT):
    """Join uniformly chosen words; bounded retries prevent hangs."""
    rng = rng or secrets.SystemRandom()
    if max_attempts is None:
        max_attempts = max(1, num_words * 1000)
    words = []
    attempts = 0
    while len(words) < num_words:
        if attempts >= max_attempts:
            raise WordlistError(
                "Wordlist does not match the Diceware 6^%d keyspace."
                % dice_count
            )
        attempts += 1
        key = roll_key(dice_count, rng)
        if key in wordmap:
            words.append(wordmap[key])
    return separator.join(words)


def entropy_bits(num_words, word_count):
    """Theoretical passphrase entropy in bits."""
    if num_words <= 0 or word_count <= 1:
        return 0.0
    return num_words * math.log2(word_count)


def word_length_pools(wordmap):
    """Group words by length: {length: [word, ...]}."""
    pools = {}
    for word in wordmap.values():
        pools.setdefault(len(word), []).append(word)
    return pools


def build_fitting_table(pools, num_words, letters_budget):
    """DP table: table[k][b] = number of k-word sequences using <= b letters."""
    lengths = sorted(pools)
    table = [[0] * (letters_budget + 1) for _ in range(num_words + 1)]
    for budget in range(letters_budget + 1):
        table[0][budget] = 1
    for words in range(1, num_words + 1):
        for budget in range(letters_budget + 1):
            total = 0
            for length in lengths:
                if length > budget:
                    break
                total += (len(pools[length])
                          * table[words - 1][budget - length])
            table[words][budget] = total
    return table


def count_fitting_phrases(pools, num_words, letters_budget):
    """Exact number of `num_words`-word sequences fitting the budget."""
    if num_words <= 0:
        return 1 if letters_budget >= 0 else 0
    if letters_budget <= 0:
        return 0
    table = build_fitting_table(pools, num_words, letters_budget)
    return table[num_words][letters_budget]


def sample_fitting_phrase(pools, num_words, letters_budget, rng=None):
    """Uniformly sample a word sequence that fits the letters budget."""
    rng = rng or secrets.SystemRandom()
    table = build_fitting_table(pools, num_words, letters_budget)
    if table[num_words][letters_budget] <= 0:
        raise LimitFitError("No phrase fits the length limit.")
    lengths = sorted(pools)
    words = []
    budget = letters_budget
    for position in range(num_words):
        remaining = num_words - position - 1
        choices = []
        weights = []
        for length in lengths:
            if length > budget:
                break
            weight = len(pools[length]) * table[remaining][budget - length]
            if weight:
                choices.append(length)
                weights.append(weight)
        target = rng.randrange(sum(weights))
        picked = None
        for length, weight in zip(choices, weights):
            if target < weight:
                picked = length
                break
            target -= weight
        if picked is None:
            raise LimitFitError("Length limit sampling failed.")
        words.append(rng.choice(pools[picked]))
        budget -= picked
    return words


def min_feasible_length(wordmaps, separator="", specials_cost=0,
                        min_words=MIN_WORD_COUNT):
    """Shortest limit that still fits `min_words` shortest words."""
    best = None
    for wordmap in wordmaps.values():
        shortest = sorted(len(word) for word in wordmap.values())[:min_words]
        if len(shortest) < min_words:
            continue
        total = (sum(shortest) + (min_words - 1) * len(separator)
                 + specials_cost)
        if best is None or total < best:
            best = total
    return best


def strength_tier(bits):
    """Classify a strength value in bits into a tier key."""
    for threshold, tier in TIER_THRESHOLDS:
        if bits >= threshold:
            return tier
    return TIER_FAIL


# ====== Counter line ======
# Shape only: the GUI measures it against the frame title and picks the
# highest level that fits. Tk-free so it can be tested without a display.
COUNTER_FULL = "%d chars · ~%.0f bits"
COUNTER_POLICY_FULL = " · +%.0f bits"
COUNTER_COMPACT = "%d ch · ~%.0f b"
COUNTER_POLICY_COMPACT = " · +%.0f b"
COUNTER_EMPTY = "%d chars · 0 bits"
COUNTER_LEVELS = 3


def format_counter(chars, bits, bonus=0.0, level=0):
    """Counter line for the result frame title; a higher level is shorter."""
    if bits <= 0:
        return COUNTER_EMPTY % chars
    if level <= 0:
        title = COUNTER_FULL % (chars, bits)
        if bonus > 0:
            title += COUNTER_POLICY_FULL % bonus
        return title
    if level == 1 and bonus > 0:
        return (COUNTER_COMPACT % (chars, bits)
                + COUNTER_POLICY_COMPACT % bonus)
    return COUNTER_COMPACT % (chars, bits)


def best_configuration(wordmaps, limit, separator="", specials_cost=0,
                       min_words=MIN_WORD_COUNT,
                       max_words=MAX_WORD_COUNT):
    """Pick num_words with the highest exact entropy for given wordmaps."""
    candidates = []
    for name, wordmap in wordmaps.items():
        pools = word_length_pools(wordmap)
        for num_words in range(min_words, max_words + 1):
            budget = (limit - (num_words - 1) * len(separator)
                      - specials_cost)
            if budget <= 0:
                continue
            count = count_fitting_phrases(pools, num_words, budget)
            if count <= 0:
                continue
            candidates.append({
                "dictionary": name,
                "num_words": num_words,
                "letters_budget": budget,
                "count": count,
                "bits": math.log2(count),
                "pools": pools,
            })
    if not candidates:
        return None
    return max(candidates,
               key=lambda item: (item["bits"], item["num_words"]))


def build_limited_phrase(wordmap, config, separator="", use_upper=False,
                         use_digits=False, use_specials=False,
                         specials_symbols=None, rng=None,
                         max_attempts=MAX_REGENERATIONS):
    """Sample a fitting phrase and apply the policy within the budget."""
    rng = rng or secrets.SystemRandom()
    pools = config.get("pools") or word_length_pools(wordmap)
    num_words = config["num_words"]
    budget = config["letters_budget"]
    phrase = separator.join(
        sample_fitting_phrase(pools, num_words, budget, rng))
    for _ in range(max(1, max_attempts)):
        result = apply_policy(phrase, use_upper=use_upper,
                              use_digits=use_digits,
                              use_specials=use_specials,
                              specials_symbols=specials_symbols,
                              separator=separator, rng=rng)
        if result is not None:
            return result
        phrase = separator.join(
            sample_fitting_phrase(pools, num_words, budget, rng))
    raise LimitFitError(
        "Could not fit the phrase under the length limit with the selected rules.")


def _letter_positions(text):
    """Indexes of alphabetic characters in `text`."""
    return [index for index, char in enumerate(text) if char.isalpha()]


def _leet_positions(text):
    """Indexes of characters that have a leet digit replacement."""
    return [index for index, char in enumerate(text) if char.lower() in LEET_MAP]


def capitalize_random_letter(text, rng=None):
    """Uppercase exactly one letter at a random position."""
    rng = rng or secrets.SystemRandom()
    positions = _letter_positions(text)
    if not positions:
        return text
    index = rng.choice(positions)
    return text[:index] + text[index].upper() + text[index + 1:]


def leet_substitute_random(text, rng=None):
    """Replace one random leetable letter with its digit; None if none."""
    rng = rng or secrets.SystemRandom()
    positions = _leet_positions(text)
    if not positions:
        return None
    index = rng.choice(positions)
    return text[:index] + LEET_MAP[text[index].lower()] + text[index + 1:]


def insert_special_before_word(text, separator, specials_symbols=None, rng=None):
    """Insert one random special symbol directly before a random word.

    `None` means the default palette; an empty string means there is nothing
    to insert, so the phrase is returned unchanged.
    """
    pool = DEFAULT_SPECIALS if specials_symbols is None else specials_symbols
    if not pool:
        return text
    rng = rng or secrets.SystemRandom()
    special = rng.choice(pool)
    if not separator:
        return special + text
    words = text.split(separator)
    index = rng.choice(range(len(words)))
    words[index] = special + words[index]
    return separator.join(words)


def apply_policy(phrase, use_upper=False, use_digits=False, use_specials=False,
                 specials_symbols=None, separator="", rng=None):
    """One leet digit, one random capital, one special symbol before a word.

    Returns None when a digit is requested but no leetable letter exists
    (the caller regenerates). The digit step runs first so the later
    capital step can only touch a letter, never the replaced digit.
    """
    rng = rng or secrets.SystemRandom()
    result = phrase
    if use_digits:
        replaced = leet_substitute_random(result, rng)
        if replaced is None:
            return None
        result = replaced
    if use_upper:
        result = capitalize_random_letter(result, rng)
    if use_specials:
        result = insert_special_before_word(result, separator,
                                            specials_symbols, rng)
    return result

def policy_entropy_bonus(phrase, use_upper=False, use_digits=False,
                         use_specials=False, specials_symbols=None,
                         separator=""):
    """Estimate the bits the policy adds to the word-choice entropy.

    `phrase` is the phrase as displayed, i.e. after the policy was applied;
    the estimate therefore never exceeds the real choices.
    """
    bits = 0.0
    if use_specials:
        symbols = DEFAULT_SPECIALS if specials_symbols is None else specials_symbols
        pool = len(set(symbols))
        words = phrase.split(separator) if separator else [phrase]
        if pool > 0:
            bits += math.log2(pool * len(words))
    if use_digits:
        leetable = len(_leet_positions(phrase))
        if leetable > 1:
            bits += math.log2(leetable)
    if use_upper:
        letters = len(_letter_positions(phrase))
        if letters > 1:
            bits += math.log2(letters)
    return bits


def generate_compliant_phrase(num_words, separator, wordmap,
                              use_upper=False, use_digits=False,
                              use_specials=False, specials_symbols=None,
                              rng=None, max_regenerations=MAX_REGENERATIONS,
                              dice_count=DICE_COUNT):
    """Generate a phrase and apply policy transforms with bounded regeneration."""
    rng = rng or secrets.SystemRandom()
    for _ in range(max(1, max_regenerations)):
        phrase = generate_phrase(num_words, separator, wordmap, rng=rng,
                                 dice_count=dice_count)
        result = apply_policy(
            phrase,
            use_upper=use_upper,
            use_digits=use_digits,
            use_specials=use_specials,
            specials_symbols=specials_symbols,
            separator=separator,
            rng=rng,
        )
        if result is not None:
            return result

    # Terminal fallback: never hang, always satisfy the digit policy.
    phrase = generate_phrase(num_words, separator, wordmap, rng=rng,
                             dice_count=dice_count)
    if use_upper:
        phrase = capitalize_random_letter(phrase, rng)
    if use_specials:
        phrase = insert_special_before_word(phrase, separator,
                                            specials_symbols, rng)
    return phrase + rng.choice("0123456789")
