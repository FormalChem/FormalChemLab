"""Scholarly counter-evidence collector for FormalChemGen/FormalChemLab material pairs.

Queries OpenAlex via Python stdlib (or an injected offline fetcher) for
``not_checked`` / ``evidence_gap`` pairs produced by ``reconcile_system_ref_with_protocol``,
writes a deterministic static JSON cache keyed by ``pair_id``, and never emits
a boolean compatibility verdict.
"""
from __future__ import annotations

from collections.abc import Mapping
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
import urllib.parse
import urllib.request

from ..contracts.registry import validate_incompatibility_evidence

_ALLOWED_HOSTS = frozenset({"api.openalex.org"})
_MAX_RESPONSE_BYTES = 2 * 1024 * 1024
_STATUS_RANK = {"not_checked": 0, "evidence_gap": 1, "falsified_at_conditions": 2}
DEFAULT_NEGATIVE_TERMS = (
    "poisoning",
    "deactivation",
    "corrosion",
    "degradation",
    "gelation",
    "incompatibility",
    "incompatible",
    "failure",
    "fouling",
    "dissolution",
    "leaching",
    "breakdown",
)
_SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+")


def _normalize_doi(raw):
    if not isinstance(raw, str):
        return None
    text = raw.strip()
    for prefix in (
        "https://doi.org/",
        "http://doi.org/",
        "https://dx.doi.org/",
        "http://dx.doi.org/",
        "doi:",
    ):
        if text.lower().startswith(prefix):
            text = text[len(prefix):].strip()
    return text if text.startswith("10.") and len(text) > 3 and "/" in text else None


def reconstruct_openalex_abstract(inverted_index):
    """Rebuild plain abstract text from an OpenAlex inverted index."""
    if not isinstance(inverted_index, dict) or not inverted_index:
        return ""
    tokens = []
    for word, positions in inverted_index.items():
        if isinstance(word, str) and isinstance(positions, list):
            for pos in positions:
                if type(pos) is int and pos >= 0:
                    tokens.append((pos, word))
    tokens.sort(key=lambda item: item[0])
    return " ".join(word for _, word in tokens)


def _aliases_for(material, alias_map):
    if not isinstance(material, str) or not material.strip():
        raise ValueError("material identifier must be a non-empty string")
    terms = [material.strip()]
    if alias_map is None:
        return terms
    if not isinstance(alias_map, Mapping):
        raise ValueError("material_aliases must be a mapping")
    raw_extra = alias_map.get(material, ())
    if isinstance(raw_extra, (str, bytes)) or not isinstance(raw_extra, (list, tuple, set)):
        raise ValueError(f"material_aliases[{material!r}] must be a sequence of strings")
    for extra in raw_extra:
        if not isinstance(extra, str) or not extra.strip():
            raise ValueError(f"invalid alias for {material!r}")
        cleaned = extra.strip()
        if cleaned not in terms:
            terms.append(cleaned)
    return terms


def _token_pattern(term):
    escaped = re.escape(term.strip())
    # Allow optional whitespace between letters and digits (e.g. "LiBF 4" in extracted abstracts).
    relaxed = re.sub(r"(?<=[A-Za-z])(?=[0-9])", r"\\s*", escaped)
    return re.compile(rf"(?<![A-Za-z0-9]){relaxed}(?![A-Za-z0-9])", re.IGNORECASE)


def build_pair_negative_queries(
    reconcile_report,
    *,
    domain_context="",
    material_aliases=None,
    negative_terms=None,
    max_pairs=12,
):
    """Deterministically build negative-evidence queries for unchecked or gap pairs."""
    if not isinstance(reconcile_report, dict) or not isinstance(
        reconcile_report.get("incompatibility_evidence"), list
    ):
        raise ValueError("expected a reconciliation report with incompatibility_evidence")
    if not isinstance(domain_context, str):
        raise ValueError("domain_context must be a string")
    if type(max_pairs) is not int or max_pairs < 1:
        raise ValueError("max_pairs must be a positive integer")
    if negative_terms is None:
        neg_terms = DEFAULT_NEGATIVE_TERMS
    else:
        if isinstance(negative_terms, (str, bytes)) or not isinstance(negative_terms, (list, tuple, set)):
            raise ValueError("negative_terms must be a sequence of non-empty strings")
        neg_terms = tuple(negative_terms)
    if not neg_terms or any(not isinstance(t, str) or not t.strip() for t in neg_terms):
        raise ValueError("negative_terms must be non-empty strings")

    queries = []
    for row in reconcile_report["incompatibility_evidence"]:
        if not isinstance(row, dict) or row.get("status") not in ("not_checked", "evidence_gap"):
            continue
        materials = row.get("materials")
        if not isinstance(materials, list) or len(materials) != 2:
            raise ValueError("pair counter-evidence queries require exactly two materials")
        mat_a, mat_b = materials[0], materials[1]
        aliases_a = _aliases_for(mat_a, material_aliases)
        aliases_b = _aliases_for(mat_b, material_aliases)
        lead_a = aliases_a[1] if len(aliases_a) > 1 else aliases_a[0]
        lead_b = aliases_b[1] if len(aliases_b) > 1 else aliases_b[0]
        parts = [lead_a, lead_b]
        if domain_context.strip():
            parts.append(domain_context.strip())
        queries.append({
            "pair_id": row["pair_id"],
            "materials": list(materials),
            "aliases_a": aliases_a,
            "aliases_b": aliases_b,
            "negative_terms": list(neg_terms),
            "query": " ".join(parts),
        })
        if len(queries) >= max_pairs:
            break
    return queries


def _check_allowlisted_url(url, *, label="scholarly endpoint"):
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != "https" or parsed.hostname not in _ALLOWED_HOSTS:
        raise ValueError(f"disallowed {label}: {url}")


class _AllowlistedRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Validate every redirect hop BEFORE sending any request to the target."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        resolved = urllib.parse.urljoin(req.full_url, newurl)
        _check_allowlisted_url(resolved, label="redirect target")
        return super().redirect_request(req, fp, code, msg, headers, resolved)


def _default_openalex_fetch(url, *, timeout_s=10, user_agent="FormalChemLab/2.0"):
    _check_allowlisted_url(url)
    opener = urllib.request.build_opener(_AllowlistedRedirectHandler())
    request = urllib.request.Request(url, headers={"User-Agent": user_agent})
    with opener.open(request, timeout=timeout_s) as response:
        _check_allowlisted_url(response.geturl(), label="redirect target")
        raw = response.read(_MAX_RESPONSE_BYTES + 1)
        if len(raw) > _MAX_RESPONSE_BYTES:
            raise ValueError("scholarly response exceeds maximum allowed size")
        return raw


def _best_negative_hit(works, aliases_a, aliases_b, negative_terms, domain_hints):
    pats_a = [_token_pattern(t) for t in aliases_a]
    pats_b = [_token_pattern(t) for t in aliases_b]
    pats_neg = [_token_pattern(t) for t in negative_terms]
    pats_dom = [_token_pattern(t) for t in domain_hints if len(t) >= 3]

    best = None
    for work in works:
        if not isinstance(work, dict):
            continue
        doi = _normalize_doi(work.get("doi"))
        raw_title = work.get("title")
        title = raw_title.strip() if isinstance(raw_title, str) else ""
        abstract = reconstruct_openalex_abstract(work.get("abstract_inverted_index"))
        full_text = f"{title}. {abstract}".strip() if (title or abstract) else ""
        if not doi or not full_text:
            continue
        has_a = any(p.search(full_text) for p in pats_a)
        has_b = any(p.search(full_text) for p in pats_b)
        has_dom = any(p.search(full_text) for p in pats_dom) if pats_dom else False
        neg_hits = [t for t, p in zip(negative_terms, pats_neg) if p.search(full_text)]
        if not neg_hits or not ((has_a and has_b) or ((has_a or has_b) and has_dom)):
            continue

        sentences = [s.strip() for s in _SENTENCE_SPLIT.split(abstract) if s.strip()]
        if title:
            sentences.append(title)
        best_sent = None
        for sentence in sentences:
            s_neg = [t for t, p in zip(negative_terms, pats_neg) if p.search(sentence)]
            if not s_neg:
                continue
            s_a = any(p.search(sentence) for p in pats_a)
            s_b = any(p.search(sentence) for p in pats_b)
            s_dom = any(p.search(sentence) for p in pats_dom) if pats_dom else False
            s_both = s_a and s_b
            s_direct = s_both or ((s_a or s_b) and s_dom)
            s_rank = (int(s_both), int(s_direct), int(s_a or s_b), len(s_neg))
            if best_sent is None or s_rank > best_sent[0]:
                best_sent = (s_rank, s_direct, sentence)
        if best_sent is None:
            continue

        _, sentence_direct, matched_sentence = best_sent
        raw_year = work.get("publication_year")
        year = raw_year if type(raw_year) is int else 0
        score = (int(has_a and has_b), int(sentence_direct), len(neg_hits), year)
        excerpt = matched_sentence[:277] + "..." if len(matched_sentence) > 280 else matched_sentence
        candidate = {
            "score": score,
            "doi": doi,
            "title": title or doi,
            "year": year or None,
            "neg_hits": neg_hits,
            "quote_excerpt": excerpt,
            "direct_sentence_match": sentence_direct,
        }
        if best is None or candidate["score"] > best["score"]:
            best = candidate
    return best


def _load_cache(cache_path):
    if cache_path is None:
        return {}
    path = Path(cache_path)
    if not path.exists():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("evidence cache file must contain a JSON object keyed by pair_id")
    for key, row in data.items():
        if not isinstance(row, dict) or row.get("pair_id") != key:
            raise ValueError(f"cache key {key!r} disagrees with entry pair_id")
    if data:
        validate_incompatibility_evidence(list(data.values()))
    return data


def _merge_entry(existing, incoming):
    if existing is None:
        return incoming
    if _STATUS_RANK[existing["status"]] > _STATUS_RANK[incoming["status"]]:
        return existing
    if _STATUS_RANK[existing["status"]] == _STATUS_RANK[incoming["status"]]:
        if existing.get("evidence_ref") is not None and incoming.get("evidence_ref") is None:
            return existing
    return incoming


def _write_cache_atomic(path, cache):
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(dict(sorted(cache.items())), indent=2, sort_keys=True, allow_nan=False) + "\n"
    fd, tmp_name = tempfile.mkstemp(prefix=".pair_cache_", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_name, path)
    except BaseException:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise


def collect_pair_evidence_openalex(
    reconcile_report,
    *,
    cache_path=None,
    domain_context="",
    material_aliases=None,
    negative_terms=None,
    fetcher=None,
    timeout_s=10,
    max_results_per_pair=5,
    max_pairs=12,
    promote_falsified=False,
):
    """Collect condition-scoped scholarly counter-evidence into a static pair_id cache.

    By default, literature hits are stored as ``evidence_gap`` with DOI and verbatim
    abstract excerpts for human/Lab scope verification. Set ``promote_falsified=True``
    only when a direct sentence-level match should promote the entry to
    ``falsified_at_conditions``. Never emits ``verified_compatible``.
    """
    if type(max_results_per_pair) is not int or not 1 <= max_results_per_pair <= 25:
        raise ValueError("max_results_per_pair must be an integer between 1 and 25")
    if type(promote_falsified) is not bool:
        raise ValueError("promote_falsified must be a boolean")
    cache = _load_cache(cache_path)
    queries = build_pair_negative_queries(
        reconcile_report,
        domain_context=domain_context,
        material_aliases=material_aliases,
        negative_terms=negative_terms,
        max_pairs=max_pairs,
    )
    domain_hints = [tok for tok in re.split(r"[^A-Za-z0-9_+-]+", domain_context) if tok]
    fetch_fn = fetcher if fetcher is not None else (lambda u: _default_openalex_fetch(u, timeout_s=timeout_s))

    collected = []
    for item in queries:
        pair_id = item["pair_id"]
        params = urllib.parse.urlencode({
            "search": item["query"],
            "per-page": max_results_per_pair,
            "select": "id,doi,title,publication_year,abstract_inverted_index",
        })
        url = f"https://api.openalex.org/works?{params}"
        raw_bytes = fetch_fn(url)
        if isinstance(raw_bytes, str):
            raw_bytes = raw_bytes.encode("utf-8")
        if not isinstance(raw_bytes, (bytes, bytearray)):
            raise ValueError("fetcher must return bytes or str")
        if len(raw_bytes) > _MAX_RESPONSE_BYTES:
            raise ValueError("scholarly response exceeds maximum allowed size")
        manifest_sha = hashlib.sha256(raw_bytes).hexdigest()
        payload = json.loads(raw_bytes.decode("utf-8"))
        works = payload.get("results", []) if isinstance(payload, dict) else []
        hit = _best_negative_hit(
            works, item["aliases_a"], item["aliases_b"], item["negative_terms"], domain_hints
        )
        if hit is not None:
            status = (
                "falsified_at_conditions"
                if promote_falsified and hit["direct_sentence_match"]
                else "evidence_gap"
            )
            notes = (
                f"OpenAlex hit ({hit['year'] or 'n/a'}): matched negative terms "
                f"{', '.join(hit['neg_hits'][:4])} in {hit['title']}"
            )
            entry = {
                "pair_id": pair_id,
                "materials": sorted(item["materials"]),
                "status": status,
                "conditions": {"notes": notes[:280]},
                "evidence_ref": {
                    "doi": hit["doi"],
                    "manifest_sha256": manifest_sha,
                    "quote_excerpt": hit["quote_excerpt"],
                },
            }
        else:
            entry = {
                "pair_id": pair_id,
                "materials": sorted(item["materials"]),
                "status": "not_checked",
                "conditions": {},
                "evidence_ref": None,
            }
        merged = _merge_entry(cache.get(pair_id), entry)
        cache[pair_id] = deepcopy(merged)
        collected.append(deepcopy(merged))

    if cache:
        validate_incompatibility_evidence(list(cache.values()))
    if cache_path is not None:
        _write_cache_atomic(Path(cache_path), cache)
    return {
        "queries_executed": len(queries),
        "cache": cache,
        "collected": collected,
    }
