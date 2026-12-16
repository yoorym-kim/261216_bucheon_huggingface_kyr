import pytest

import hf
import reviews
from verify import CONFLICT, verify

ROWS = [{"text": "한 번 입었는데 보풀이 생겼어요", "rating": 5, "source": "A"},
        {"text": "보풀 엄청나요", "rating": 1, "source": "A"}]


def found(review, quote, topic="보풀", effect="-"):
    return {"review": review, "topic": topic, "effect": effect, "quote": quote}


def test_only_real_quotes_count_once(monkeypatch):
    answer = {"findings": [
        found(1, "보풀이 생겼어요"), found(1, "한 번 입었는데 보풀"),  # 같은 사람의 같은 이야기
        found(2, "보풀 엄청나요"), found(2, "정전기가 심해요", "정전기"),  # 지어낸 문장
        found(9, "보풀"), found(2, "보풀 엄청나요", "기타 기능"), "이상한 값"]}
    monkeypatch.setattr(hf, "ask_json", lambda *a, **k: answer)
    r = reviews.analyze(ROWS)
    assert r.count == 2 and set(r.topics) == {"보풀"}
    assert [x["review"] for x in r.topics["보풀"]["-"]] == [1, 2]
    assert [x["rating"] for x in r.hidden] == [5]  # 별점은 높은데 불만이 있는 후기


def test_no_reviews_means_no_call(monkeypatch):
    monkeypatch.setattr(hf, "ask_json", lambda *a, **k: 1 / 0)
    assert reviews.analyze([]).count == 0


def test_partial_failure(monkeypatch):
    def ask(prompt, **k):
        if "[1]" in prompt:
            raise hf.AIError("실패")
        return {"findings": []}

    monkeypatch.setattr(hf, "ask_json", ask)
    r = reviews.analyze(ROWS * 15)
    assert r.count == 10 and "20개" in r.notes[0]
    with pytest.raises(hf.AIError):
        reviews.analyze(ROWS)


def test_reviews_change_the_verdict(monkeypatch):
    from extract import Extracted, Section
    monkeypatch.setattr(hf, "ask_json", lambda *a, **k: {
        "findings": [found(1, "보풀이 생겼어요"), found(2, "보풀 엄청나요")]})
    ex = Extracted(sections=[Section("S1", "글", "보풀 걱정 없는")],
                   claims=[{"quote": "보풀 걱정 없는", "topic": "보풀", "section": "S1"}])
    assert verify(ex, reviews.analyze(ROWS).topics)[0].verdict == CONFLICT
