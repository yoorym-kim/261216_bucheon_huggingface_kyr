import io

import numpy as np
import pytest
from PIL import Image

import hf
import photos


def photo(color):
    out = io.BytesIO()
    Image.new("RGB", (400, 400), color).save(out, "JPEG")
    return out.getvalue()


@pytest.fixture
def ai(monkeypatch):
    """옷은 사진 가운데 절반, 나머지는 얼굴이라고 답하는 가짜 모델."""
    mask = Image.new("L", (400, 400), 0)
    mask.paste(255, (0, 100, 400, 300))
    answer = {"wrapped": False, "same": True}
    monkeypatch.setattr(hf, "segment_clothes", lambda image: {
        "Upper-clothes": mask, "Face": Image.eval(mask, lambda v: 255 - v)})
    monkeypatch.setattr(hf, "ask_json", lambda *a, **k: answer)
    return answer


def test_lab_matches_known_values():
    assert photos.to_lab((255, 255, 255)) == pytest.approx([100, 0, 0], abs=0.1)
    assert photos.to_lab((255, 0, 0)) == pytest.approx([53.2, 80.1, 67.2], abs=0.3)


def test_group():
    assert photos.garment_group("여성의류 > 니트웨어") == "상의"
    assert photos.garment_group("부츠컷 슬랙스") == "하의"
    assert photos.garment_group("신상") is None


def test_compare(ai):
    r = photos.compare(photo((90, 90, 90)), [photo((95, 95, 95)), photo((100, 90, 78)), photo((0, 0, 200))])
    assert [b.level for b in r.buyers] == ["비슷함", "조금 다름"]
    assert "다른 색상 옵션" in r.notes[0]
    assert "2장 중 1장" in r.summary


def test_only_clothes_remain(ai):
    r = photos.compare(photo((90, 90, 90)), [photo((90, 90, 90))])
    with Image.open(io.BytesIO(r.buyers[0].cutout)) as cut:
        assert cut.size == (400, 200)  # 얼굴 영역은 잘려 나간다


def test_small_pieces_are_removed():
    mask = np.zeros((400, 400), bool)
    mask[100:300, 100:300] = mask[10:20, 10:20] = True
    cleaned = photos._main_parts(mask)
    assert cleaned[200, 200] and not cleaned[15, 15]


def test_wrapped_or_failed(ai, monkeypatch):
    ai["wrapped"] = True
    r = photos.compare(photo((90, 90, 90)), [photo((90, 90, 90))])
    assert not r.buyers and not r.summary and r.notes

    def fail(image):
        raise hf.AIError("실패")

    monkeypatch.setattr(hf, "segment_clothes", fail)
    assert photos.compare(photo((90, 90, 90)), [photo((90, 90, 90))]).notes
    assert photos.compare(b"", []).notes == []
