"""상품 정보 수집: URL, 상세페이지 이미지, 직접 입력한 텍스트를 같은 모양(Product)으로 모은다."""
import io
import ipaddress
import json
import re
import socket
import time
from dataclasses import dataclass, field
from urllib.parse import urljoin, urlsplit

import requests
from bs4 import BeautifulSoup
from PIL import Image

BOT_NAME = "checkmate"
HEADERS = {
    "User-Agent": "CHECKMATE/0.1 (student project)",
    "Accept-Language": "ko-KR,ko;q=0.9",
}
TIMEOUT = 15
MAX_PAGE_BYTES = 5_000_000
MAX_IMAGE_BYTES = 15_000_000
MAX_IMAGES = 12
MIN_IMAGE_SIDE = 200  # 아이콘, 구분선 이미지는 제외
MAX_TEXT = 20_000

FALLBACK = "상세페이지를 캡처해 올리거나 내용을 붙여넣어 주세요."


class CollectError(Exception):
    """자동 수집이 불가능할 때. 메시지는 화면에 그대로 보여준다."""


@dataclass
class Product:
    """수집한 정보. 확인하지 못한 값은 추측하지 않고 비워 둔다."""

    source: str  # 근거에 표시할 출처 (URL, "업로드한 이미지", "직접 입력한 텍스트")
    name: str = ""
    brand: str = ""
    seller: str = ""
    price: int | None = None
    category: str = ""
    image: str = ""
    material: str = ""
    specs: dict[str, str] = field(default_factory=dict)  # 상품정보고시 표
    text: str = ""  # 상세 설명 글
    image_urls: list[str] = field(default_factory=list)  # 상세 설명 이미지
    images: list[bytes] = field(default_factory=list)
    reviews: list[dict] = field(default_factory=list)  # {"text", "rating", "source", "photos"}
    review_total: int | None = None  # 판매처에 표시된 전체 후기 수
    notes: list[str] = field(default_factory=list)  # 수집하지 못한 것에 대한 안내


# ---------------------------------------------------------------- 접근 허용 확인


def _check_address(url: str) -> None:
    """http(s) 공개 주소만 허용한다. 내부망 주소 요청을 막는다."""
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise CollectError("http:// 또는 https://로 시작하는 상품 주소를 입력해 주세요.")
    try:
        found = socket.getaddrinfo(parts.hostname, None)
    except (socket.gaierror, UnicodeError):
        raise CollectError("주소를 찾을 수 없어요. 오타가 없는지 확인해 주세요.") from None
    if any(not ipaddress.ip_address(a[4][0].split("%")[0]).is_global for a in found):
        raise CollectError("공개된 쇼핑몰 주소만 분석할 수 있어요.")


def robots_allows(robots: str, path: str, bot: str = BOT_NAME) -> bool:
    """robots.txt 내용에서 path 접근이 허용되는지 확인한다. 가장 길게 일치하는 규칙을 따른다."""
    groups: list[tuple[list[str], list[tuple[str, str]]]] = []
    agents: list[str] = []
    rules: list[tuple[str, str]] = []
    for line in robots.splitlines():
        key, sep, value = line.split("#", 1)[0].partition(":")
        key, value = key.strip().lower(), value.strip()
        if not sep:
            continue
        if key == "user-agent":
            if rules or not agents:  # 새 그룹 시작
                agents, rules = [], []
                groups.append((agents, rules))
            agents.append(value.lower())
        elif agents and key in ("allow", "disallow", "content-signal"):
            rules.append((key, value))

    mine = [r for a, r in groups if bot in a] or [r for a, r in groups if "*" in a]
    best = (-1, True)
    for key, value in (rule for group in mine for rule in group):
        if key == "content-signal":
            # AI 모델 입력을 거부한 사이트는 분석하지 않는다
            if "ai-input=no" in value.lower().replace(" ", ""):
                return False
            continue
        if not value:
            continue
        pattern = re.escape(value).replace(r"\*", ".*")
        if pattern.endswith(r"\$"):
            pattern = pattern[:-2] + "$"
        if re.match(pattern, path):
            best = max(best, (len(value), key == "allow"))
    return best[1]


_robots_cache: dict[str, tuple[float, str | None]] = {}


def _allowed(url: str) -> bool:
    parts = urlsplit(url)
    root = f"{parts.scheme}://{parts.netloc}"
    saved = _robots_cache.get(root)
    if saved is None or time.time() - saved[0] > 3600:
        body: str | None = None  # None = 확인 불가 또는 차단
        try:
            res = requests.get(root + "/robots.txt", headers=HEADERS, timeout=TIMEOUT)
            if res.ok:
                body = res.content.decode("utf-8", "replace")
            elif res.status_code in (404, 410):
                body = ""  # 규칙이 없는 사이트
        except requests.RequestException:
            pass
        saved = _robots_cache[root] = (time.time(), body)
    if saved[1] is None:
        return False
    path = (parts.path or "/") + (f"?{parts.query}" if parts.query else "")
    return robots_allows(saved[1], path)


def _get(url: str, limit: int) -> tuple[bytes, str]:
    """허용된 주소만 내려받는다. 이동(redirect)할 때마다 다시 확인한다."""
    for _ in range(5):
        _check_address(url)
        host = urlsplit(url).hostname
        if not _allowed(url):
            raise CollectError(f"{host}은(는) 자동 수집을 허용하지 않아요. {FALLBACK}")
        try:
            with requests.get(
                url, headers=HEADERS, timeout=TIMEOUT, stream=True, allow_redirects=False
            ) as res:
                if res.is_redirect:
                    url = urljoin(url, res.headers["Location"])
                    continue
                if res.status_code in (404, 410):
                    raise CollectError("상품 페이지를 찾을 수 없어요. 판매가 끝났거나 주소가 잘못됐을 수 있어요.")
                if not res.ok:
                    raise CollectError(f"{host}에 접속할 수 없어요({res.status_code}). {FALLBACK}")
                body = b""
                for chunk in res.iter_content(65536):
                    body += chunk
                    if len(body) > limit:
                        raise CollectError(f"페이지나 이미지가 너무 커요. {FALLBACK}")
                return body, url
        except requests.RequestException:
            raise CollectError(f"{host}에서 응답이 없어요. {FALLBACK}") from None
    raise CollectError(f"주소가 계속 다른 곳으로 이동해요. {FALLBACK}")


# ---------------------------------------------------------------- 페이지 해석


def _clean(value) -> str:
    text = re.sub(r"[​﻿\xa0]", " ", str(value or ""))
    return re.sub(r"[ \t]+", " ", text).strip()


def _number(value) -> int | None:
    try:
        return int(float(str(value).replace(",", "")))
    except ValueError:
        return None


def _first(value):
    return (value[0] if value else None) if isinstance(value, list) else value


def _find_product(data) -> dict | None:
    """JSON-LD 안에서 Product 항목을 찾는다."""
    if isinstance(data, list):
        return next((p for d in data if (p := _find_product(d))), None)
    if isinstance(data, dict):
        kind = data.get("@type")
        if kind == "Product" or (isinstance(kind, list) and "Product" in kind):
            return data
        return _find_product(data.get("@graph"))
    return None


def _read_json_ld(soup: BeautifulSoup, p: Product) -> None:
    for tag in soup.select('script[type="application/ld+json"]'):
        try:
            data = _find_product(json.loads(tag.string or "", strict=False))
        except ValueError:
            continue
        if not data:
            continue
        brand = _first(data.get("brand"))
        offer = _first(data.get("offers")) or {}
        image = _first(data.get("image"))
        rating = data.get("aggregateRating") or {}
        p.name = _clean(data.get("name"))
        p.brand = _clean(brand.get("name") if isinstance(brand, dict) else brand)
        p.category = _clean(data.get("category"))
        p.material = _clean(data.get("material"))
        p.price = _number(offer.get("price") or offer.get("lowPrice"))
        if isinstance(image, dict):
            image = image.get("contentUrl") or image.get("url")
        p.image = _clean(image)
        p.review_total = _number(rating.get("reviewCount"))
        reviews = data.get("review") or []
        for r in reviews if isinstance(reviews, list) else [reviews]:
            if text := _clean(r.get("reviewBody")):
                score = (r.get("reviewRating") or {}).get("ratingValue")
                p.reviews.append({"text": text, "rating": _number(score), "source": p.source})
        return


def _read_specs(soup: BeautifulSoup, p: Product) -> None:
    """소재, 세탁방법 등이 적힌 표를 읽는다."""
    for row in soup.select("tr"):
        for th in row.select("th"):
            td = th.find_next_sibling("td")
            key, value = _clean(th.get_text(" ")), _clean(td.get_text(" ")) if td else ""
            if key and value and len(key) <= 40 and len(value) <= 500:
                p.specs.setdefault(key, value)
    for dt in soup.select("dl > dt, dl > div > dt"):
        dd = dt.find_next_sibling("dd")
        key, value = _clean(dt.get_text(" ")), _clean(dd.get_text(" ")) if dd else ""
        if key and value and len(key) <= 40 and len(value) <= 500:
            p.specs.setdefault(key, value)
    # 판매자 연락처, 결제 혜택 등 검증과 관계없는 정보는 남기지 않는다
    unused = r"전화|연락처|대표자|소재지|사업자|통신판매|상호|이메일|책임자|적립|렌탈|쿠폰|할인|배송"
    p.specs = {k: v for k, v in p.specs.items() if not re.search(unused, k)}
    if not p.material:
        keys = [k for k in p.specs if re.search(r"소재(?!지)|혼용률|재질", k)]
        p.material = p.specs[keys[0]] if keys else ""


def _read_detail(html: BeautifulSoup, base: str, p: Product) -> None:
    """상세 설명 영역의 글과 이미지 주소를 모은다."""
    for tag in html.select("script, style, noscript, header, footer, nav"):
        tag.decompose()
    text = re.sub(r"\s*\n\s*", "\n", _clean(html.get_text("\n")))
    if text and text not in p.text:
        p.text = f"{p.text}\n{text}".strip()[:MAX_TEXT]
    for img in html.select("img"):
        src = next(
            (img[a] for a in ("ec-data-src", "data-src", "data-original", "src") if img.get(a)), ""
        )
        url = urljoin(base, src.strip())
        if url.startswith("http") and url not in p.image_urls:
            p.image_urls.append(url)


# ------------------------------ 29CM: 상세 설명과 후기가 Next.js 데이터 안에 들어 있다


def _next_data(page: str) -> str:
    chunks = re.findall(r'self\.__next_f\.push\(\[1,("(?:[^"\\]|\\.)*")\]\)', page)
    return "".join(json.loads(c) for c in chunks)


def _next_value(data: str, key: str) -> str:
    """key의 문자열 값을 찾는다. "$31"처럼 다른 줄을 가리키면 따라가서 읽는다."""
    for raw in re.findall(rf'"{key}":("(?:[^"\\]|\\.)*")', data):
        value = json.loads(raw)
        if not re.fullmatch(r"\$[0-9a-f]+", value):
            return value
        if m := re.search(rf"(?<![0-9a-f]){value[1:]}:T([0-9a-f]+),", data):
            rest = data[m.end() :].encode("utf-8")  # 길이가 바이트 기준
            return rest[: int(m[1], 16)].decode("utf-8", "ignore")
    return ""


def _read_29cm(page: str, p: Product) -> BeautifulSoup:
    data = _next_data(page)
    p.seller = "29CM"
    seen = {r["text"] for r in p.reviews}
    found = list(re.finditer(r'"point":(\d+),"contents":("(?:[^"\\]|\\.)*")', data))
    for i, m in enumerate(found):
        text = _clean(json.loads(m[2]))
        # 다음 후기가 나오기 전까지의 첨부 사진 주소
        rest = data[m.end() : found[i + 1].start() if i + 1 < len(found) else m.end() + 5000]
        files = re.search(r'"uploadFiles":\[(.*?)\]', rest)
        photos = re.findall(r'"url":"(/[^"]+)"', files[1]) if files else []
        if text and text not in seen:  # 작성자 정보는 저장하지 않는다
            seen.add(text)
            p.reviews.append({
                "text": text,
                "rating": int(m[1]),
                "source": p.source,
                "photos": ["https://img.29cm.co.kr" + u for u in photos],
            })
    return BeautifulSoup(_next_value(data, "itemDescriptions"), "html.parser")


# ---------------------------------------------------------------- 밖에서 쓰는 함수


def parse_page(body: bytes, url: str) -> Product:
    """내려받은 상품 페이지를 해석한다."""
    soup = BeautifulSoup(body, "html.parser")
    host = (urlsplit(url).hostname or "").removeprefix("www.")
    p = Product(source=url, seller=host)
    _read_json_ld(soup, p)
    is_product = bool(p.name)

    def meta(name: str) -> str:
        tag = soup.select_one(f'meta[property="{name}"]')
        return _clean(tag.get("content")) if tag else ""

    is_product = is_product or meta("og:type").startswith("product")
    p.image = urljoin(url, p.image or meta("og:image"))
    p.price = p.price or _number(meta("product:price:amount"))
    _read_specs(soup, p)
    p.name = p.name or p.specs.get("상품명") or meta("og:title")

    if host == "29cm.co.kr":
        areas = [_read_29cm(body.decode("utf-8", "replace"), p)]
    elif soup.select_one("#prdDetail"):  # 카페24: 상품명 옆 요약 + 상세 설명 영역
        areas = soup.select(".infoArea .xans-product-additional, #prdDetail")
    else:  # 상세 영역을 먼저 읽고, 빠진 내용이 없도록 본문을 이어서 읽는다
        areas = soup.select(".xans-product-additional, .product-detail, .detail_cont")
        areas.append(soup.select_one("main") or soup.body or soup)
    for area in areas:
        _read_detail(area, url, p)

    if not (is_product or p.material):
        raise CollectError(f"이 페이지에서 상품 정보를 찾지 못했어요. 상품 상세페이지 주소인지 확인하거나 {FALLBACK}")
    if not p.material:
        p.notes.append("상품 정보 표에서 소재를 찾지 못했어요.")
    if p.review_total and len(p.reviews) < p.review_total:
        p.notes.append(f"전체 후기 {p.review_total}개 중 공개 페이지에 담긴 {len(p.reviews)}개만 수집했어요.")
    elif not p.reviews:
        p.notes.append("수집할 수 있는 후기가 없어요.")
    return p


def load_image(data: bytes) -> bytes | None:
    """분석할 수 있는 이미지인지 확인하고 JPEG로 통일한다. 아이콘이나 깨진 파일은 None."""
    try:
        with Image.open(io.BytesIO(data)) as img:
            if min(img.size) < MIN_IMAGE_SIDE:
                return None
            img = img.convert("RGBA")
            page = Image.new("RGB", img.size, "white")  # 투명 배경은 흰색으로
            page.paste(img, mask=img.getchannel("A"))
            out = io.BytesIO()
            page.save(out, "JPEG", quality=90)
            return out.getvalue()
    except (OSError, ValueError, Image.DecompressionBombError):
        return None


def pick_images(urls: list[str]) -> list[str]:
    """이미지가 많으면 광고 문구가 있는 앞쪽과 소재·세탁 정보가 있는 뒤쪽을 고른다."""
    if len(urls) <= MAX_IMAGES:
        return urls
    tail = MAX_IMAGES // 3
    return urls[: MAX_IMAGES - tail] + urls[-tail:]


def from_url(url: str) -> Product:
    """상품 URL 하나로 수집한다. 불가능하면 CollectError."""
    url = url.strip()
    if url and "://" not in url:
        url = "https://" + url
    body, final_url = _get(url, MAX_PAGE_BYTES)
    p = parse_page(body, final_url)
    failed = 0
    for image_url in pick_images(p.image_urls):
        try:
            if image := load_image(_get(image_url, MAX_IMAGE_BYTES)[0]):
                p.images.append(image)
        except CollectError:
            failed += 1
    if failed:
        p.notes.append(f"상세 이미지 {failed}장은 접근이 막혀 있어 확인하지 못했어요. 캡처해서 올리면 함께 분석할 수 있어요.")
    if len(p.image_urls) > MAX_IMAGES:
        p.notes.append(f"상세 이미지 {len(p.image_urls)}장 중 앞뒤 {MAX_IMAGES}장만 확인했어요.")
    return p


def review_photos(p: Product, limit: int = 6) -> list[bytes]:
    """후기에 첨부된 사진을 후기마다 한 장씩 내려받는다. 파일로 저장하지 않고 분석에만 쓴다."""
    photos = []
    for url in [r["photos"][0] for r in p.reviews if r.get("photos")][:limit]:
        try:
            if photo := load_image(_get(url, MAX_IMAGE_BYTES)[0]):
                photos.append(photo)
        except CollectError:
            continue
    return photos


def split_reviews(text: str) -> list[dict]:
    """붙여넣은 후기를 나눈다. 빈 줄이 있으면 빈 줄 기준, 없으면 한 줄에 하나."""
    pattern = r"\n\s*\n" if re.search(r"\n\s*\n", text.strip()) else r"\n"
    parts = (_clean(t) for t in re.split(pattern, text))
    return [{"text": t, "rating": None, "source": "직접 입력한 후기"} for t in parts if t]


def from_input(text: str = "", files: list[bytes] | None = None) -> Product:
    """자동 수집이 안 되는 상품: 붙여넣은 글과 올린 이미지로 만든다."""
    text, files = _clean(text), files or []
    if not text and not files:
        raise CollectError("상세페이지 이미지나 내용을 하나 이상 넣어 주세요.")
    images = [img for f in files[:MAX_IMAGES] if (img := load_image(f))]
    if not text and not images:
        raise CollectError("이미지를 읽을 수 없어요. 더 큰 JPG 또는 PNG 파일로 올려 주세요.")
    names = (["직접 입력한 텍스트"] if text else []) + (["업로드한 이미지"] if images else [])
    p = Product(source=", ".join(names), text=text[:MAX_TEXT], images=images)
    if len(files) > MAX_IMAGES:
        p.notes.append(f"이미지는 {MAX_IMAGES}장까지만 확인해요.")
    if len(images) < len(files[:MAX_IMAGES]):
        p.notes.append("너무 작거나 읽을 수 없는 이미지는 제외했어요.")
    return p


if __name__ == "__main__":  # 확인용: python collect.py <상품 URL>
    import sys

    try:
        item = from_url(sys.argv[1])
    except CollectError as e:
        sys.exit(str(e))
    print(item.name, "|", item.brand, "|", item.seller, "|", item.price)
    print("소재:", item.material)
    print("표:", item.specs)
    print("글:", len(item.text), "자 / 이미지:", len(item.images), "장 / 후기:", len(item.reviews), "개")
    print("안내:", item.notes)
