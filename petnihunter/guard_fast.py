"""Faster PetniHunter guard: the SAME decision code as guard.py, fewer web round trips.

guard.py asks Wikipedia/Wikidata one small question at a time (one request per candidate page for its
Wikidata id, one per candidate for its claims). Here the logic is not re-written: the functions of
guard.py are re-bound to a different set of lookup helpers that

  1. get titles AND their Wikidata ids from one search request (generator=search + pageprops), and
  2. fetch the Wikidata claims of all candidates in one request (wbgetentities ids=Q1|Q2|...).

guard.py itself is untouched, so the numbers in the paper still come from it.
scripts/compare_fast.py checks that both versions make the same decisions and measures the saving.
"""
import time
import types

import requests

from petnihunter import guard as G

WP, WD = G.WP, G.WD
S = requests.Session()
S.headers.update(G.S.headers)

_CACHE, _QID, _CLAIMS = {}, {}, {}      # response cache, title -> qid, qid -> claims
REQUESTS = [0]                          # number of real web requests made (for the comparison)


def clear_caches():
    _CACHE.clear(); _QID.clear(); _CLAIMS.clear()


def _get(url, params):
    key = (url, tuple(sorted(params.items())))
    if key in _CACHE:
        return _CACHE[key]
    for a in range(5):
        try:
            REQUESTS[0] += 1
            r = S.get(url, params={**params, "format": "json"}, timeout=25)
            r.raise_for_status()
            d = r.json()
            if "error" in d:
                raise ValueError(d["error"])
            _CACHE[key] = d                  # only successful responses are cached
            return d
        except Exception:
            time.sleep(1.5 * (a + 1))
    raise G.LookupError_(f"lookup failed: {url}")


def wp_search(name):
    """top-5 titles in rank order, the engine's suggestion; the pages' Wikidata ids are remembered."""
    d = _get(WP, {"action": "query", "list": "search", "srsearch": name, "srlimit": 5, "srinfo": "suggestion",
                  "srprop": "", "generator": "search", "gsrsearch": name, "gsrlimit": 5,
                  "prop": "pageprops", "ppprop": "wikibase_item"})
    q = d.get("query", {})
    titles = [h["title"] for h in q.get("search", [])]
    for p in q.get("pages", {}).values():
        _QID[p["title"]] = p.get("pageprops", {}).get("wikibase_item")
    return titles, q.get("searchinfo", {}).get("suggestion")


def wp_qid(title):
    if title not in _QID:                    # not seen in a search result: ask directly, as guard.py does
        _QID[title] = _single_qid(title)
    return _QID[title]


def _single_qid(title):
    d = _get(WP, {"action": "query", "prop": "pageprops", "ppprop": "wikibase_item", "titles": title, "redirects": 1})
    for p in d.get("query", {}).get("pages", {}).values():
        return p.get("pageprops", {}).get("wikibase_item")
    return None


def prefetch_claims(qids):
    """one request for every candidate whose claims are not known yet (50 ids per request at most)"""
    need = [q for q in dict.fromkeys(qids) if q and q not in _CLAIMS]
    for i in range(0, len(need), 50):
        chunk = need[i:i + 50]
        d = _get(WD, {"action": "wbgetentities", "ids": "|".join(chunk), "props": "claims"})
        for q in chunk:
            _CLAIMS[q] = d.get("entities", {}).get(q, {}).get("claims", {})


def wd_claims(qid):
    prefetch_claims([qid])
    return _CLAIMS.get(qid, {})


# ---- rebuild guard.py's own functions on top of the helpers above (same code objects, new globals)
_g = dict(vars(G))
_g.update(_get=_get, wp_search=wp_search, wp_qid=wp_qid, wd_claims=wd_claims)


def _clone(f):
    return types.FunctionType(f.__code__, _g, f.__name__, f.__defaults__, f.__closure__)


_g["is_type"] = _clone(G.is_type)
_g["wd_fact"] = _clone(G.wd_fact)
_typed_orig = _clone(G._typed)
_decide_orig = _clone(G.decide)


def _typed(titles, typ):
    prefetch_claims([wp_qid(t) for t in titles])        # all candidates in one request
    return _typed_orig(titles, typ)


def decide(name, typ):
    res = _decide_orig(name, typ)
    if res[0] == "rescue":                               # _answer will check each exact match: fetch them together
        prefetch_claims([wp_qid(t) for t in res[1]])
    return res


_g["_typed"], _g["decide"] = _typed, decide
_g["_answer"] = _clone(G._answer)
answer = _clone(G.answer)
