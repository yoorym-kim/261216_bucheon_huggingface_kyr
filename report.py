"""수집 → 추출 → 후기·사진 분석 → 검증을 차례로 실행해 리포트 하나로 묶는다."""
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field

import collect
import hf
from collect import CollectError, Product
from extract import Extracted, extract
from photos import PhotoReport, compare
from reviews import ReviewReport, analyze
from verify import CONFIRMED, CONFLICT, KNOWLEDGE, PARTIAL, Result, verify


@dataclass
class Report:
    product: Product
    extracted: Extracted
    reviews: ReviewReport
    photos: PhotoReport
    results: list[Result]
    notes: list[str] = field(default_factory=list)


def _seller_photo(p: Product) -> bytes:
    """대표 사진. 직접 올린 경우에는 첫 번째 이미지를 쓴다."""
    if p.image:
        try:
            return collect.load_image(collect._get(p.image, collect.MAX_IMAGE_BYTES)[0]) or b""
        except CollectError:
            return b""
    return p.images[0] if p.images else b""


def run(
    p: Product,
    buyer_photos: list[bytes] = (),
    step: Callable[[str], None] = print,
    extracted: Extracted | None = None,
) -> Report:
    """수집한 상품을 분석한다. 후기나 사진 분석이 실패해도 나머지 결과는 보여준다.

    후기를 더해 다시 분석할 때는 앞서 찾은 extracted를 넘겨 이미지를 또 읽지 않는다.
    """
    notes = list(p.notes)
    uploaded = [img for b in buyer_photos if (img := collect.load_image(b))]

    def read_photos() -> PhotoReport:
        buyers = uploaded + collect.review_photos(p)
        return compare(_seller_photo(p), buyers, f"{p.category} {p.name}") if buyers else PhotoReport()

    if not extracted:
        step("상세 이미지와 설명에서 광고 문구를 찾고 있어요.")
    with ThreadPoolExecutor(3) as pool:
        extracting = None if extracted else pool.submit(extract, p)
        reading = pool.submit(analyze, p.reviews)
        comparing = pool.submit(read_photos)
        extracted = extracted or extracting.result()
        step("구매 후기와 사진을 살펴보고 있어요.")
        try:
            reviews = reading.result()
        except hf.AIError as e:
            reviews = ReviewReport()
            notes.append(f"후기를 분석하지 못했어요. {e}")
        photos = comparing.result()
    step("광고 문구를 근거와 하나씩 맞춰보고 있어요.")
    results = verify(extracted, reviews.topics)
    notes += extracted.notes + reviews.notes + photos.notes
    return Report(p, extracted, reviews, photos, results, list(dict.fromkeys(notes)))


def repeated_complaints(r: Report) -> list[tuple[str, int]]:
    """2명 이상이 말한 불만. 많은 순서."""
    found = [(t, len(v["-"])) for t, v in r.reviews.topics.items() if len(v["-"]) >= 2]
    return sorted(found, key=lambda x: -x[1])


def overview(r: Report) -> dict[str, list[str]]:
    """종합 요약. AI가 새로 쓰지 않고 검증 결과에서 그대로 가져온다."""
    known, caution, check = [], [], []
    if r.extracted.materials:
        known.append("소재와 혼용률")
    for x in r.results:
        if x.verdict in (CONFIRMED, PARTIAL):
            known.append(f"{x.topic}: {x.verdict}")
        elif x.verdict == CONFLICT:
            caution.append(f"{x.topic}: 광고와 다른 정보가 있어요")
        else:
            check.append(f"{x.topic}: {x.verdict}")
    claimed = {x.topic for x in r.results if x.verdict == CONFLICT}
    for topic, count in repeated_complaints(r):
        if topic not in claimed:
            caution.append(f"{topic}: 불만 후기 {count}개")
    if r.reviews.hidden:
        people = len({h["review"] for h in r.reviews.hidden})
        caution.append(f"별점은 높지만 불만이 적힌 후기 {people}개")
    if not r.extracted.materials:
        check.append("소재와 혼용률")
    return {"확인된 정보": known, "주의할 점": caution, "더 확인할 점": check}


def checklist(r: Report) -> list[tuple[str, str]]:
    """구매 전 확인할 사항 (항목, 내용)."""
    topics = [x.topic for x in r.results if x.verdict != CONFIRMED]
    topics += [t for t, v in r.reviews.topics.items() if v["-"] and t not in topics]
    items = []
    for t in topics:
        bad = len(r.reviews.topics.get(t, {}).get("-", []))
        items.append((t, (f"불만 후기가 {bad}개 있어요. " if bad else "") + KNOWLEDGE["topics"][t]["ask"]))
    if not r.extracted.materials:
        items.insert(0, ("소재", "판매처에 겉감과 안감의 혼용률을 문의하기"))
    return items
