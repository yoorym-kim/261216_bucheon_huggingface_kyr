import hf
import report
from collect import Product
from extract import Extracted, Section
from photos import PhotoReport
from reviews import ReviewReport
from verify import CONFLICT, LACKING, Result


def test_review_failure_keeps_the_rest(monkeypatch):
    def ask(prompt, image=None, **k):
        if "<후기>" in prompt:
            raise hf.AIError("후기 실패")
        return {"claims": [{"quote": "보풀 걱정 없는", "topic": "보풀", "section": "S2"}]}

    monkeypatch.setattr(hf, "ask_json", ask)
    p = Product(source="x", text="보풀 걱정 없는", reviews=[{"text": "좋아요", "rating": 5, "source": "x"}])
    r = report.run(p, step=lambda _: None)
    assert len(r.results) == 1 and r.reviews.count == 0
    assert any("후기 실패" in n for n in r.notes)
    monkeypatch.setattr(report, "extract", lambda p: 1 / 0)  # 다시 분석할 때는 부르지 않는다
    assert report.run(p, step=lambda _: None, extracted=r.extracted).results


def test_overview_and_checklist():
    bad = [{"review": i, "text": "털", "rating": 5, "topic": "털 빠짐"} for i in (1, 2)]
    reviews = ReviewReport(count=2, topics={"털 빠짐": {"+": [], "-": bad}}, hidden=bad)
    results = [Result("촉감", [], CONFLICT, ask=""), Result("보풀", [], LACKING, ask="")]
    r = report.Report(Product(source="x"), Extracted(sections=[Section("S1", "", "")]), reviews, PhotoReport(), results)
    o = report.overview(r)
    assert o["확인된 정보"] == []
    assert o["주의할 점"] == ["촉감: 광고와 다른 정보가 있어요", "털 빠짐: 불만 후기 2개", "별점은 높지만 불만이 적힌 후기 2개"]
    assert "소재와 혼용률" in o["더 확인할 점"]
    items = dict(report.checklist(r))
    assert list(items) == ["소재", "촉감", "보풀", "털 빠짐"] and items["털 빠짐"].startswith("불만 후기가 2개")
