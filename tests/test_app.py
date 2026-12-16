"""실제 화면을 그려 본다. AI 호출만 가짜로 바꾼다."""
from streamlit.testing.v1 import AppTest

import hf


def fake(prompt, image=None, **k):
    if "<후기>" in prompt:
        return {"findings": [{"review": i, "topic": "보풀", "effect": "-", "quote": "보풀"} for i in (1, 2)]}
    if "<광고>" in prompt:
        return {"links": []}
    return {"claims": [{"quote": "보풀 걱정 없는", "topic": "보풀", "section": "S2"}],
            "materials": [{"part": "", "fibers": [{"name": "아크릴", "percent": 100}], "quote": "아크릴 100%"}]}


def html(app):
    return " ".join(h.body for h in app.get("html"))


def area(app, label):
    return next(a for a in app.text_area if a.label == label)


def test_first_screen():
    app = AppTest.from_file("../app.py", default_timeout=30).run()
    assert not app.exception and "CHECKMATE" in html(app)


def test_report_then_add_reviews(monkeypatch):
    monkeypatch.setattr(hf, "ask_json", fake)
    app = AppTest.from_file("../app.py", default_timeout=30).run()
    area(app, "상세페이지 내용").input("보풀 걱정 없는 <script>니트</script>\n아크릴 100%")
    app.button(key="go_hand").click().run()
    assert not app.exception
    assert "근거 부족" in html(app) and "<script>" not in html(app)

    for _ in range(2):  # 두 번 눌러도 후기가 겹쳐 쌓이지 않는다
        area(app, "구매 후기").input("보풀 생겨요\n보풀 심해요").run()
        next(b for b in app.button if "다시 분석" in b.label).click().run()
        assert not app.exception
        assert "상충 정보" in html(app)
        assert app.session_state["report"].reviews.count == 2


def test_empty_input_shows_message():
    app = AppTest.from_file("../app.py", default_timeout=30).run()
    app.button(key="go_hand").click().run()
    assert not app.exception and app.error


def test_example_runs_and_closes_list(monkeypatch):
    import collect

    monkeypatch.setattr(hf, "ask_json", fake)
    monkeypatch.setattr(collect, "from_url", lambda url: collect.from_input("보풀 걱정 없는 니트\n아크릴 100%", []))
    app = AppTest.from_file("../app.py", default_timeout=30).run()
    app.button(key="example_스커트").click().run()
    assert not app.exception and "근거 부족" in html(app)
    assert app.session_state["examples_open"] is False
