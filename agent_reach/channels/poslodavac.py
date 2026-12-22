# -*- coding: utf-8 -*-
"""Employer reviews and interview experiences — HelloWorld.rs and Joberty.

Both sites publish what employees and candidates wrote about a company, and
both can be read without a login (robots.txt checked 2026-12-21; the submission
and auth paths HelloWorld disallows are never requested):

- HelloWorld.rs serves server-rendered HTML: ``/kompanije?q=<name>`` lists
  companies, ``/kompanija/<slug>/<id>/utisci[/10]`` holds ten review or
  interview cards per page, and a card carries a date, a kind badge
  (``Iskustvo`` / ``Intervju``), sometimes a 1-5 rating and a recommendation.
- Joberty's public JSON API on ``backend.joberty.com`` answers
  ``/companies/all?search=<name>`` and ``/companies/<id>/reviews``. Without a
  login the reviews route gives only the two newest of a type and repeats them
  for every later page (checked live), but all six types are public (about the
  company, interview, culture, salary, product, purpose), so a company yields up
  to twelve reviews in six light requests.

A company name is resolved on each site separately: `reviews` and `search`
merge what both know, and ``--source`` keeps one site.
"""

import re
from typing import Dict, List, Optional, Tuple
from urllib.parse import urlencode, urlsplit

from agent_reach.runtime.result import (
    BAD_INPUT,
    NOT_FOUND,
    UPSTREAM_BROKEN,
    ReachError,
    make_item,
)
from agent_reach.utils.url import host_matches, normalize_public_http_url

from .base import Action, Channel, Param
from .infostud import _slugify
from .joberty import _fetch_json, _html_to_text, _ms_to_iso
from .news import _OG_TITLE_RE, _fetch

_HW_BASE = "https://www.helloworld.rs"
_HW_SEARCH = _HW_BASE + "/kompanije"
_JB_API = "https://backend.joberty.com/api/v1"
_JB_SITE = "https://www.joberty.com"
#: Ten cards per HelloWorld page; three pages is the most one call reads.
_HW_PAGE_SIZE = 10
_HW_MAX_PAGES = 3
#: Joberty's review types, in the order they are read; without a login each
#: answers its two newest reviews and nothing else (checked live, 2026-12-21).
_JB_TYPES = (
    ("company", "COMPANY_REVIEW"), ("interview", "INTERVIEW_REVIEW"),
    ("culture", "CULTURE_TEAM_REVIEW"), ("salary", "SALARY_REVIEW"),
    ("product", "PRODUCT_TECHNOLOGY_REVIEW"), ("purpose", "PURPOSE_REVIEW"),
)
_JB_PAGE_SIZE = 2
_JB_MAX_ITEMS = len(_JB_TYPES) * _JB_PAGE_SIZE
_SOURCES = ("helloworld", "joberty")

#: Company pages: /kompanija/<slug>/<id>, their reviews, and one page of them.
_HW_PAGE_RE = re.compile(r"^/kompanija/([^/?#\s]+)/(\d+)(?:/utisci(?:/(\d+))?)?/?$")
_HW_TITLE_RE = re.compile(r'<a\s+([^>]*__ga4_company_card_title[^>]*)>\s*<h3[^>]*>(.*?)</h3>', re.S)
_HW_HREF_RE = re.compile(r'href="([^"]+)"')
_HW_CARD_RATING_RE = re.compile(r'>([\d.]+)</span>\s*<i class="las la-star')
_HW_CARD_COUNT_RE = re.compile(r'class="__ga4_company_card_reviews[^"]*">\s*<span[^>]*>(\d+)</span>',
                               re.S)
_HW_CARDS_OPEN = '<div class="__insider-reviews">'
_HW_CARD_RE = re.compile(r'<div class="pb-6 relative">')
_HW_KIND_RE = re.compile(r'uppercase tracking-wider text-center\s*">\s*(.*?)\s*</span>', re.S)
_HW_TAG_RE = re.compile(r'<span class="tag[^"]*tag-sm[^"]*"\s*>\s*<span class="">\s*(.*?)\s*</span>',
                        re.S)
_HW_H3_RE = re.compile(r"<h3[^>]*>(.*?)</h3>", re.S)
_HW_FACTS_RE = re.compile(r'lowercase(?: opacity-90 mt-2| mt-2 opacity-75)">\s*(.*?)</div>', re.S)
_HW_HELPFUL_RE = re.compile(r'__(?:review|interview)-helpful-count" data-id="(\d+)">\s*(\d+)\s*</span>')
_HW_DATE_RE = re.compile(r"(\d{1,2})\.(\d{1,2})\.(\d{4})")
_HW_ID_RE = re.compile(r'data-review-id="(\d+)"')
_HW_VERDICTS = {"preporučuje": True, "ne preporučuje": False}
#: Section headings of a card, as the site writes them, → the label used in `text`.
_LABELS = {
    "pozitivno": "Pros",
    "zamerke": "Cons",
    "tehnologije": "Technologies",
    "odgovor kompanije": "Company reply",
    "kako je izgledao proces": "Interview process",
    "pitanja sa intervjua": "Interview questions",
}
#: Joberty company pages: /<lang>/it-company/<id>/<url-name>/<tab>.
_JB_PAGE_RE = re.compile(r"^/[a-z]{2}/it-company/(\d+)/([^/?#]+)(?:/[a-z-]+)?/?$")
_JB_EMPLOYEE = {"CURRENT": "current employee", "FORMER": "former employee", "INTERN": "intern"}
_JB_DIFFICULTY = {"EASY": "easy", "INTERMEDIATE": "intermediate", "HARD": "hard"}
_JB_OFFERS = {"ACCEPTED": "accepted", "REJECTED": "declined", "NO_OFFER": "no offer"}
#: What a review of each type says, as (label, JSON key); only filled-in fields are shown.
_JB_TEXT = (
    ("Pros", "prosText"), ("Cons", "consText"), ("Projects", "projects"),
    ("Advice to management", "advice"), ("HR interview", "hrInterview"),
    ("Technical interview", "technicalInterview"), ("Company reply", "companyResponse"),
)
_NUMBER_RE = re.compile(r"^\d+(?:\.\d+)?$")


def _plain(value: str) -> str:
    return " ".join(_html_to_text(value or "").split())


def _int(value) -> Optional[int]:
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _rating(value) -> Optional[float]:
    """A number out of 5, or None when the site published none (or something odd)."""
    if isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if 0 < number <= 5 else None


def _title(company: str, position: Optional[str], rating, kind: str = "review") -> str:
    head = position or ("interview" if kind == "interview" else "review")
    mark = f" ({rating:g}/5)" if rating is not None else ""
    note = " (interview)" if kind == "interview" and position else ""
    return f"{company} — {head}{mark}{note}"


def _match(item: dict, name: str) -> tuple:
    """How well a company matches a name: one with an office in Serbia first (this is the
    Serbian edition: Joberty also lists the same company per country), then the closest name
    (exact, or one name starting with the other), then the most reviewed."""
    wanted = name.casefold()
    title = item["raw"]["name"].casefold()
    closeness = 2 if title == wanted else 1 if title.startswith(wanted) or wanted.startswith(title) else 0
    return bool(item["raw"].get("serbia")), closeness, item["raw"].get("reviews") or 0


def _best(items: list, name: str) -> Optional[dict]:
    """The company a name most likely means, or None when the site has only looser matches."""
    best = max(items, key=lambda item: _match(item, name))
    return best if _match(best, name)[1] else None


def _ranked(items: list, name: str) -> list:
    """Search results: the best name matches first, the site's own order among equals."""
    return sorted(items, key=lambda item: _match(item, name), reverse=True)


def _facts(content: str) -> List[str]:
    """The detail line of a card: one sentence, or one <p> per detail."""
    parts = re.split(r"<p\b[^>]*>", content)[1:]
    if parts:
        return [_plain(part) for part in parts]
    return [_plain(content)] if _plain(content) else []


# ------------------------------------------------------------------ #
# HelloWorld.rs
# ------------------------------------------------------------------ #

def _hw_companies(html_text: str, limit: int) -> list:
    """Company cards of the ``/kompanije?q=`` search: name, page, rating, review count."""
    items = []
    for match in _HW_TITLE_RE.finditer(html_text):
        name = _plain(match.group(2))
        href = _HW_HREF_RE.search(match.group(1))
        if not name or not href:
            continue
        path = _HW_PAGE_RE.match(href.group(1))
        if not path:
            continue
        slug, company_id = path.group(1), path.group(2)
        # The card's rating sits just before its title, its review count just after.
        ratings = _HW_CARD_RATING_RE.findall(html_text[max(0, match.start() - 1500):match.start()])
        after = _HW_CARD_COUNT_RE.search(html_text, match.end(), match.end() + 3000)
        rating, count = _rating(ratings[-1]) if ratings else None, _int(after.group(1)) if after else None
        page = f"{_HW_BASE}/kompanija/{slug}/{company_id}"
        items.append(
            make_item(
                title=name,
                url=page,
                text=" | ".join(part for part in (
                    f"rating {rating:g}/5" if rating is not None else None,
                    f"{count} reviews" if count is not None else None,
                ) if part) or None,
                raw={"source": "helloworld", "name": name, "id": company_id, "slug": slug,
                     "rating": rating, "reviews": count, "reviews_url": f"{page}/utisci",
                     "serbia": True},
            )
        )
        if len(items) >= limit:
            break
    return items


def _hw_company(name: str, timeout: float) -> Optional[dict]:
    items = _hw_companies(_fetch(f"{_HW_SEARCH}?{urlencode({'q': name})}", timeout), 10)
    return _best(items, name) if items else None


def _hw_card(card: str, company: str, url: str) -> Optional[dict]:
    found = _HW_ID_RE.search(card)
    if not found:
        return None
    review_id = found.group(1)
    badge_match = _HW_KIND_RE.search(card)
    badge = _plain(badge_match.group(1)) if badge_match else ""
    kind_text = badge.casefold()
    kind = "interview" if "intervju" in kind_text else "review" if "iskustvo" in kind_text else None
    archived = "arhiva" in kind_text
    tags = [_plain(text) for text in _HW_TAG_RE.findall(card)]
    numeric = next((tag for tag in tags if _NUMBER_RE.match(tag)), None)
    verdict = next((tag for tag in tags if tag.casefold() in _HW_VERDICTS), None)
    impression = next((tag for tag in tags if tag not in (numeric, verdict)), None)
    position_match = _HW_H3_RE.search(card)
    position = _plain(position_match.group(1)) if position_match else None
    facts_match = _HW_FACTS_RE.search(card)
    facts = _facts(facts_match.group(1)) if facts_match else []
    date = _HW_DATE_RE.search(card)
    published = f"{date.group(3)}-{int(date.group(2)):02d}-{int(date.group(1)):02d}" if date else None
    helpful = [int(count) for rid, count in _HW_HELPFUL_RE.findall(card) if rid == review_id]
    rating = _rating(numeric)
    recommends = _HW_VERDICTS[verdict.casefold()] if verdict else None
    lines = [" · ".join(part for part in (
        "Interview" if kind == "interview" else "Review",
        "archived" if archived else None,
        " · ".join(facts) or None,
    ) if part)]
    if rating is not None:
        lines.append(f"Rating: {rating:g}/5")
    if recommends is not None:
        lines.append(f"Recommends: {'yes' if recommends else 'no'}")
    if impression:
        lines.append(f"Impression: {impression}")
    technologies = None
    start = card.find("<h4")
    if start != -1:
        parts = re.split(r"<h4[^>]*>(.*?)</h4>", card[start:].split("Korisno?", 1)[0], flags=re.S)
        for heading, content in zip(parts[1::2], parts[2::2]):
            title, text = _plain(heading), _html_to_text(content).strip()
            if not title or not text:
                continue
            label = _LABELS.get(title.casefold(), title)
            if label == "Technologies":
                # A list of tags, one per line in the source: keep it on one line.
                technologies = text = _plain(text)
            lines.append(f"{label}: {text}")
    return make_item(
        title=_title(company, position, rating, kind or "review"),
        url=url,
        published_at=published,
        text="\n".join(lines) or None,
        raw={
            "source": "helloworld",
            "id": review_id,
            "company": company,
            "kind": kind,
            "archived": archived or None,
            "rating": rating,
            "scale": 5 if rating is not None else None,
            "recommends": recommends,
            "impression": impression,
            "position": position,
            "employment": " ".join(facts) or None,
            "helpful": max(helpful) if helpful else None,
            "technologies": technologies,
        },
    )


def _hw_cards(html_text: str, company: str, url: str) -> list:
    """Review and interview cards of one reviews page, in page order."""
    head, separator, block = html_text.partition(_HW_CARDS_OPEN)
    if not separator:
        # Transient: the dispatcher may retry `read` via the public-web (Jina) route.
        raise ReachError(UPSTREAM_BROKEN, f"no reviews block on {url}")
    return [item for item in (_hw_card(card, company, url) for card in _HW_CARD_RE.split(block)[1:])
            if item]


def _hw_page_name(html_text: str, fallback: str) -> str:
    """The company name leads the page title ("Endava - Iskustva o radu …")."""
    match = _OG_TITLE_RE.search(html_text)
    return (match.group(1).split(" - ")[0].strip() if match else "") or fallback


def _hw_reviews(name: str, limit: int, timeout: float) -> list:
    company = _hw_company(name, timeout)
    if company is None:
        return []
    base = f"{_HW_BASE}/kompanija/{company['raw']['slug']}/{company['raw']['id']}/utisci"
    items: List[dict] = []
    for page in range(min(_HW_MAX_PAGES, -(-limit // _HW_PAGE_SIZE))):
        offset = page * _HW_PAGE_SIZE
        url = f"{base}/{offset}" if offset else base
        found = _hw_cards(_fetch(url, timeout), company["title"], url)
        items.extend(found)
        if len(found) < _HW_PAGE_SIZE:
            break
    return items[:limit]


# ------------------------------------------------------------------ #
# Joberty
# ------------------------------------------------------------------ #

def _jb_page(company_id, url_name) -> str:
    return f"{_JB_SITE}/sr/it-company/{company_id}/{url_name}/overview"


def _jb_companies(name: str, limit: int, timeout: float) -> list:
    query = urlencode({"search": name, "page": 0, "pageSize": max(1, min(limit, 10))})
    data = _fetch_json(f"{_JB_API}/companies/all?{query}", timeout)
    rows = data.get("items") if isinstance(data, dict) else None
    if not isinstance(rows, list):
        raise ReachError(UPSTREAM_BROKEN, "Joberty company search returned no items list")
    items = []
    for row in rows:
        if not isinstance(row, dict) or row.get("id") is None or not row.get("name"):
            continue
        company_name = str(row["name"]).strip()
        rating, count = _rating(row.get("rate")), _int(row.get("reviewCount"))
        items.append(
            make_item(
                title=company_name,
                url=_jb_page(row["id"], row.get("companyUrlName") or _slugify(company_name)),
                text=" | ".join(part for part in (
                    f"rating {rating:g}/5" if rating is not None else None,
                    f"{count} reviews" if count else None,
                    row.get("industry") or None,
                    row.get("city") or None,
                    row.get("employeeNumber") or None,
                ) if part) or None,
                raw={"source": "joberty", "name": company_name, "id": row["id"],
                     "rating": rating, "reviews": count, "industry": row.get("industry"),
                     "city": row.get("city"), "employees": row.get("employeeNumber"),
                     "website": row.get("website"),
                     "serbia": any("Serbia" in str(place) for place in (
                         row.get("city"), *(row.get("offices") or [])))},
            )
        )
        if len(items) >= limit:
            break
    return items


def _jb_company(name: str, timeout: float) -> Optional[dict]:
    items = _jb_companies(name, 5, timeout)
    return _best(items, name) if items else None


def _jb_review(kind: str, row: dict, company: dict) -> Optional[dict]:
    if row.get("id") is None:
        return None
    name = str(row.get("companyName") or "").strip() or company["title"]
    position = str(row.get("workPosition") or "").strip() or None
    headline = str(row.get("title") or "").strip() or None
    employee = str(row.get("employee") or "")
    facts = [part for part in (
        row.get("engagement"),
        _JB_EMPLOYEE.get(employee, employee) or None,
        row.get("year") or None,
        row.get("location"),
    ) if part]
    rating = _rating(row.get("rate"))
    lines = [" · ".join(str(part) for part in facts)] if facts else []
    if headline:
        lines.append(headline)
    if rating is not None:
        lines.append(f"Rating: {rating:g}/5")
    for label, key in _JB_TEXT:
        text = str(row.get(key) or "").strip()
        if text:
            lines.append(f"{label}: {text}")
    details: Dict[str, object] = {}
    if kind == "interview":
        for label, key, words in (("Difficulty", "interviewDifficultyLevel", _JB_DIFFICULTY),
                                  ("Offer", "jobOffer", _JB_OFFERS)):
            value = str(row.get(key) or "")
            if value:
                lines.append(f"{label}: {words.get(value, value)}")
        questions = [question.strip() for question in row.get("questions") or []
                     if isinstance(question, str) and question.strip()]
        if questions:
            lines.append("Questions: " + "; ".join(questions))
        details = {"difficulty": row.get("interviewDifficultyLevel"), "offer": row.get("jobOffer")}
    elif kind == "culture":
        if row.get("workLocation"):
            lines.append(f"Work location: {str(row['workLocation']).lower()}")
        details = {"work_location": row.get("workLocation")}
    elif kind == "salary":
        salary, currency = row.get("salary"), str(row.get("currency") or "").strip()
        if isinstance(salary, (int, float)) and not isinstance(salary, bool):
            kind_of = str(row.get("salaryType") or "").lower()
            lines.append(f"Salary: {salary:g} {currency}".strip() + (f" ({kind_of})" if kind_of else ""))
        fair = str(row.get("salaryFair") or "")
        if fair:
            lines.append(f"Fair: {'yes' if fair == 'YES' else 'no' if fair == 'NO' else fair}")
        if row.get("yearOfExperience"):
            lines.append(f"Experience: {row['yearOfExperience']} years")
        if row.get("programLanguage"):
            lines.append(f"Language: {row['programLanguage']}")
        benefits = [str(benefit).strip().lower().replace("_", " ") for benefit in row.get("benefits") or []
                    if str(benefit).strip()]
        if benefits:
            lines.append("Benefits: " + ", ".join(benefits))
        details = {"salary": salary, "currency": currency or None, "salary_type": row.get("salaryType"),
                   "experience": row.get("yearOfExperience"), "benefits": row.get("benefits")}
    return make_item(
        title=_title(name, position or headline, rating, "interview" if kind == "interview" else "review"),
        url=company["url"],
        published_at=_ms_to_iso(row.get("created")),
        text="\n".join(lines) or None,
        raw={
            "source": "joberty",
            "id": row.get("id"),
            "company": name,
            "review_type": kind,
            "rating": rating,
            "scale": 5 if rating is not None else None,
            "position": position,
            "employment": row.get("employee"),
            "location": row.get("location"),
            "helpful": row.get("useful"),
            "verified": row.get("trusted"),
            **details,
        },
    )


def _jb_newest(company_id, limit: int, timeout: float) -> list:
    """(type, row) pairs: the newest reviews of every type, one request each, up to `limit`."""
    rows: List[tuple] = []
    seen: set = set()
    for kind, review_type in _JB_TYPES:
        if len(rows) >= limit:
            break
        query = urlencode({"reviewType": review_type, "page": 0, "p": _JB_PAGE_SIZE, "l": "ALL"})
        try:
            data = _fetch_json(f"{_JB_API}/companies/{company_id}/reviews?{query}", timeout)
        except ReachError:
            if rows:
                break  # keep the types read so far; a failed one just adds nothing
            raise
        batch = data.get("items") if isinstance(data, dict) else None
        if not isinstance(batch, list):
            if rows:
                continue
            raise ReachError(UPSTREAM_BROKEN, "Joberty reviews response has no items list")
        for row in batch:
            if isinstance(row, dict) and row.get("id") is not None and row["id"] not in seen:
                seen.add(row["id"])
                rows.append((kind, row))
    return rows[:limit]


def _jb_reviews(name: str, limit: int, timeout: float) -> list:
    company = _jb_company(name, timeout)
    if company is None:
        return []
    rows = _jb_newest(company["raw"]["id"], limit, timeout)
    return [item for item in (_jb_review(kind, row, company) for kind, row in rows) if item][:limit]


def _jb_by_id(company_id: str, timeout: float) -> list:
    """Reviews of a company page URL: the id is in the path, the name comes back with them."""
    rows = _jb_newest(company_id, _JB_MAX_ITEMS, timeout)
    name = next((str(row.get("companyName") or "").strip() for _, row in rows if row.get("companyName")), "")
    company = {"title": name or company_id, "url": f"{_JB_SITE}/sr/it-company/{company_id}"}
    return [item for item in (_jb_review(kind, row, company) for kind, row in rows) if item]


# ------------------------------------------------------------------ #
# Channel
# ------------------------------------------------------------------ #

def _sources(value) -> Tuple[str, ...]:
    text = str(value or "").strip().lower()
    if not text:
        return _SOURCES
    if text not in _SOURCES:
        raise ReachError(BAD_INPUT, f"source must be one of: {', '.join(_SOURCES)}")
    return (text,)


def _hw_page_of(url: str):
    try:
        parts = urlsplit(url)
    except ValueError:
        return None
    if not host_matches(url, "helloworld.rs"):
        return None
    match = _HW_PAGE_RE.match(parts.path)
    return match.groups() if match else None


def _jb_page_of(url: str):
    try:
        parts = urlsplit(url)
    except ValueError:
        return None
    if not host_matches(url, "joberty.com"):
        return None
    match = _JB_PAGE_RE.match(parts.path)
    return match.groups() if match else None


def _required(company) -> str:
    name = str(company or "").strip()
    if not name:
        raise ReachError(BAD_INPUT, "company is required")
    return name


class PoslodavacChannel(Channel):
    name = "poslodavac"
    description = (
        "Employer reviews and interview experiences — HelloWorld.rs and Joberty: "
        "what employees and candidates say about a company"
    )

    level = "default"
    actions = (
        Action(
            "reviews",
            "Employee reviews and interview experiences of one company, from both sites",
            (
                Param("company", "company name, e.g. Endava, Vega IT, HTEC"),
                Param("source", "helloworld | joberty (default both)", required=False),
                Param("limit", "max reviews in total (default 10)", required=False, type=int, default=10),
            ),
            (("helloworld+joberty", "_reviews"),),
            live_test={"company": "Endava", "limit": 3},
            timeout=45,
        ),
        Action(
            "search",
            "Find a company on HelloWorld.rs and Joberty, with its rating and review count",
            (
                Param("company", "company name or part of it"),
                Param("limit", "max companies (default 10)", required=False, type=int, default=10),
            ),
            (("helloworld+joberty", "_search"),),
            live_test={"company": "Endava"},
            timeout=45,
        ),
        Action(
            "read",
            "Read the reviews of a company page (as returned by search) or one page of them",
            (Param("target", "helloworld.rs/kompanija/... or joberty.com/sr/it-company/... URL"),),
            (("sites", "_read"),),
            live_test={"target": "https://www.helloworld.rs/kompanija/Endava/36/utisci"},
            public_web=("helloworld.rs",),
            timeout=45,
        ),
    )

    def can_handle(self, url: str) -> bool:
        return bool(_hw_page_of(url) or _jb_page_of(url))

    # ------------------------------------------------------------------ #
    # Unified entry backends
    # ------------------------------------------------------------------ #

    def _reviews(self, *, company: str, source: Optional[str], limit: int, timeout: float) -> list:
        name = _required(company)
        picked = _sources(source)
        share = -(-limit // len(picked))  # the limit is split evenly over the sites
        items, errors = [], []
        for site in picked:
            try:
                found = _hw_reviews(name, share, timeout) if site == "helloworld" else _jb_reviews(
                    name, share, timeout)
            except ReachError as exc:
                if exc.code != NOT_FOUND:  # a site that lost the page is not a missing company
                    errors.append(exc)
                continue
            items.extend(found)
        if items:
            return items[:limit]
        if errors:
            raise errors[0]
        raise ReachError(
            NOT_FOUND, f"No reviews of {name} on {' or '.join(picked)}",
            hint="Try the name as the site spells it; `search` lists the companies both sites know.",
        )

    def _search(self, *, company: str, limit: int, timeout: float) -> list:
        name = _required(company)
        items, errors = [], []
        for site in _SOURCES:
            try:
                if site == "helloworld":
                    found = _hw_companies(_fetch(f"{_HW_SEARCH}?{urlencode({'q': name})}", timeout),
                                          limit)
                else:
                    found = _jb_companies(name, limit, timeout)
            except ReachError as exc:
                errors.append(exc)
                continue
            items.extend(found)
        if not items:
            raise errors[0] if errors else ReachError(
                NOT_FOUND, f"No company named {name} on {' or '.join(_SOURCES)}",
                hint="Try a shorter name, or the spelling the site uses.")
        return _ranked(items, name)[:limit]

    def _read(self, *, target: str, timeout: float) -> list:
        try:
            url = normalize_public_http_url(target)
        except ValueError:
            raise ReachError(BAD_INPUT, "target must be a public http(s) URL") from None
        helloworld = _hw_page_of(url)
        if helloworld:
            slug, company_id, offset = helloworld
            offset = _int(offset) or 0
            page = f"{_HW_BASE}/kompanija/{slug}/{company_id}/utisci" + (f"/{offset}" if offset else "")
            html_text = _fetch(page, timeout)
            items = _hw_cards(html_text, _hw_page_name(html_text, slug.replace("-", " ")), page)
        else:
            joberty = _jb_page_of(url)
            if not joberty:
                raise ReachError(BAD_INPUT, "Expected a helloworld.rs/kompanija/<company>/<id> or a "
                                            "joberty.com/sr/it-company/<id>/<company> URL")
            items = _jb_by_id(joberty[0], timeout)
        if not items:
            raise ReachError(NOT_FOUND, f"No reviews on {url}")
        return items
