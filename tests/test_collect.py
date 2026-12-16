import io
import json

import pytest
from PIL import Image

import collect
from collect import CollectError, from_input, from_url, parse_page, robots_allows, split_reviews


def png(w, h):
    out = io.BytesIO()
    Image.new("RGBA", (w, h), (0, 0, 0, 0)).save(out, "PNG")
    return out.getvalue()


def test_robots():
    assert not robots_allows("User-agent: *\nDisallow: /", "/products/1")
    assert robots_allows("User-agent: *\nAllow: /\nDisallow: /order/", "/products/1")
    assert not robots_allows("User-agent: *\nAllow: /\nDisallow: /order/", "/order/1")
    assert not robots_allows("User-agent: *\nDisallow: /*?q=", "/search?q=a")
    assert robots_allows("User-agent: GPTBot\nDisallow: /\n\nUser-agent: *\nDisallow:", "/a")
    assert not robots_allows("User-agent: A\nUser-agent: *\nDisallow: /", "/a")
    assert not robots_allows("User-agent: *\nContent-Signal: search=yes, ai-input=no\nAllow: /", "/a")
    assert robots_allows("", "/a")


@pytest.mark.parametrize("url", ["", "ftp://a.com", "http://127.0.0.1:8501", "http://localhost/", "http://192.168.0.1/"])
def test_rejects_bad_address(url):
    with pytest.raises(CollectError):
        from_url(url)


def test_blocked_site(monkeypatch):
    monkeypatch.setattr(collect, "_check_address", lambda url: None)
    monkeypatch.setattr(collect, "_allowed", lambda url: False)
    with pytest.raises(CollectError, match="자동 수집을 허용하지 않아요"):
        from_url("https://shop.example/1")


def test_general_page():
    ld = {"@graph": [{"@type": "Product", "name": "니트", "brand": {"name": "브랜드"},
                      "offers": [{"price": "39,000"}], "aggregateRating": {"reviewCount": 9},
                      "review": [{"reviewBody": "보풀이 생겨요", "reviewRating": {"ratingValue": 2}}]}]}
    page = f"""<html><head><script type="application/ld+json">{json.dumps(ld)}</script></head><body>
    <table><tr><th>제품 소재</th><td>면 100%</td></tr><tr><th>사업장 소재지</th><td>서울</td></tr></table>
    <div id="prdDetail">보풀 걱정 없는<img src="/blank.gif" ec-data-src="/d.jpg"></div></body></html>"""
    p = parse_page(page.encode(), "https://www.shop.example/p/1")
    assert (p.name, p.brand, p.price, p.material) == ("니트", "브랜드", 39000, "면 100%")
    assert p.specs == {"제품 소재": "면 100%"}
    assert p.image_urls == ["https://www.shop.example/d.jpg"]
    assert p.text == "보풀 걱정 없는"
    assert p.reviews[0]["rating"] == 2
    assert any("9개 중" in n for n in p.notes)


def test_29cm_page():
    detail = "<p>정전기 방지</p><img src='https://img.example/a.jpg'>"
    rows = (f"31:T{len(detail.encode()):x},{detail}" + '44:{"itemDescriptions":"$31"}\n'
            + '"userId":"abc***","point":5,"contents":"까슬\\n거려요","uploadFiles":[{"url":"/next-product/a.jpg"}]')
    page = f"<html><script>self.__next_f.push([1,{json.dumps(rows)}])</script></html>"
    with pytest.raises(CollectError):  # 상품명도 소재도 없으면 상품 페이지로 보지 않는다
        parse_page(page.encode(), "https://www.29cm.co.kr/")
    page = page.replace("<script>", "<table><tr><th>소재</th><td>울 100%</td></tr></table><script>")
    p = parse_page(page.encode(), "https://www.29cm.co.kr/products/1")
    assert p.text == "정전기 방지"
    assert p.image_urls == ["https://img.example/a.jpg"]
    assert p.reviews == [{"text": "까슬\n거려요", "rating": 5, "source": p.source,
                          "photos": ["https://img.29cm.co.kr/next-product/a.jpg"]}]


def test_manual_input():
    p = from_input("면 100%", [png(300, 900), png(10, 10), b"broken"])
    assert p.source == "직접 입력한 텍스트, 업로드한 이미지"
    assert len(p.images) == 1 and p.notes
    for args in [("", []), ("", [b"broken"])]:
        with pytest.raises(CollectError):
            from_input(*args)


def test_split_reviews():
    assert [r["text"] for r in split_reviews("좋아요\n보풀 생겨요\n")] == ["좋아요", "보풀 생겨요"]
    assert [r["text"] for r in split_reviews("좋아요\n따뜻해요\n\n별로")] == ["좋아요\n따뜻해요", "별로"]
    assert split_reviews(" ") == []


def test_pick_images():
    urls = [str(i) for i in range(30)]
    assert collect.pick_images(urls) == urls[:8] + urls[-4:]
    assert collect.pick_images(urls[:12]) == urls[:12]


def test_name_from_table():
    page = """<meta property="og:title" content="쇼핑몰"><meta property="og:type" content="product">
    <table><tr><th>상품명</th><td>슬랙스</td></tr><tr><th>적립금</th><td>10원</td></tr></table>"""
    p = parse_page(page.encode(), "https://shop.example/1")
    assert p.name == "슬랙스" and "적립금" not in p.specs


def test_detail_area_comes_first_and_body_is_kept():
    page = """<meta property="og:type" content="product"><meta property="og:title" content="셔츠">
    <body><p>메뉴</p><img src="/a.jpg"><div class="xans-product-additional">구김이 적은</div></body>"""
    p = parse_page(page.encode(), "https://shop.example/1")
    assert p.text.startswith("구김이 적은") and "메뉴" in p.text
    assert p.image_urls == ["https://shop.example/a.jpg"]


def test_cafe24_summary_is_read():
    page = """<meta property="og:type" content="product"><meta property="og:title" content="슬랙스">
    <p>메뉴</p><div class="infoArea"><div class="xans-product-additional">구김이 적고</div></div>
    <div id="prdDetail">상세<img src="/a.jpg"></div>"""
    p = parse_page(page.encode(), "https://shop.example/1")
    assert p.text == "구김이 적고\n상세"
    assert p.image_urls == ["https://shop.example/a.jpg"]
