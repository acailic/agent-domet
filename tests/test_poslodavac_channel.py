# -*- coding: utf-8 -*-
"""Dedicated tests for the ``poslodavac`` channel (HelloWorld.rs HTML, Joberty JSON).

The fixtures copy the markup and JSON shapes of 2026-12-21; ``_fetch`` and
``_fetch_json`` are stubbed per URL. The live smoke test is
``agent-reach check poslodavac --text``.
"""

from urllib.parse import parse_qs, urlsplit

import pytest

from agent_reach.channels import ALL_CHANNELS, poslodavac
from agent_reach.channels.poslodavac import PoslodavacChannel
from agent_reach.runtime.cli import find_action
from agent_reach.runtime.dispatch import run_action
from agent_reach.runtime.result import BAD_INPUT, NOT_FOUND, UPSTREAM_BROKEN, ReachError

UTISCI = "https://www.helloworld.rs/kompanija/Endava/36/utisci"
JB_PAGE = "https://www.joberty.com/sr/it-company/37/endava-serbia/overview"


# ------------------------------------------------------------------ #
# HelloWorld.rs pages, in the site's own markup
# ------------------------------------------------------------------ #

def _tag(text, icon="thumbs-up"):
    return (f'\n<span class="tag lowercase w-auto tag-primary tag-sm  "\n    >\n'
            f'    <span class="">{text} </span>\n\n'
            f'            <span><i class="las la-{icon} text-md"></i></span>\n    </span>')


def _section(title, body):
    return (f'\n        <div class="pb-6">\n'
            f'            <h4 class="font-semibold text-md !leading-none pb-2">{title}</h4>\n'
            f'            {body}\n        </div>\n')


def _card(review_id, *, kind="Iskustvo", date="20.09.2026", tags=(), position="Mobile developer",
          facts="                Prethodno zaposlen/a na neodređeno 2-4 godine\n",
          facts_class="lowercase opacity-90 mt-2", sections=(), helpful=0):
    return f'''
    <div class="pb-6 relative">
        <div class="card hover:opacity-100 relative p-0" >
            <div class="bg-blue-800 text-white inline-flex">
        <div class="text-xs flex items-center gap-2">
                                    <span class=" inline-flex text-xs font-medium uppercase tracking-wider text-center ">{kind}</span>
        </div>
    </div>

            <div class="p-6">
            <div style="color:gray" class="pb-6 md:flex md:items-center gap-2">
            <div class="flex items-center">
                <i class="las la-calendar text-xl"></i>
                <span class="text-sm">{date}</span>
            </div>
                    </div>
        <div class="pb-6">
{"".join(tags)}                </div>

        <div class="pb-6">
        <h3 class="font-semibold text-xl !leading-none">{position}</h3>
                    <div class="flex flex-wrap text-xs leading-relaxed md:leading-none {facts_class}">
                {facts}
            </div>
        </div>
{"".join(sections)}
        <div class="flex items-center">
            <span class="text-sm">Korisno?</span>
            <button class="btn-icon __upvote" data-review-id="{review_id}">
                <i class="las la-thumbs-up text-xl "></i>
        </button>
            <span class="__review-helpful-count" data-id="{review_id}">{helpful}</span>
        </div>
            </div>
        </div>
    </div>
    '''


REVIEW = _card(
    "722776", tags=(_tag("5", "star"), _tag("Preporučuje")), helpful=3,
    sections=(
        _section("Pozitivno", '<p class="text-sm">Super kolege i timovi.\nOvo zavisi od projekta.</p>'),
        _section("Zamerke", "<p>Spare povišice.</p>"),
        _section("Tehnologije", '<div class="flex"><span class="tag tag-xs"><span class="">iOS </span></span>\n'
                                '<span class="tag tag-xs"><span class="">Ionic </span></span></div>'),
    ),
)
INTERVIEW = _card(
    "319220", kind="Intervju", date="26.11.2025", position="BE developer",
    tags=(_tag("Pozitivno iskustvo"),),
    facts='\n<p class="after:content-[\'·\']">Bez ponude za posao</p>\n'
          '<p class="after:content-[\'·\']">Intervju srednje težine</p>\n',
    facts_class="lowercase mt-2 opacity-75",
    sections=(_section("Kako je izgledao proces", '<div class="text-sm">Dobio sam preporuku iz iste firme.</div>'),),
)
NO_RATING = _card("719034", date="07.10.2025", position="QA Engineer", helpful=1)
ARCHIVED = _card(
    "591021", kind="Arhiva | Iskustvo", date="04.12.2023", tags=(_tag("4", "star"), _tag("Ne preporučuje")),
    position="Senior Development Lead", helpful=17,
    sections=(_section("Odgovor kompanije", "<p>Hvala na iskrenom utisku.</p>"),),
)


def _page(*cards):
    return ('<html><head><meta property="og:title" content="Endava - Iskustva o radu i sa intervjua | HelloWorld.rs">'
            '</head><body><div class="premium-section"><div class="__insider-reviews">'
            + "".join(cards) + '<div class="__pagination"></div></div></body></html>')


def _company_card(slug, company_id, name, rating, count):
    return f'''
                        <script>
                    gaEventData.companyList_{company_id} = {{"hw_company_name":"{name}"}};
                        </script>
<div class="relative bg-white dark:bg-gray-800 rounded-lg shadow-md overflow-hidden">
    <div class="relative flex flex-col items-center gap-6 pt-6 pb-4 h-full">
        <a href="/kompanija/{slug}/{company_id}" class="absolute inset-0"></a>
        <div class="relative w-24 h-24 dark:bg-white dark:rounded dark:p-2">
                        <a data-company-id="{company_id}" class="__ga4_company_card_logo block hover:opacity-75" href="/kompanija/{slug}/{company_id}">
                <div class="relative bg-cover bg-center h-[96px] lazy" data-bg="/public/files/_thumbnail/company/{company_id}/100x100/thumb.png"></div>
                                                </a>
        </div>
        <div class="flex flex-col items-center flex-grow gap-2">
                        <div class="text-blue-800 text-sm flex items-center gap-2 ">
                <div id="{company_id}" class="space-y-2">
    <div class="flex items-center gap-2">
                    <div class="bg-gray-500 inline-flex items-center justify-center gap-1 pl-3 pr-2.5 py-1.5 rounded-full">
                <span class="text-sm text-white leading-none">{rating}</span>
                <i class="las la-star text-lg text-yellow-500 !leading-none"></i>
            </div>
        </div>
</div>            </div>
            <a href="/kompanija/{slug}/{company_id}" data-company-id="{company_id}" class="__ga4_company_card_title block">
                <h3 class="text-center px-8 font-medium leading-normal hover:opacity-75">{name}</h3>
            </a>
        </div>
        <div class="relative flex flex-col items-center gap-4">
            <div>
                                                    <a href="#" class="btn __login-company-follow">Prati</a>
                                            </div>
            <div class="flex min-h-[50px]">
                                                    <a href="/kompanija/{slug}/{company_id}/utisci" data-company-id="{company_id}" class="__ga4_company_card_reviews flex flex-col items-center gap-1 px-4 py-2 hover:opacity-75">
                        <span class="inline-flex leading-none font-medium">{count}</span>
                        <span class="text-sm font-medium opacity-50">Iskustva</span>
                    </a>
            </div>
        </div>
    </div>
</div>'''


def _search_page(*cards):
    return ('<html><body><div class="grid __results-holder">' + "".join(cards) +
            '<div class="__pagination"></div></div></body></html>')


# ------------------------------------------------------------------ #
# Joberty JSON
# ------------------------------------------------------------------ #

def _jb_company(company_id, name, url_name, rate, count, city="Belgrade (Serbia)", offices=("Belgrade (Serbia)",)):
    return {"id": company_id, "name": name, "rate": rate, "reviewCount": count, "companyUrlName": url_name,
            "industry": "Software Outsourcing", "city": city, "offices": list(offices), "employeeNumber": "501-1000",
            "website": "https://www.endava.com/", "logo": "<png>", "coverImage": "<jpg>"}


def _jb_review(review_id, position, rate, created=1659095900551, **extra):
    return {"id": review_id, "workPosition": position, "engagement": "Full-time", "employee": "FORMER",
            "year": 2022, "title": "Drzavni posao", "prosText": "- Pozitivna atmosfera",
            "consText": "- Menadzment", "rate": rate, "created": created, "useful": 6,
            "companyId": 37, "companyName": "Endava Serbia", "editable": False,
            "location": "Belgrade (Serbia)", "trusted": False, **extra}


def _jb_interview(review_id, position, **extra):
    return {"id": review_id, "workPosition": position, "year": 2025, "title": "Najbolje iskustvo",
            "hrInterview": "Kratak razgovor sa HR-om.", "technicalInterview": "Dva seniora, zadaci iz Jave.",
            "interviewDuration": 2, "jobOffer": "ACCEPTED", "rate": 5.0, "created": 1747997890855,
            "useful": 2, "companyResponse": "Hvala ti na podeljenom iskustvu.", "companyId": 37,
            "companyName": "Endava Serbia", "interviewDifficultyLevel": "EASY",
            "location": "Belgrade (Serbia)", "questions": ["Šta je DI?", {"not": "a string"}],
            "trusted": False, **extra}


def _jb_culture(review_id, position, rate, **extra):
    return {"id": review_id, "workPosition": position, "engagement": "Full-time", "employee": "CURRENT",
            "year": 0, "title": "Dobri ljudi", "prosText": "Trude se da podstiču učenje.",
            "consText": "Korisnik nije naveo loše strane kompanije.", "rate": rate,
            "created": 1700683352693, "companyId": 37, "companyName": "Endava Serbia",
            "location": "Belgrade (Serbia)", "advice": "Nastavite tako.", "workLocation": "REMOTE",
            "trusted": False, **extra}


def _jb_salary(review_id, position, salary, **extra):
    return {"id": review_id, "workPosition": position, "engagement": "Full-time", "employee": "CURRENT",
            "year": 0, "title": "Solidno", "prosText": "Fleksibilno radno vreme.", "consText": "Stagnacija.",
            "salary": salary, "salaryFair": "NO", "cashBonus": 0.0, "rate": 3.0,
            "created": 1773652105172, "companyId": 37, "companyName": "Endava Serbia",
            "location": "Belgrade (Serbia)", "benefits": ["HEALTH", "WORK_FROM_HOME"],
            "programLanguage": "Java", "yearOfExperience": "4-6", "trusted": False, "currency": "EUR",
            "salaryType": "NET", **extra}


COMPANIES = [
    # The same company is listed once per country on Joberty; "Endava" alone is not the Serbian one.
    _jb_company(9000, "Endava", "endava", 3.6, 67, "Berlin (Germany)", ("Skopje (North Macedonia)",)),
    _jb_company(37, "Endava Serbia", "endava-serbia", 4.3, 276),
    _jb_company(4527, "Endava Croatia (ex FIVE)", "endava-croatia-(ex-five)", 3.9, 96, "Zagreb (Croatia)", ()),
    _jb_company(7738, "Endava Romania", "endava-romania", 4.0, 236, "Bucharest (Romania)", ()),
]
REVIEWS = {
    "COMPANY_REVIEW": [_jb_review(11, "Junior Developer", 2.8), _jb_review(12, "QA Engineer", 4.0)],
    "INTERVIEW_REVIEW": [_jb_interview(71, "Internship Software Developer"),
                         _jb_interview(72, "Internship Test Engineer", jobOffer="NO_OFFER",
                                       interviewDifficultyLevel="HARD")],
    "CULTURE_TEAM_REVIEW": [_jb_culture(81, "Backend Developer", 5.0),
                            _jb_culture(82, "Frontend Developer", 2.8)],
    "SALARY_REVIEW": [_jb_salary(91, "Software Engineer", 1650.0)],
}


def _site(hw_search=None, hw_pages=None, jb_companies=None, jb_reviews=None):
    """Stand-ins for both fetchers: answers by URL and records every request."""
    calls = []

    def fetch(url, timeout):
        calls.append(("html", url))
        if "/kompanije?" in url:
            if isinstance(hw_search, Exception):
                raise hw_search
            return hw_search if hw_search is not None else _search_page()
        if isinstance(hw_pages, Exception):
            raise hw_pages
        offset = url.rsplit("/", 1)[-1]
        return (hw_pages or {})[offset if offset.isdigit() else "0"]

    def fetch_json(url, timeout):
        calls.append(("json", url))
        if "/companies/all?" in url:
            if isinstance(jb_companies, Exception):
                raise jb_companies
            rows = COMPANIES if jb_companies is None else jb_companies
            return {"totalPage": 1, "totalElements": len(rows), "items": rows}
        if isinstance(jb_reviews, Exception):
            raise jb_reviews
        # One request per review type; a type nobody reviewed answers an empty list.
        rows = REVIEWS if jb_reviews is None else jb_reviews
        found = rows.get(parse_qs(urlsplit(url).query)["reviewType"][0], [])
        if isinstance(found, Exception):
            raise found
        return {"totalPage": 1, "totalElements": len(found), "items": found}

    return fetch, fetch_json, calls


def _patch(monkeypatch, site):
    fetch, fetch_json, calls = site
    monkeypatch.setattr(poslodavac, "_fetch", fetch)
    monkeypatch.setattr(poslodavac, "_fetch_json", fetch_json)
    return calls


BOTH = dict(hw_search=_search_page(_company_card("Endava", 36, "Endava", "3.1", 132)),
            hw_pages={"0": _page(REVIEW, INTERVIEW, NO_RATING, ARCHIVED)})


# ------------------------------------------------------------------ #
# reviews
# ------------------------------------------------------------------ #

def test_reviews_merges_both_sites_and_splits_the_limit(monkeypatch):
    calls = _patch(monkeypatch, _site(**BOTH))
    out = run_action(PoslodavacChannel(), "reviews", {"company": " Endava "})
    assert out["ok"] is True and out["backend"] == "helloworld+joberty"
    # Half the limit each: one HelloWorld page, then Joberty type by type (two reviews each).
    assert [item["raw"]["source"] for item in out["items"]] == ["helloworld"] * 4 + ["joberty"] * 5
    assert calls == [
        ("html", "https://www.helloworld.rs/kompanije?q=Endava"),
        ("html", UTISCI),
        ("json", "https://backend.joberty.com/api/v1/companies/all?search=Endava&page=0&pageSize=5"),
        ("json", "https://backend.joberty.com/api/v1/companies/37/reviews?reviewType=COMPANY_REVIEW&page=0&p=2&l=ALL"),
        ("json", "https://backend.joberty.com/api/v1/companies/37/reviews?reviewType=INTERVIEW_REVIEW&page=0&p=2&l=ALL"),
        ("json", "https://backend.joberty.com/api/v1/companies/37/reviews?reviewType=CULTURE_TEAM_REVIEW&page=0&p=2&l=ALL"),
    ]
    assert [item["raw"]["id"] for item in out["items"]] == ["722776", "319220", "719034", "591021",
                                                            11, 12, 71, 72, 81]


def test_source_keeps_one_site(monkeypatch):
    calls = _patch(monkeypatch, _site(**BOTH))
    only_joberty = run_action(PoslodavacChannel(), "reviews", {"company": "Endava", "source": "joberty", "limit": 4})
    assert only_joberty["ok"] and [item["raw"]["id"] for item in only_joberty["items"]] == [11, 12, 71, 72]
    assert all(kind == "json" for kind, _ in calls)
    assert len(calls) == 3  # the company lookup and two review types
    calls.clear()
    only_helloworld = run_action(PoslodavacChannel(), "reviews", {"company": "Endava", "source": "HELLOWORLD"})
    assert only_helloworld["ok"] and len(only_helloworld["items"]) == 4
    assert calls == [("html", "https://www.helloworld.rs/kompanije?q=Endava"), ("html", UTISCI)]


def test_a_company_only_one_site_knows_is_still_answered(monkeypatch):
    calls = _patch(monkeypatch, _site(**{**BOTH, "hw_search": _search_page()}))
    out = run_action(PoslodavacChannel(), "reviews", {"company": "Endava"})
    assert out["ok"] and {item["raw"]["source"] for item in out["items"]} == {"joberty"}
    assert len(out["items"]) == 5 and UTISCI not in [url for _, url in calls]
    calls = _patch(monkeypatch, _site(**{**BOTH, "jb_companies": []}))
    out = run_action(PoslodavacChannel(), "reviews", {"company": "Endava"})
    assert out["ok"] and {item["raw"]["source"] for item in out["items"]} == {"helloworld"}
    calls = _patch(monkeypatch, _site(hw_search=_search_page(), jb_companies=[]))
    out = run_action(PoslodavacChannel(), "reviews", {"company": "Nobody"})
    assert out["error"]["code"] == NOT_FOUND and "spells it" in out["error"]["hint"]
    assert [url for kind, url in calls] == ["https://www.helloworld.rs/kompanije?q=Nobody",
                                            "https://backend.joberty.com/api/v1/companies/all?search=Nobody&page=0&pageSize=5"]
    # A site that only has companies with a vaguely similar name does not know it either.
    calls = _patch(monkeypatch, _site(hw_search=_search_page(), jb_companies=COMPANIES[1:]))
    out = run_action(PoslodavacChannel(), "reviews", {"company": "Nobody"})
    assert out["error"]["code"] == NOT_FOUND
    assert not [url for kind, url in calls if "/reviews?" in url]


def test_one_site_failing_does_not_hide_the_other(monkeypatch):
    _patch(monkeypatch, _site(**{**BOTH, "hw_search": ReachError(UPSTREAM_BROKEN, "HTTP 500")}))
    out = run_action(PoslodavacChannel(), "reviews", {"company": "Endava"}, only_backend="helloworld+joberty")
    assert out["ok"] and {item["raw"]["source"] for item in out["items"]} == {"joberty"}
    _patch(monkeypatch, _site(hw_search=ReachError(UPSTREAM_BROKEN, "HTTP 500"), hw_pages=None,
                              jb_companies=ReachError(UPSTREAM_BROKEN, "HTTP 502")))
    out = run_action(PoslodavacChannel(), "reviews", {"company": "Endava"},
                     only_backend="helloworld+joberty")
    # When nothing came back, the real failure is reported, not a missing company.
    assert out["error"]["code"] == UPSTREAM_BROKEN and out["error"]["message"] == "HTTP 500"
    _patch(monkeypatch, _site(jb_companies=ReachError(UPSTREAM_BROKEN, "HTTP 502")))
    out = run_action(PoslodavacChannel(), "reviews", {"company": "Endava", "source": "joberty"},
                     only_backend="helloworld+joberty")
    assert out["error"]["code"] == UPSTREAM_BROKEN and out["error"]["message"] == "HTTP 502"


def test_helloworld_review_and_interview_cards(monkeypatch):
    _patch(monkeypatch, _site(**BOTH))
    items = run_action(PoslodavacChannel(), "reviews", {"company": "Endava", "source": "helloworld"})["items"]
    review, interview, plain, archived = items
    assert review == {
        "title": "Endava — Mobile developer (5/5)", "url": UTISCI, "author": None,
        "published_at": "2026-09-20",
        "text": "Review · Prethodno zaposlen/a na neodređeno 2-4 godine\nRating: 5/5\nRecommends: yes\n"
                "Pros: Super kolege i timovi.\nOvo zavisi od projekta.\nCons: Spare povišice.\n"
                "Technologies: iOS Ionic",
        "raw": {"source": "helloworld", "id": "722776", "company": "Endava", "kind": "review",
                "archived": None, "rating": 5.0, "scale": 5, "recommends": True, "impression": None,
                "position": "Mobile developer",
                "employment": "Prethodno zaposlen/a na neodređeno 2-4 godine", "helpful": 3,
                "technologies": "iOS Ionic"},
    }
    assert interview["title"] == "Endava — BE developer (interview)"
    assert interview["text"] == ("Interview · Bez ponude za posao · Intervju srednje težine\n"
                                 "Impression: Pozitivno iskustvo\n"
                                 "Interview process: Dobio sam preporuku iz iste firme.")
    assert interview["raw"]["kind"] == "interview" and interview["raw"]["rating"] is None
    assert interview["raw"]["recommends"] is None and interview["raw"]["impression"] == "Pozitivno iskustvo"
    # A card without a rating still gets a recommendation-free line and a date.
    assert plain["title"] == "Endava — QA Engineer" and plain["published_at"] == "2025-10-07"
    assert plain["text"] == "Review · Prethodno zaposlen/a na neodređeno 2-4 godine"
    assert archived["title"] == "Endava — Senior Development Lead (4/5)"
    assert archived["raw"]["archived"] is True and archived["raw"]["recommends"] is False
    assert archived["raw"]["helpful"] == 17
    assert archived["text"].startswith("Review · archived · Prethodno zaposlen/a") and "\nCompany reply: Hvala na iskrenom utisku." in archived["text"]
    assert archived["published_at"] == "2023-12-04"


def test_helloworld_follows_the_offset_pages_up_to_three(monkeypatch):
    full = _page(*[_card(str(n), position=f"Role {n}") for n in range(10)])
    calls = _patch(monkeypatch, _site(**{**BOTH, "hw_pages": {"0": full, "10": full, "20": full}}))
    items = run_action(PoslodavacChannel(), "reviews",
                       {"company": "Endava", "source": "helloworld", "limit": 25})["items"]
    assert calls[1:] == [("html", UTISCI), ("html", UTISCI + "/10"), ("html", UTISCI + "/20")]
    assert len(items) == 25
    # A page that comes back short is the last one.
    calls = _patch(monkeypatch, _site(**{**BOTH, "hw_pages": {"0": full, "10": _page(REVIEW)}}))
    items = run_action(PoslodavacChannel(), "reviews",
                       {"company": "Endava", "source": "helloworld", "limit": 30})["items"]
    assert [url for _, url in calls] == ["https://www.helloworld.rs/kompanije?q=Endava", UTISCI, UTISCI + "/10"]
    assert len(items) == 11


def review_calls(calls):
    return [url for kind, url in calls if "/reviews?" in url]


def test_joberty_reads_the_two_newest_reviews_of_every_type(monkeypatch):
    calls = _patch(monkeypatch, _site(**BOTH))
    items = run_action(PoslodavacChannel(), "reviews", {"company": "Endava", "source": "joberty", "limit": 5})["items"]
    assert [item["raw"]["id"] for item in items] == [11, 12, 71, 72, 81]
    assert len(review_calls(calls)) == 3
    company, interview = items[0], items[2]
    assert company == {
        "title": "Endava Serbia — Junior Developer (2.8/5)", "url": JB_PAGE, "author": None,
        "published_at": "2022-07-29",
        "text": "Full-time · former employee · 2022 · Belgrade (Serbia)\nDrzavni posao\nRating: 2.8/5\n"
                "Pros: - Pozitivna atmosfera\nCons: - Menadzment",
        "raw": {"source": "joberty", "id": 11, "company": "Endava Serbia", "review_type": "company",
                "rating": 2.8, "scale": 5, "position": "Junior Developer", "employment": "FORMER",
                "location": "Belgrade (Serbia)", "helpful": 6, "verified": False},
    }
    assert interview["title"] == "Endava Serbia — Internship Software Developer (5/5) (interview)"
    assert interview["text"] == (
        "2025 · Belgrade (Serbia)\nNajbolje iskustvo\nRating: 5/5\n"
        "HR interview: Kratak razgovor sa HR-om.\nTechnical interview: Dva seniora, zadaci iz Jave.\n"
        "Company reply: Hvala ti na podeljenom iskustvu.\nDifficulty: easy\nOffer: accepted\n"
        "Questions: Šta je DI?")
    assert interview["raw"]["difficulty"] == "EASY" and interview["raw"]["offer"] == "ACCEPTED"
    assert interview["published_at"] == "2025-05-23"
    assert "Difficulty: hard" in items[3]["text"] and "Offer: no offer" in items[3]["text"]


def test_culture_and_salary_reviews_show_what_their_type_adds(monkeypatch):
    _patch(monkeypatch, _site(**BOTH))
    items = run_action(PoslodavacChannel(), "reviews",
                       {"company": "Endava", "source": "joberty", "limit": 9})["items"]
    culture, salary = items[4], items[6]
    assert culture["title"] == "Endava Serbia — Backend Developer (5/5)"
    assert culture["text"] == (
        "Full-time · current employee · Belgrade (Serbia)\nDobri ljudi\nRating: 5/5\n"
        "Pros: Trude se da podstiču učenje.\nCons: Korisnik nije naveo loše strane kompanije.\n"
        "Advice to management: Nastavite tako.\nWork location: remote")
    assert culture["raw"]["work_location"] == "REMOTE"
    assert salary["title"] == "Endava Serbia — Software Engineer (3/5)"
    assert salary["text"] == (
        "Full-time · current employee · Belgrade (Serbia)\nSolidno\nRating: 3/5\n"
        "Pros: Fleksibilno radno vreme.\nCons: Stagnacija.\nSalary: 1650 EUR (net)\nFair: no\n"
        "Experience: 4-6 years\nLanguage: Java\nBenefits: health, work from home")
    assert salary["raw"]["salary"] == 1650.0 and salary["raw"]["currency"] == "EUR"
    assert salary["raw"]["salary_type"] == "NET" and salary["raw"]["experience"] == "4-6"


def test_a_failing_or_repeated_review_type_does_not_lose_the_rest(monkeypatch):
    # A type that fails after others were read only adds nothing.
    calls = _patch(monkeypatch, _site(**{**BOTH, "jb_reviews": {
        **REVIEWS, "INTERVIEW_REVIEW": ReachError(UPSTREAM_BROKEN, "HTTP 502")}}))
    items = run_action(PoslodavacChannel(), "reviews", {"company": "Endava", "source": "joberty"})["items"]
    assert [item["raw"]["id"] for item in items] == [11, 12]
    assert len(review_calls(calls)) == 2
    # The first type failing is a real failure of the site.
    _patch(monkeypatch, _site(**{**BOTH, "jb_reviews": {
        **REVIEWS, "COMPANY_REVIEW": ReachError(UPSTREAM_BROKEN, "HTTP 502")}}))
    out = run_action(PoslodavacChannel(), "reviews", {"company": "Endava", "source": "joberty"},
                     only_backend="helloworld+joberty")
    assert out["error"]["code"] == UPSTREAM_BROKEN and out["error"]["message"] == "HTTP 502"
    # The same review listed under two types is shown once.
    again = _jb_interview(11, "Internship Software Developer")
    _patch(monkeypatch, _site(**{**BOTH, "jb_reviews": {**REVIEWS, "INTERVIEW_REVIEW": [again, _jb_interview(72, "X")]}}))
    items = run_action(PoslodavacChannel(), "reviews", {"company": "Endava", "source": "joberty", "limit": 4},
                       only_backend="helloworld+joberty")["items"]
    assert [item["raw"]["id"] for item in items] == [11, 12, 72, 81]


# ------------------------------------------------------------------ #
# search
# ------------------------------------------------------------------ #

def test_search_merges_both_sites_and_ranks_the_closest_companies_first(monkeypatch):
    calls = _patch(monkeypatch, _site(**BOTH))
    items = run_action(PoslodavacChannel(), "search", {"company": "endava serbia"})["items"]
    # Serbian entries first, then the closest name, then the most reviewed.
    assert [(item["raw"]["source"], item["raw"]["name"]) for item in items] == [
        ("joberty", "Endava Serbia"), ("helloworld", "Endava"), ("joberty", "Endava"),
        ("joberty", "Endava Romania"), ("joberty", "Endava Croatia (ex FIVE)"),
    ]
    assert calls[0] == ("html", "https://www.helloworld.rs/kompanije?q=endava+serbia")
    assert calls[1] == ("json", "https://backend.joberty.com/api/v1/companies/all?search=endava+serbia&page=0&pageSize=10")
    helloworld, joberty = items[1], items[0]
    assert helloworld["title"] == "Endava" and helloworld["text"] == "rating 3.1/5 | 132 reviews"
    assert helloworld["url"] == "https://www.helloworld.rs/kompanija/Endava/36"
    assert helloworld["raw"] == {"source": "helloworld", "name": "Endava", "id": "36", "slug": "Endava",
                                 "rating": 3.1, "reviews": 132, "reviews_url": UTISCI, "serbia": True}
    assert joberty["url"] == JB_PAGE
    assert joberty["text"] == ("rating 4.3/5 | 276 reviews | Software Outsourcing | Belgrade (Serbia) | "
                               "501-1000")
    assert joberty["raw"]["reviews"] == 276 and joberty["raw"]["employees"] == "501-1000"
    assert joberty["raw"]["serbia"] is True and items[2]["raw"]["serbia"] is False
    # A bare "Endava" means the Serbian company before Joberty's entry for the same name abroad.
    short = run_action(PoslodavacChannel(), "search", {"company": "Endava", "limit": 3})["items"]
    assert [(item["raw"]["source"], item["raw"]["name"]) for item in short] == [
        ("helloworld", "Endava"), ("joberty", "Endava Serbia"), ("joberty", "Endava")]


def test_reviews_of_a_bare_company_name_read_the_serbian_entry(monkeypatch):
    calls = _patch(monkeypatch, _site(**BOTH))
    run_action(PoslodavacChannel(), "reviews", {"company": "Endava", "source": "joberty", "limit": 2})
    assert all("/companies/37/reviews?" in url for url in review_calls(calls))


def test_search_reports_a_missing_company_and_survives_one_site_down(monkeypatch):
    _patch(monkeypatch, _site(hw_search=_search_page(), jb_companies=[]))
    out = run_action(PoslodavacChannel(), "search", {"company": "Nobody"})
    assert out["error"]["code"] == NOT_FOUND
    _patch(monkeypatch, _site(hw_search=ReachError(UPSTREAM_BROKEN, "HTTP 500")))
    out = run_action(PoslodavacChannel(), "search", {"company": "Endava"})
    assert out["ok"] and {item["raw"]["source"] for item in out["items"]} == {"joberty"}
    _patch(monkeypatch, _site(**{**BOTH, "jb_companies": ReachError(UPSTREAM_BROKEN, "HTTP 502")}))
    out = run_action(PoslodavacChannel(), "search", {"company": "Endava"})
    assert out["ok"] and {item["raw"]["source"] for item in out["items"]} == {"helloworld"}


# ------------------------------------------------------------------ #
# read
# ------------------------------------------------------------------ #

def test_read_helloworld_pages(monkeypatch):
    calls = _patch(monkeypatch, _site(**{**BOTH, "hw_pages": {"0": _page(REVIEW), "10": _page(ARCHIVED)}}))
    out = run_action(PoslodavacChannel(), "read", {"target": UTISCI + "?utm_source=x"})
    assert out["ok"] and out["backend"] == "sites"
    assert out["items"][0]["raw"]["company"] == "Endava" and out["items"][0]["url"] == UTISCI
    second = run_action(PoslodavacChannel(), "read", {"target": UTISCI + "/10"})["items"][0]
    assert second["raw"]["id"] == "591021" and second["url"] == UTISCI + "/10"
    # The company page has no reviews of its own; it answers with its first reviews page.
    calls.clear()
    first = run_action(PoslodavacChannel(), "read", {"target": "https://www.helloworld.rs/kompanija/Endava/36"})["items"][0]
    assert first["raw"]["id"] == "722776" and calls == [("html", UTISCI)]


def test_read_joberty_company_pages(monkeypatch):
    calls = _patch(monkeypatch, _site(**BOTH))
    items = run_action(PoslodavacChannel(), "read", {"target": JB_PAGE})["items"]
    assert [item["raw"]["id"] for item in items] == [11, 12, 71, 72, 81, 82, 91]
    assert {item["url"] for item in items} == {"https://www.joberty.com/sr/it-company/37"}
    # Every type is asked once, the two that nobody reviewed too.
    assert len(review_calls(calls)) == 6
    assert all(url.startswith("https://backend.joberty.com/api/v1/companies/37/reviews?")
               for _, url in calls)
    assert run_action(PoslodavacChannel(), "read", {"target": "https://www.joberty.com/sr/it-company/37/endava-serbia/interview"})["ok"]


def test_read_of_an_empty_or_changed_page(monkeypatch):
    _patch(monkeypatch, _site(hw_pages={"0": _page()}))
    out = run_action(PoslodavacChannel(), "read", {"target": UTISCI})
    assert out["error"]["code"] == NOT_FOUND
    # No reviews block means the markup changed: retryable, so the dispatcher can try the web route.
    _patch(monkeypatch, _site(hw_pages={"0": "<html><body>A new layout</body></html>"}))
    with pytest.raises(ReachError) as changed:
        PoslodavacChannel()._read(target=UTISCI, timeout=5)
    assert changed.value.code == UPSTREAM_BROKEN


@pytest.mark.parametrize("target", [
    "https://www.helloworld.rs/posao/Conversational-AI-Engineer/CREATEQ/768844",
    "https://www.helloworld.rs/iskustva-o-vasoj-kompaniji/",
    "https://www.helloworld.rs/kompanije?q=Endava",
    "https://www.joberty.com/sr/job/logifuture-rs-doo/information-security-engineer/84006",
    "https://example.com/kompanija/Endava/36/utisci",
    "not a url at all",
])
def test_read_rejects_everything_but_company_pages(target):
    with pytest.raises(ReachError) as refused:
        PoslodavacChannel()._read(target=target, timeout=5)
    assert refused.value.code == BAD_INPUT


@pytest.mark.parametrize(("url", "expected"), [
    (UTISCI, True), (UTISCI + "/10", True), ("https://www.helloworld.rs/kompanija/Endava/36", True),
    (JB_PAGE, True), ("https://www.joberty.com/en/it-company/37/endava-serbia/culture", True),
    ("https://www.helloworld.rs/posao/x/y/1", False),
    ("https://www.joberty.com/sr/job/a/b/1", False), ("https://www.helloworld.rs.evil.test/kompanija/a/1", False),
    ("https://example.com/", False),
])
def test_can_handle_only_company_pages(url, expected):
    assert PoslodavacChannel().can_handle(url) is expected


def test_read_of_a_company_page_is_routed_here_before_joberty_and_helloworld():
    readers = [channel for channel in ALL_CHANNELS if find_action(channel, "read")]
    for url in (UTISCI, JB_PAGE):
        assert next(channel for channel in readers if channel.can_handle(url)).name == "poslodavac"
    # Their own pages still reach the job channels.
    jobs = "https://www.joberty.com/sr/job/logifuture-rs-doo/information-security-engineer/84006"
    assert next(channel for channel in readers if channel.can_handle(jobs)).name == "joberty"


def test_dispatcher_envelope_defaults_and_validation(monkeypatch):
    channel = PoslodavacChannel()
    calls = _patch(monkeypatch, _site(**BOTH))
    for params in ({"company": "Endava", "source": "both"}, {"company": "Endava", "source": "glassdoor"},
                   {"company": "   "}, {"company": "Endava", "limit": 0}, {"company": 5}):
        out = run_action(channel, "reviews", params)
        assert out["error"]["code"] == BAD_INPUT, params
    assert calls == []
    assert run_action(channel, "wages", {"company": "Endava"})["error"]["code"] == BAD_INPUT
    read = next(action for action in channel.actions if action.name == "read")
    assert read.public_web == ("helloworld.rs",)
    assert all(action.live_test and action.timeout for action in channel.actions)
