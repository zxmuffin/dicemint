"""Property tests for the entropy model in dicemint_core (stdlib unittest).

Run:
  python -m unittest discover -s tests -p "test_*.py" -v
  python -m pytest -q

The tests assert invariants, not UI numbers: exact counts against a naive
brute force, sampler uniformity, the length-limit guarantee, monotonicity,
and the documented conservative reading of the policy bonus.
"""
import itertools
import math
import random
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import dicemint_core as core  # noqa: E402

DICTIONARY_DIR = ROOT / "dictionary"
DICTIONARIES = {
    core.WORDLIST_LONG: ("eff_large_wordlist.txt", 5),
    core.WORDLIST_SHORT_1: ("eff_short_wordlist_1.txt", 4),
    core.WORDLIST_SHORT_2: ("eff_short_wordlist_2_0.txt", 4),
}
SEED = 20261206


def load_wordmap(name):
    """Parse and validate one dictionary from dictionary/."""
    filename, dice_count = DICTIONARIES[name]
    text = (DICTIONARY_DIR / filename).read_text(encoding="utf-8")
    return core.validate_wordmap(core.parse_wordlist(text), dice_count)


def brute_force_count(pools, num_words, budget):
    """Count fitting word sequences by enumerating them (no DP)."""
    words = [word for pool in pools.values() for word in pool]
    return sum(
        1
        for sequence in itertools.product(words, repeat=num_words)
        if sum(len(word) for word in sequence) <= budget
    )


class DigitCountingTableTest(unittest.TestCase):
    """The DP table must agree with a naive enumeration."""

    POOLS = {2: ["ab", "cd"], 3: ["efg"], 4: ["hijk", "lmno", "pqrs"]}

    def test_counts_match_brute_force(self):
        for num_words in range(1, 5):
            for budget in range(0, 21):
                expected = brute_force_count(self.POOLS, num_words, budget)
                actual = core.count_fitting_phrases(
                    self.POOLS, num_words, budget)
                self.assertEqual(
                    actual, expected,
                    "k=%d budget=%d" % (num_words, budget))

    def test_empty_budget_has_no_phrase(self):
        self.assertEqual(
            core.count_fitting_phrases(self.POOLS, 1, 0), 0)
        self.assertEqual(
            core.count_fitting_phrases(self.POOLS, 1, -1), 0)


class SamplerUniformityTest(unittest.TestCase):
    """sample_fitting_phrase must be uniform over the fitting sequences."""

    POOLS = {1: ["a"], 2: ["bb", "cc"]}
    BUDGET = 3
    NUM_WORDS = 2

    def test_sequences_are_equally_likely(self):
        expected = brute_force_count(self.POOLS, self.NUM_WORDS, self.BUDGET)
        self.assertEqual(
            core.count_fitting_phrases(
                self.POOLS, self.NUM_WORDS, self.BUDGET),
            expected,
            "the two counters disagree before sampling is tested")
        rng = random.Random(SEED)
        seen = {}
        draws = 3000
        for _ in range(draws):
            sequence = tuple(
                core.sample_fitting_phrase(
                    self.POOLS, self.NUM_WORDS, self.BUDGET, rng))
            seen[sequence] = seen.get(sequence, 0) + 1
        self.assertEqual(len(seen), expected)
        share = draws / expected
        for sequence, count in seen.items():
            self.assertGreater(
                count, share * 0.75,
                "%r appeared %d times" % (sequence, count))
            self.assertLess(
                count, share * 1.25,
                "%r appeared %d times" % (sequence, count))


class LengthLimitInvariantTest(unittest.TestCase):
    """A generated phrase never exceeds the limit it was built for."""

    LIMITS = (40, 50, 60, 80, 100)
    SAMPLES = 40

    def test_phrase_always_fits(self):
        specials = "@#$&?"
        for name in DICTIONARIES:
            wordmap = load_wordmap(name)
            for limit in self.LIMITS:
                config = core.best_configuration(
                    {name: wordmap}, limit, " ", specials_cost=1)
                self.assertIsNotNone(
                    config, "%s cannot reach %d" % (name, limit))
                rng = random.Random(SEED + limit)
                for _ in range(self.SAMPLES):
                    phrase = core.build_limited_phrase(
                        wordmap, config, " ",
                        use_upper=True, use_digits=True,
                        use_specials=True, specials_symbols=specials,
                        rng=rng)
                    self.assertLessEqual(
                        len(phrase), limit,
                        "%s/%d produced %d chars: %r"
                        % (name, limit, len(phrase), phrase))
                    self.assertTrue(
                        any(char.isdigit() for char in phrase),
                        "digit policy not satisfied: %r" % phrase)

    def test_limit_can_be_satisfied_at_the_floor(self):
        for name in DICTIONARIES:
            wordmap = load_wordmap(name)
            floor = core.min_feasible_length(
                {name: wordmap}, " ", specials_cost=1)
            self.assertIsNotNone(floor)
            self.assertIsNotNone(
                core.best_configuration(
                    {name: wordmap}, floor, " ", specials_cost=1))


class EntropyValueTest(unittest.TestCase):
    """Manual entropy is exact and the limited one equals log2(count)."""

    def test_manual_entropy_formula(self):
        for name in DICTIONARIES:
            wordmap = load_wordmap(name)
            size = len(wordmap)
            for num_words in (core.MIN_WORD_COUNT, 8, core.MAX_WORD_COUNT):
                self.assertAlmostEqual(
                    core.entropy_bits(num_words, size),
                    num_words * math.log2(size), places=9)

    def test_limited_bits_are_log2_of_the_count(self):
        for name in DICTIONARIES:
            wordmap = load_wordmap(name)
            previous = 0.0
            for limit in range(40, 101, 5):
                config = core.best_configuration(
                    {name: wordmap}, limit, " ", specials_cost=1)
                self.assertIsNotNone(config)
                self.assertEqual(config["bits"], math.log2(config["count"]))
                self.assertGreaterEqual(
                    config["bits"], previous,
                    "%s bits dropped from %f to %f at %d"
                    % (name, previous, config["bits"], limit))
                previous = config["bits"]


class PolicyBonusTest(unittest.TestCase):
    """policy_entropy_bonus keeps its documented semantics."""

    def test_no_policy_is_zero(self):
        self.assertEqual(
            core.policy_entropy_bonus("alpha beta", separator=" "), 0.0)

    def test_capital_counts_letters(self):
        # "alpha beta" holds nine letters: a l p h a b e t a.
        bonus = core.policy_entropy_bonus(
            "alpha beta", use_upper=True, separator=" ")
        self.assertAlmostEqual(bonus, math.log2(9), places=9)

    def test_special_counts_symbols_and_words(self):
        bonus = core.policy_entropy_bonus(
            "alpha beta", use_specials=True, specials_symbols="@#",
            separator=" ")
        self.assertAlmostEqual(bonus, math.log2(2 * 2), places=9)

    def test_digit_term_is_a_lower_bound(self):
        # The digit was already substituted, so only one leetable letter is
        # left: the estimate reports 0 bits where the real choice was 1 bit.
        bonus = core.policy_entropy_bonus(
            "4b cd", use_digits=True, separator=" ")
        self.assertEqual(bonus, 0.0)

    def test_digit_position_choice_is_visible(self):
        bonus = core.policy_entropy_bonus(
            "4b 3d", use_digits=True, separator=" ")
        self.assertEqual(bonus, 0.0)  # one leetable letter left: no choice
        bonus = core.policy_entropy_bonus(
            "4b 3d fg", use_digits=True, separator=" ")
        self.assertAlmostEqual(bonus, math.log2(2), places=9)


class UserFacingTextTest(unittest.TestCase):
    """Counter wording and the limit-fit error type stay stable."""

    def test_counter_full_form(self):
        self.assertEqual(
            core.format_counter(12, 155.0, 0.0),
            "12 chars · ~155 bits")
        self.assertEqual(
            core.format_counter(12, 155.0, 4.6),
            "12 chars · ~155 bits · +5 bits")

    def test_counter_compact_form(self):
        self.assertEqual(
            core.format_counter(12, 155.0, 4.6, level=1),
            "12 ch · ~155 b · +5 b")

    def test_limit_fit_error_is_a_wordlist_error(self):
        self.assertTrue(
            issubclass(core.LimitFitError, core.WordlistError))
        with self.assertRaises(core.LimitFitError):
            core.sample_fitting_phrase(
                {2: ["ab"]}, 2, 2, random.Random(SEED))


if __name__ == "__main__":
    unittest.main()
