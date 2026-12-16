import io

import pytest
from PIL import Image, ImageDraw

import extract
import hf
from collect import Product


def jpeg(img):
    out = io.BytesIO()
    img.save(out, "JPEG")
    return out.getvalue()


def striped(height, rows):
    """여백 위에 글자 대신 검은 줄무늬를 그린 긴 이미지."""
    img = Image.new("RGB", (500, height), "white")
    draw = ImageDraw.Draw(img)
    for top, bottom in rows:
        for x in range(0, 500, 40):
            draw.rectangle((x, top, x + 20, bottom), fill="black")
    return jpeg(img)


def test_split_cuts_at_blank_and_skips_empty():
    tiles = extract.split_image(striped(4000, [(100, 900), (1000, 1300)]))
    heights = [Image.open(io.BytesIO(t)).height for t in tiles]
    assert len(tiles) == 2  # 뒤쪽 빈 부분은 보내지 않는다
    assert 900 < heights[0] <= 1000  # 줄무늬 중간(1100)이 아니라 여백에서 자른다
    assert extract.split_image(striped(300, [])) == []


def test_parse_json():
    assert hf.parse_json('<think>{"a":0}</think>```json\n{"a": 1}\n```') == {"a": 1}
    for bad in ("", "없음", None):
        with pytest.raises(ValueError):
            hf.parse_json(bad)


def test_only_real_quotes_survive(monkeypatch):
    answer = {
        "claims": [
            {"quote": "보풀 걱정 없는", "topic": "보풀", "section": "S1"},  # 출처 번호가 틀림
            {"quote": "보풀 걱정 없는", "topic": "보풀", "section": "S2"},  # 중복
            {"quote": "정전기가 전혀 없음", "topic": "정전기", "section": "S2"},  # 지어낸 문장
            {"quote": "탄탄한 원단", "topic": "변형", "section": "S2"},
            {"quote": "탄탄한 원단", "topic": "없는 항목", "section": "S2"},
            "이상한 값",
        ],
        "materials": [{"part": "", "quote": "면 60% 울 40%", "section": "S1",
                       "fibers": [{"name": "면", "percent": 60}, {"name": "울", "percent": 99}]}],
        "facts": None,
    }
    monkeypatch.setattr(hf, "ask_json", lambda *a, **k: answer)
    r = extract.extract(Product(source="x", material="면 60% 울 40%", text="보풀 걱정\n없는 니트\n탄탄한 원단"))
    assert [(c["quote"], c["topic"], c["section"]) for c in r.claims] == [
        ("보풀 걱정 없는", "보풀", "S2"), ("탄탄한 원단", "세탁·변형", "S2")]
    assert r.materials[0]["part"] == "전체"
    assert [f["percent"] for f in r.materials[0]["fibers"]] == [60, None]  # 원문에 없는 숫자는 버린다


def test_image_reading(monkeypatch):
    def fake(prompt, image=None, **k):
        if image:
            return {"text": "방수 원단", "closeup": True, "look": "고운 짜임이 보인다."}
        return {"claims": [{"quote": "방수 원단", "topic": "방수·발수", "section": "I1"}]}

    monkeypatch.setattr(hf, "ask_json", fake)
    r = extract.extract(Product(source="x", images=[striped(400, [(100, 300)])]))
    assert r.section(r.claims[0]["section"]).image  # 근거 이미지 조각이 남는다
    assert r.looks == [{"text": "고운 짜임이 보인다.", "section": "I1"}]


def test_all_images_failed(monkeypatch):
    def fail(*a, **k):
        raise hf.AIError("크레딧")

    monkeypatch.setattr(hf, "ask_json", fail)
    with pytest.raises(hf.AIError):
        extract.extract(Product(source="x", images=[striped(400, [(100, 300)])]))


def test_nothing_to_read():
    r = extract.extract(Product(source="x"))
    assert not r.claims and len(r.notes) == 2
