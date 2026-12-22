"""Made-up prompts and answers for the inference segment, built from templates."""

import random
import re
import string

_WORDS = {
    "system": "the scheduler|the router|the replay buffer|the cache layer|the planner|the encoder|"
    "the retrieval index|the control loop|the decoder stack|the gradient bus|the memory pool|"
    "the policy network|the tokenizer|the event queue|the sampling step",
    "thing": "a stale lease|a skewed shard|an unbalanced batch|a long context|a cold cache|"
    "a sparse update|a noisy label|a slow replica|an early exit|a shared prefix|a deep queue|"
    "a missing key|a rare token|a tight deadline",
    "effect": "latency climbs|throughput drops|entropy rises|the variance shrinks|memory spikes|"
    "the queue drains|accuracy recovers|the error compounds|the signal fades|cost doubles|"
    "the estimate drifts|both sides converge",
    "action": "pin the hot pages|split the batch|lower the temperature|rebuild the index|"
    "widen the window|drop the oldest entries|replay the last epoch|cap the fan-out|"
    "merge the small shards|warm the cache first|clip the outliers|sample twice and compare|"
    "move the check earlier",
    "field": "distributed training|graph search|signal processing|protein folding|"
    "orbital mechanics|compiler design|weather models|robot navigation|speech synthesis|"
    "number theory|supply planning|image compression",
    "measure": "p99 latency|gradient norm|cache hit rate|recall|validation loss|queue depth|"
    "token entropy|wall-clock time|memory bandwidth|calibration error",
    "adverb": "slowly|sharply|only briefly|almost linearly|without warning|in small steps|"
    "after a delay|more than expected",
    "opinion": "worth measuring|easy to miss|cheap to fix|harmless on its own|the real bottleneck|"
    "safe to ignore at first|the part to test",
}
_CHOICES = {slot: words.split("|") for slot, words in _WORDS.items()}

_PROMPTS = (
    "Explain why {effect} when {system} meets {thing}.",
    "What is the simplest way to improve {measure} in {field}?",
    "Compare two ways to keep {measure} stable under {thing}.",
    "Summarize how {system} is used in {field}.",
    "Our {measure} got worse after we changed {system}. Where do I look first?",
    "Write a short plan for testing {system} against {thing}.",
    "Is it better to {action} or to {action}?",
    "Give an example of {field} where {thing} matters.",
)
_OPENINGS = (
    "Short answer: {action}, then watch the {measure}.",
    "It depends on how often {system} sees {thing}.",
    "Start with the {measure}, because it moves first.",
    "There are two effects here, and they pull in opposite directions.",
    "This is a known pattern in {field}.",
    "The main cause is {thing}, not {system}.",
)
_SENTENCES = (
    "When {system} hits {thing}, {effect} {adverb}.",
    "In {field}, {thing} is usually {opinion}.",
    "If {effect}, {action} before touching {system}.",
    "The {measure} changes {adverb}, so compare it over {n} runs.",
    "A drop of {n}% in {measure} is {opinion}.",
    "You can {action}, but then {effect} {adverb}.",
    "Think of {system} as a filter: {thing} goes in, and {effect}.",
    "With {n} workers, {system} spends most of its time on {thing}.",
    "Two settings matter: the {measure} target and how you handle {thing}.",
    "Once {effect}, it is cheaper to {action} than to {action}.",
    "The same idea appears in {field}, where {effect} {adverb}.",
    "Keep {system} unchanged for the first {n} steps, and only then {action}.",
    "A baseline without {thing} shows whether {system} is to blame.",
    "Expect the {measure} to settle after about {n} minutes.",
    "That is why {effect} even though {system} looks healthy.",
    "To confirm it, {action} and check whether {effect}.",
)
_CLOSINGS = (
    "If that does not help, {action}.",
    "In short: {action}, measure, repeat.",
    "The rest is {opinion}.",
    "I would begin with {system} and leave {field} theory for later.",
    "After that, the {measure} should tell you which case you have.",
)


def prompt(rng: random.Random) -> str:
    return _fill(rng, rng.choice(_PROMPTS))


def answer(rng: random.Random) -> str:
    middle = rng.sample(_SENTENCES, rng.randint(2, 6))
    sentences = [rng.choice(_OPENINGS), *middle, rng.choice(_CLOSINGS)]
    return " ".join(_fill(rng, sentence) for sentence in sentences)


def tokens(text: str) -> list[str]:
    """Split like a tokenizer would: the space belongs to the word, long words break up."""
    return re.findall(r" ?[^\W\d_]{1,6}|\d{1,3}|\s|[^\w\s]|_", text)


def _fill(rng: random.Random, template: str) -> str:
    used: set[str] = set()
    parts = []
    for literal, slot, _, _ in string.Formatter().parse(template):
        parts.append(literal)
        if slot == "n":
            parts.append(str(rng.choice((3, 5, 8, 12, 16, 20, 32, 48, 64, 90))))
        elif slot:
            # The same phrase twice in one sentence reads like a bug.
            word = rng.choice([word for word in _CHOICES[slot] if word not in used])
            used.add(word)
            parts.append(word)
    sentence = "".join(parts)
    return sentence[0].upper() + sentence[1:]
