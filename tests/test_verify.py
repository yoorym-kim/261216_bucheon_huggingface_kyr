import pytest

import hf
import verify
from extract import TOPICS, Extracted, Section


def made(claims, fibers=None, facts=()):
    ex = Extracted(sections=[Section("S1", "상품 정보 표", "")])
    ex.claims = [{"quote": q, "topic": t, "section": "S1"} for t, q in claims]
    ex.facts = [{"kind": k, "quote": q, "section": "S1"} for k, q in facts]
    if fibers:
        ex.materials = [{"part": "겉감", "quote": "", "section": "S1",
                         "fibers": [{"name": n, "percent": p} for n, p in fibers]}]
    return ex


def voice(n):
    return [{"kind": "구매 후기", "effect": "-", "text": str(i), "source": "", "section": ""} for i in range(n)]


@pytest.fixture
def link(monkeypatch):
    """AI가 돌려줄 연결 결과를 정한다."""
    box = {"links": []}
    monkeypatch.setattr(hf, "ask_json", lambda *a, **k: box)
    return box["links"]


def test_every_topic_has_knowledge():
    assert set(verify.KNOWLEDGE["topics"]) == set(TOPICS)
    for fiber in verify.KNOWLEDGE["fibers"].values():
        assert set(fiber["traits"]) <= set(TOPICS)
        assert all(t["lean"] in "+-0" for t in fiber["traits"].values())


def test_fiber_names():
    names = {"폴리에스테르": "폴리에스터", "Merino Wool": "울", "VISCOSE": "레이온",
             "폴리우레탄(스판)": "스판덱스", "신소재": None}
    assert {n: verify.fiber_name(n) for n in names} == names


def test_material_only_never_confirms(link):
    r = verify.verify(made([("구김", "구김이 적은")], [("폴리에스터", 95), ("레이온", 5)]))[0]
    assert r.verdict == verify.PARTIAL


def test_bad_material_is_not_conflict(link):
    r = verify.verify(made([("보풀", "보풀 걱정 없는")], [("아크릴", 100)]))[0]
    assert r.verdict == verify.LACKING and "거짓이라는 뜻은 아니" in r.caution


def test_unknown_without_any_info(link):
    assert verify.verify(made([("보풀", "보풀 걱정 없는")]))[0].verdict == verify.UNKNOWN


def test_stretch_needs_little_spandex(link):
    r = verify.verify(made([("신축성", "쭉쭉 늘어나는")], [("폴리에스터", 95), ("폴리우레탄", 5)]))[0]
    assert r.verdict == verify.PARTIAL


def test_facts(link):
    claims = [("두께·보온", "도톰한 원단")]
    link.append({"topic": "두께·보온", "fact": "F1", "relation": "contradicts"})
    assert verify.verify(made(claims, facts=[("원단 특성", "두께감: 얇음")]))[0].verdict == verify.CONFLICT
    link[0] = {"topic": "두께·보온", "fact": "F1", "relation": "supports"}
    assert verify.verify(made(claims, facts=[("시험·인증", "보온율 80% 시험 완료")]))[0].verdict == verify.CONFIRMED
    link[0] = {"topic": "두께·보온", "fact": "두께감: 얇음", "relation": "contradicts"}  # 번호 대신 문장
    assert verify.verify(made(claims, facts=[("원단 특성", "두께감: 얇음")]))[0].verdict == verify.CONFLICT
    link[0] = {"topic": "두께·보온", "fact": "F9", "relation": "supports"}  # 없는 번호
    assert verify.verify(made(claims, facts=[("가공", "기모 가공")]))[0].verdict == verify.UNKNOWN


def test_claim_is_not_its_own_evidence(link):
    link.append({"topic": "기타 기능", "fact": "F1", "relation": "supports"})
    ex = made([("기타 기능", "UPF 50 자외선 차단 기능으로 보호")], [("폴리에스터", 100)],
              [("시험·인증", "UPF 50 자외선 차단")])
    assert verify.verify(ex)[0].verdict == verify.LACKING


def test_reviews_need_repetition(link):
    ex = made([("보풀", "보풀 걱정 없는")], [("아크릴", 100)])
    assert verify.verify(ex, {"보풀": {"-": voice(1)}})[0].verdict == verify.LACKING
    r = verify.verify(ex, {"보풀": {"-": voice(2)}})[0]
    assert r.verdict == verify.CONFLICT and "2개" in r.summary
    assert verify.verify(ex, {"보풀": {"+": voice(2)}})[0].verdict == verify.PARTIAL


def test_few_complaints_among_many_are_not_conflict(link):
    ex = made([("촉감", "부드러운")], [("면", 100)])
    assert verify.verify(ex, {"촉감": {"+": voice(20), "-": voice(2)}})[0].verdict == verify.PARTIAL
    r = verify.verify(ex, {"촉감": {"+": voice(5), "-": voice(2)}})[0]
    assert r.verdict == verify.CONFLICT and "2개" in r.summary and "5개" in r.summary  # 양쪽 모두 알린다


def test_lining_is_not_main_material():
    ex = made([], [("면", 100)])
    ex.materials.insert(0, {"part": "안감", "fibers": [], "quote": "", "section": "S1"})
    assert verify.main_material(ex)["part"] == "겉감"
