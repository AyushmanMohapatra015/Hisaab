"""Deterministic Hindi/Hinglish employer extraction, normalization and fuzzy resolution."""

import math
import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Literal

from rapidfuzz import fuzz

from .normalize import normalize
from .numbers_hi import NUMBER_TOKENS

DecisionStatus = Literal[
    "exact",
    "auto_match",
    "candidate_question",
    "new_name_question",
    "missing",
    "ambiguous",
]

AUTO_MATCH_THRESHOLD = 90.0
CANDIDATE_CHECK_THRESHOLD = 75.0

_NUMBER_WORDS = frozenset(
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen "
    "fifteen sixteen seventeen eighteen nineteen twenty thirty forty fifty sixty seventy eighty "
    "ninety hundred thousand lakh crore nan inf infinity ek do teen char chaar panch paanch "
    "chhe saat aath nau das sau hazar hazaar minus".split()
)

HONORIFIC_SUFFIX_RE = re.compile(r"\s+(?:जी|साहब|भाई|ठेकेदार)$")

POSTPOSITION_CUE_RE = re.compile(
    r"(?:के\s+यहाँ|के\s+यहां|की\s+साइट|के\s+साथ|ठेकेदार(?:\s+के\s+यहाँ|\s+के\s+यहां|\s+से)?|से|का|की|के)"
)

BOUNDARY_STOP_WORDS = frozenset(
    normalize(w)
    for w in (
        "आज कल परसों सोमवार मंगलवार बुधवार गुरुवार शुक्रवार शनिवार रविवार "
        "काम किया पर गया हुआ था दिहाडी मजदूरी रेट रोज हिसाब "
        "मिले मिला दिए दिया दे पैसे पेमेंट एडवांस पेशगी "
        "कितना कितने कितनी पैसा बाकी देना बताओ सबका सभी है हैं "
        "हटाओ मिटा कैंसिल आखिरी वाला "
        "दिन रुपये घंटे घंटा और या फिर लेकिन तो भी ही "
        "हाँ हां नहीं ना रुको गलत सही ठीक बिल्कुल "
        "अरे वो मतलब ऐसा यहाँ यहां साइट साथ"
    ).split()
)

INVALID_EMPLOYER_SINGLE_WORDS = BOUNDARY_STOP_WORDS | frozenset({"जी", "साहब", "भाई", "ठेकेदार", "मालिक"})


@dataclass(frozen=True)
class EmployerCandidate:
    id: str
    name: str
    name_norm: str
    base_norm: str


@dataclass(frozen=True)
class EmployerDecision:
    status: DecisionStatus
    employer_id: str | None = None
    employer_name: str | None = None
    spoken_name: str | None = None
    normalized_spoken: str | None = None
    candidate_ids: tuple[str, ...] = ()
    score: float | None = None
    reason: str = ""


def strip_honorific(norm_name: str) -> str:
    """Strip a single trailing recognized honorific token if a base name precedes it."""
    stripped = HONORIFIC_SUFFIX_RE.sub("", norm_name).strip()
    return stripped if stripped else norm_name


def clean_employer_phrase(raw: str) -> str:
    """Normalize and strip trailing postpositions/punctuation from a spoken employer phrase."""
    text = normalize(raw).strip(" \t\n,।?!.\"'")
    text = re.sub(
        r"\s+(?:के\s+यहाँ|के\s+यहां|की\s+साइट|के\s+साथ|से|का|की|के)$",
        "",
        text,
    ).strip()
    text = re.sub(r"^(?:मालिक|ठेकेदार)\s+", "", text).strip()
    return text


def is_valid_employer_phrase(text: str, *, max_words: int = 5) -> bool:
    """Verify that a candidate phrase is a plausible employer name, not a command or number."""
    cleaned = clean_employer_phrase(text)
    if not cleaned:
        return False
    words = cleaned.split()
    if not 1 <= len(words) <= max_words:
        return False
    if not re.fullmatch(r"[a-z\u0900-\u097f]+(?:\s+[a-z\u0900-\u097f]+)*", cleaned):
        return False
    if any(w in NUMBER_TOKENS or w in BOUNDARY_STOP_WORDS or w in _NUMBER_WORDS for w in words):
        return False
    if len(words) == 1 and words[0] in INVALID_EMPLOYER_SINGLE_WORDS:
        return False
    return True


def _token_spans(text: str) -> list[tuple[str, int, int]]:
    return [
        (m.group(0).strip(",।?!.\"'"), m.start(), m.end())
        for m in re.finditer(r"\S+", text)
        if m.group(0).strip(",।?!.\"'")
    ]


def extract_employer_mentions(text: str, known_names: Sequence[str] = ()) -> list[str]:
    """
    Extract complete employer mentions using token-aware Devanagari/Latin boundaries.
    Prevents substring matches (e.g. 'राम' inside 'आराम' or 'परशुराम') and preserves
    multiword names (e.g. 'राम लाल', 'श्री राम प्रसाद शर्मा जी').
    """
    norm_text = normalize(text)
    tokens = _token_spans(norm_text)
    if not tokens:
        return []
    token_words = [t[0] for t in tokens]
    n_tokens = len(tokens)

    # 1. Match known employer names on exact full-token boundaries (longest span first).
    matched_spans: list[tuple[int, int, str]] = []
    known_tokenized: list[tuple[list[str], str]] = []
    for name in known_names:
        norm_name = normalize(name)
        name_tokens = norm_name.split()
        if name_tokens:
            known_tokenized.append((name_tokens, name))
    known_tokenized.sort(key=lambda item: len(item[0]), reverse=True)

    for name_tokens, canonical_name in known_tokenized:
        width = len(name_tokens)
        for i in range(n_tokens - width + 1):
            if token_words[i : i + width] == name_tokens:
                # Also check base without trailing जी only when not overlapping a longer known match
                if not any(not (i + width <= s or i >= e) for s, e, _ in matched_spans):
                    matched_spans.append((i, i + width, canonical_name))

    # 2. Extract pattern-based mentions preceding postposition cues.
    cue_patterns: list[tuple[str, ...]] = [
        ("ठेकेदार", "के", "यहाँ"),
        ("ठेकेदार", "के", "यहां"),
        ("ठेकेदार", "से"),
        ("के", "यहाँ"),
        ("के", "यहां"),
        ("की", "साइट"),
        ("के", "साथ"),
        ("ने",),
        ("काम",),
        ("ठेकेदार",),
        ("से",),
        ("का",),
        ("की",),
        ("के",),
    ]

    idx = 0
    while idx < n_tokens:
        matched_cue = None
        for cue in cue_patterns:
            c_len = len(cue)
            if idx + c_len <= n_tokens and tuple(token_words[idx : idx + c_len]) == cue:
                # For bare 'से', 'का', 'की', 'के', avoid matching inside 'के हिसाब से' or 'रोज का'
                if cue == ("से",) and idx >= 2 and token_words[idx - 2 : idx] == ["के", "हिसाब"]:
                    continue
                if cue == ("का",) and idx >= 1 and token_words[idx - 1] in {"रोज", "सब", "सभी", "किस"}:
                    continue
                if cue == ("के",) and idx + 1 < n_tokens and token_words[idx + 1] in {"हिसाब", "लिए", "बाद"}:
                    continue
                matched_cue = cue
                break

        if matched_cue is None:
            idx += 1
            continue

        # Walk backwards from idx to collect contiguous name tokens (up to 5 tokens)
        end_tok = idx
        start_tok = idx
        while start_tok > 0 and (end_tok - start_tok) < 5:
            prev_word = token_words[start_tok - 1]
            if (
                prev_word in BOUNDARY_STOP_WORDS
                or prev_word in NUMBER_TOKENS
                or re.search(r"\d", prev_word)
                or prev_word in {"का", "की", "के", "से", "में", "पर", "को", "ने", "किसके", "किसका"}
            ):
                break
            start_tok -= 1

        if start_tok < end_tok:
            # Check if split by 'और' inside the backward window; if so, take each side
            segment = token_words[start_tok:end_tok]
            phrase = " ".join(segment)
            if is_valid_employer_phrase(phrase, max_words=5):
                # Check if this span overlaps an already matched known span
                overlapping = [
                    (s, e, name) for s, e, name in matched_spans if not (end_tok <= s or start_tok >= e)
                ]
                if not overlapping:
                    matched_spans.append((start_tok, end_tok, phrase))
                else:
                    # Prefer the full multiword phrase over a shorter known
                    # span inside it, such as राम लाल versus राम.
                    wider = all(
                        start_tok <= s and end_tok >= e and (end_tok - start_tok) > (e - s)
                        for s, e, _ in overlapping
                    )
                    if wider:
                        matched_spans = [
                            (s, e, name) for s, e, name in matched_spans if (end_tok <= s or start_tok >= e)
                        ]
                        matched_spans.append((start_tok, end_tok, phrase))

        idx += len(matched_cue)

    # A conjunction followed by a recognized right name can also introduce a
    # previously unknown left name: राम और श्याम से.
    for i in range(1, n_tokens - 1):
        if token_words[i] == "और":
            # Look for an immediately following extracted span starting at i + 1
            right_spans = [(s, e, name) for s, e, name in matched_spans if s == i + 1]
            if right_spans:
                r_end = i
                r_start = i
                while r_start > 0 and (r_end - r_start) < 4:
                    prev_word = token_words[r_start - 1]
                    if (
                        prev_word in BOUNDARY_STOP_WORDS
                        or prev_word in NUMBER_TOKENS
                        or re.search(r"\d", prev_word)
                        or prev_word in {"का", "की", "के", "से", "में", "पर", "को", "ने"}
                    ):
                        break
                    r_start -= 1
                if r_start < r_end:
                    left_phrase = " ".join(token_words[r_start:r_end])
                    if is_valid_employer_phrase(left_phrase, max_words=4):
                        if not any(not (r_end <= s or r_start >= e) for s, e, _ in matched_spans):
                            matched_spans.append((r_start, r_end, left_phrase))

    matched_spans.sort(key=lambda item: (item[0], -(item[1] - item[0])))

    # Deduplicate overlapping mentions or identical normalized mentions
    distinct_mentions: list[str] = []
    for _, _, mention in matched_spans:
        norm_m = clean_employer_phrase(mention)
        if not norm_m:
            continue
        # Distinct saved identities may differ only in an honorific. Deduplicate
        # literal normalized mentions, never their stripped base names.
        if norm_m in [clean_employer_phrase(x) for x in distinct_mentions]:
            continue
        distinct_mentions.append(mention)

    return distinct_mentions


def default_scorer(spoken_norm: str, candidate_norm: str) -> float:
    """
    Deterministic normalized Devanagari similarity score in [0.0, 100.0].
    Uses rapidfuzz.fuzz.ratio on full normalized strings (and honorific-stripped base strings
    when both have the same token count) to prevent unsafe partial/token-set matching of a
    short name against a substantially different longer multiword name.
    """
    if not spoken_norm or not candidate_norm:
        return 0.0
    direct = float(fuzz.ratio(spoken_norm, candidate_norm))
    spoken_base = strip_honorific(spoken_norm)
    cand_base = strip_honorific(candidate_norm)
    # Guard against matching single-word 'राम' against multi-word 'राम लाल' at a high score
    if len(spoken_base.split()) != len(cand_base.split()):
        return direct
    base_score = float(fuzz.ratio(spoken_base, cand_base))
    return max(direct, base_score)


def _normalize_candidates(candidates: Sequence[Mapping[str, str] | str]) -> list[EmployerCandidate]:
    items: list[EmployerCandidate] = []
    for index, item in enumerate(candidates):
        if isinstance(item, str):
            cid = f"cand_{index}:{normalize(item)}"
            cname = item
        else:
            cid = str(item.get("id") or f"cand_{index}:{normalize(str(item.get('name', '')))}")
            cname = str(item.get("name", ""))
        norm = clean_employer_phrase(cname)
        items.append(
            EmployerCandidate(
                id=cid,
                name=cname,
                name_norm=norm,
                base_norm=strip_honorific(norm),
            )
        )
    # Deterministic ordering by (name_norm, name, id)
    items.sort(key=lambda c: (c.name_norm, c.name, c.id))
    return items


def resolve_employer(
    spoken_name: str | None,
    candidates: Sequence[Mapping[str, str] | str],
    *,
    intent: str = "ADD_ENTRIES",
    scorer: Callable[[str, str], float] = default_scorer,
    multiple_mentions: bool = False,
) -> EmployerDecision:
    """
    Pure deterministic employer resolver.
    Receives only the current worker's candidates and returns an EmployerDecision without DB access.
    """
    norm_candidates = _normalize_candidates(candidates)

    if multiple_mentions:
        return EmployerDecision(
            status="ambiguous",
            reason="multiple_employers_spoken",
        )

    cleaned = clean_employer_phrase(spoken_name) if spoken_name is not None else ""
    if spoken_name is not None and not is_valid_employer_phrase(cleaned):
        return EmployerDecision(status="ambiguous", spoken_name=spoken_name, reason="invalid_employer")
    if not cleaned:
        if intent == "ADD_ENTRIES" and len(norm_candidates) == 1:
            sole = norm_candidates[0]
            return EmployerDecision(
                status="exact",
                employer_id=sole.id,
                employer_name=sole.name,
                spoken_name=None,
                normalized_spoken=None,
                candidate_ids=(sole.id,),
                score=100.0,
                reason="sole_known_employer",
            )
        if intent == "ADD_ENTRIES" and len(norm_candidates) > 1:
            return EmployerDecision(
                status="ambiguous",
                candidate_ids=tuple(c.id for c in norm_candidates),
                reason="multiple_known_employers",
            )
        return EmployerDecision(
            status="missing",
            reason="no_employer_spoken",
        )

    # 1. Exact complete normalized match takes highest priority (preserves 'राम' vs 'राम जी').
    exact_matches = [c for c in norm_candidates if c.name_norm == cleaned]
    if len(exact_matches) == 1:
        hit = exact_matches[0]
        return EmployerDecision(
            status="exact",
            employer_id=hit.id,
            employer_name=hit.name,
            spoken_name=spoken_name,
            normalized_spoken=cleaned,
            candidate_ids=(hit.id,),
            score=100.0,
            reason="exact_match",
        )
    if len(exact_matches) > 1:
        return EmployerDecision(
            status="ambiguous",
            spoken_name=spoken_name,
            normalized_spoken=cleaned,
            candidate_ids=tuple(c.id for c in exact_matches),
            score=100.0,
            reason="duplicate_exact_candidates",
        )

    # 2. Optional trailing honorific alias match (only when unique across distinct candidates).
    spoken_base = strip_honorific(cleaned)
    alias_matches = [c for c in norm_candidates if c.base_norm == spoken_base]
    if len(alias_matches) == 1:
        hit = alias_matches[0]
        return EmployerDecision(
            status="exact",
            employer_id=hit.id,
            employer_name=hit.name,
            spoken_name=spoken_name,
            normalized_spoken=cleaned,
            candidate_ids=(hit.id,),
            score=100.0,
            reason="honorific_alias",
        )
    if len(alias_matches) > 1:
        return EmployerDecision(
            status="ambiguous",
            spoken_name=spoken_name,
            normalized_spoken=cleaned,
            candidate_ids=tuple(c.id for c in alias_matches),
            score=100.0,
            reason="ambiguous_honorific_alias",
        )

    # 3. Balance queries resolve only exact or unique honorific aliases of existing worker employers.
    if intent == "QUERY_BALANCE":
        return EmployerDecision(
            status="ambiguous",
            spoken_name=spoken_name,
            normalized_spoken=cleaned,
            candidate_ids=(),
            reason="unknown_query_employer",
        )

    # 4. If worker has no saved employers, propose the spoken name as a new employer.
    if not norm_candidates:
        return EmployerDecision(
            status="new_name_question",
            employer_id=None,
            employer_name=cleaned,
            spoken_name=spoken_name,
            normalized_spoken=cleaned,
            candidate_ids=(),
            score=0.0,
            reason="no_known_employers",
        )

    # 5. Score all candidates deterministically.
    scored: list[tuple[float, EmployerCandidate]] = [
        (float(scorer(cleaned, c.name_norm)), c) for c in norm_candidates
    ]
    if any(not math.isfinite(score) or not 0 <= score <= 100 for score, _ in scored):
        return EmployerDecision(status="ambiguous", reason="invalid_similarity_score")
    scored.sort(key=lambda item: (-item[0], item[1].name_norm, item[1].name, item[1].id))
    best_score, best_cand = scored[0]
    tied_best = [c for s, c in scored if abs(s - best_score) < 1e-9]

    if best_score >= CANDIDATE_CHECK_THRESHOLD and len(tied_best) > 1:
        return EmployerDecision(
            status="ambiguous",
            spoken_name=spoken_name,
            normalized_spoken=cleaned,
            candidate_ids=tuple(c.id for c in tied_best),
            score=best_score,
            reason="tied_fuzzy_candidates",
        )

    if best_score >= AUTO_MATCH_THRESHOLD:
        return EmployerDecision(
            status="auto_match",
            employer_id=best_cand.id,
            employer_name=best_cand.name,
            spoken_name=spoken_name,
            normalized_spoken=cleaned,
            candidate_ids=(best_cand.id,),
            score=best_score,
            reason="fuzzy_auto_match",
        )

    if best_score >= CANDIDATE_CHECK_THRESHOLD:
        return EmployerDecision(
            status="candidate_question",
            employer_id=best_cand.id,
            employer_name=best_cand.name,
            spoken_name=spoken_name,
            normalized_spoken=cleaned,
            candidate_ids=(best_cand.id,),
            score=best_score,
            reason="fuzzy_candidate_check",
        )

    return EmployerDecision(
        status="new_name_question",
        employer_id=None,
        employer_name=cleaned,
        spoken_name=spoken_name,
        normalized_spoken=cleaned,
        candidate_ids=(),
        score=best_score,
        reason="fuzzy_below_threshold",
    )
