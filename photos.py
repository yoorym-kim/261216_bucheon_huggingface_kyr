"""판매자 사진과 구매자 사진에서 옷만 오려내 색을 비교한다.

옷 영역은 SegFormer가 찾고, 색 차이는 코드로 계산한다. AI에게 색이 같은지 물으면
다른 색도 같다고 답하는 일이 있었기 때문이다. 오려낸 그림에는 옷만 남는다.
"""
import io
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field

import numpy as np
from PIL import Image

import hf

MAX_PHOTOS = 6
SIZE = 800
MIN_AREA = 0.05  # 옷이 사진의 5%보다 작으면 비교하지 않는다
# Lab 색 공간에서의 거리 기준
SIMILAR, SLIGHT = 6, 14
OTHER_OPTION = 25  # 이보다 다르면 다른 색상 옵션을 산 것으로 보고 제외한다
CHECK_PROMPT = """흰 배경에 옷만 오려낸 사진 두 장이다. 첫 번째는 판매자 사진, 두 번째는 구매자 사진이다. JSON 하나만 출력한다.
{"wrapped": false, "same": true}
- wrapped: 두 번째 옷이 비닐이나 포장 봉투에 들어 있으면 true.
- same: 두 번째가 첫 번째와 같은 상품으로 보이면 true. 일부만 보이거나 접혀 있어도 짜임, 무늬, 단추, 로고가 맞으면 true. 색 차이는 무시한다."""
GROUPS = {"상의": ("Upper-clothes", "Dress"), "하의": ("Pants", "Skirt")}


@dataclass
class Photo:
    cutout: bytes  # 옷만 남긴 PNG
    rgb: tuple[int, int, int]
    tone: float = 0.0  # 판매자 사진과의 색조 차이
    light: float = 0.0  # 밝기 차이. +면 판매자 사진보다 밝다
    level: str = ""


@dataclass
class PhotoReport:
    seller: Photo | None = None
    buyers: list[Photo] = field(default_factory=list)
    summary: str = ""
    notes: list[str] = field(default_factory=list)


def to_lab(rgb) -> np.ndarray:
    """sRGB(0~255)를 Lab으로 바꾼다. L은 밝기, a와 b는 색조."""
    c = np.asarray(rgb, float) / 255
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    xyz = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]]) @ c
    t = xyz / np.array([0.95047, 1.0, 1.08883])
    f = np.where(t > 0.008856, np.cbrt(t), 7.787 * t + 16 / 116)
    return np.array([116 * f[1] - 16, 500 * (f[0] - f[1]), 200 * (f[1] - f[2])])


def garment_group(hint: str) -> str | None:
    """카테고리나 상품명으로 상의인지 하의인지 정한다. 모르면 None."""
    if any(w in hint for w in ("바지", "팬츠", "슬랙스", "스커트", "치마", "데님", "하의", "레깅스")):
        return "하의"
    if any(w in hint for w in ("니트", "셔츠", "상의", "가디건", "카디건", "스웨터", "블라우스", "원피스",
                               "후드", "맨투맨", "자켓", "재킷", "코트", "점퍼", "패딩")):
        return "상의"
    return None


def _main_parts(mask: np.ndarray) -> np.ndarray:
    """가장 큰 덩어리의 10%도 안 되는 작은 조각(배경, 손 일부)을 지운다."""
    step = max(1, max(mask.shape) // 100)  # 줄인 그림에서 계산해 빠르게 찾는다
    small = mask[::step, ::step]
    label, sizes = np.zeros(small.shape, int), [0]
    for start in zip(*np.nonzero(small)):
        if label[start]:
            continue
        label[start], stack, size = len(sizes), [start], 0
        while stack:
            y, x = stack.pop()
            size += 1
            for ny, nx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if 0 <= ny < small.shape[0] and 0 <= nx < small.shape[1] and small[ny, nx] and not label[ny, nx]:
                    label[ny, nx] = len(sizes)
                    stack.append((ny, nx))
        sizes.append(size)
    keep = np.array(sizes) >= max(sizes) * 0.1
    main = keep[label] & (label > 0)
    drop = np.pad(~keep[label] & (label > 0), 1)
    # 줄이면서 놓친 테두리까지 한 칸 넓혀 지우되, 옷이 있는 칸은 건드리지 않아 윤곽이 매끈하게 남는다
    drop = (drop | np.roll(drop, 1, 0) | np.roll(drop, -1, 0) | np.roll(drop, 1, 1) | np.roll(drop, -1, 1))[1:-1, 1:-1]
    area = np.kron(drop & ~main, np.ones((step, step), bool))[: mask.shape[0], : mask.shape[1]]
    return mask & ~area


def cut_out(image: bytes, group: str | None) -> tuple[Photo, str] | None:
    """옷만 오려낸다. 옷이 너무 작거나 없으면 None."""
    with Image.open(io.BytesIO(image)) as opened:
        img = opened.convert("RGB")
    img.thumbnail((SIZE, SIZE))
    out = io.BytesIO()
    img.save(out, "JPEG", quality=90)
    masks = hf.segment_clothes(out.getvalue())
    areas = {}
    for name, labels in GROUPS.items():
        mask = np.zeros((img.height, img.width), bool)
        for label in labels:
            if label in masks:
                mask |= np.asarray(masks[label].resize(img.size)) > 127
        areas[name] = mask
    group = group or max(areas, key=lambda k: areas[k].mean())
    mask = areas[group]
    if mask.mean() < MIN_AREA:
        return None
    mask = _main_parts(mask)
    rgb = tuple(int(v) for v in np.median(np.asarray(img)[mask], axis=0))
    cut = img.convert("RGBA")
    cut.putalpha(Image.fromarray((mask * 255).astype("uint8")))
    png = io.BytesIO()
    cut.crop(cut.getchannel("A").getbbox()).save(png, "PNG")
    return Photo(png.getvalue(), rgb), group


def _on_white(photo: Photo) -> bytes:
    with Image.open(io.BytesIO(photo.cutout)) as cut:
        page = Image.new("RGB", cut.size, "white")
        page.paste(cut, mask=cut.getchannel("A"))
    out = io.BytesIO()
    page.save(out, "JPEG", quality=85)
    return out.getvalue()


def _usable(seller: Photo, buyer: Photo) -> bool:
    """포장된 사진이나 다른 옷을 찍은 사진은 비교하지 않는다."""
    answer = hf.ask_json(CHECK_PROMPT, image=[_on_white(seller), _on_white(buyer)], max_tokens=300)
    return answer.get("wrapped") is False and answer.get("same") is True


def _compare(seller: Photo, buyer: Photo) -> None:
    a, b = to_lab(seller.rgb), to_lab(buyer.rgb)
    buyer.tone = float(np.hypot(*(b - a)[1:]))
    buyer.light = float((b - a)[0])
    buyer.level = "비슷함" if buyer.tone < SIMILAR else "조금 다름" if buyer.tone < SLIGHT else "다름"


def _summary(buyers: list[Photo]) -> str:
    total = len(buyers)
    different = sum(b.level != "비슷함" for b in buyers)
    if total == 1:
        text = {"비슷함": "구매자 사진의 색조가 판매자 사진과 비슷해요."}.get(
            buyers[0].level, "구매자 사진의 색조가 판매자 사진과 달라 보여요."
        )
    elif different * 2 > total:
        text = f"구매자 사진 {total}장 중 {different}장에서 색조가 판매자 사진과 달라 보여요."
    else:
        text = f"구매자 사진 {total}장 중 {total - different}장에서 색조가 판매자 사진과 비슷해요."
    light = [b.light for b in buyers]
    if total > 1 and (all(v < -8 for v in light) or all(v > 8 for v in light)):
        text += f" 모든 구매자 사진이 판매자 사진보다 {'어두워요' if light[0] < 0 else '밝아요'}."
    return text + " 조명과 카메라에 따라 달라질 수 있어 참고용이에요."


def compare(seller: bytes, buyers: list[bytes], hint: str = "") -> PhotoReport:
    """판매자 사진 한 장과 구매자 사진 여러 장을 비교한다."""
    report = PhotoReport()
    if not seller or not buyers:
        return report
    try:
        first = cut_out(seller, garment_group(hint))
    except (hf.AIError, OSError) as e:
        report.notes.append(f"사진을 비교하지 못했어요. {e}")
        return report
    if not first:
        report.notes.append("판매자 사진에서 옷을 찾지 못해 사진을 비교하지 못했어요.")
        return report
    report.seller, group = first

    def work(image: bytes):
        try:
            found = cut_out(image, group)
            return found if found and _usable(report.seller, found[0]) else None
        except (hf.AIError, OSError) as e:
            return e

    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(work, buyers[:MAX_PHOTOS]))
    skipped = other = 0
    for result in results:
        if result is None or isinstance(result, Exception):
            skipped += 1
            continue
        photo = result[0]
        _compare(report.seller, photo)
        if photo.tone > OTHER_OPTION:
            other += 1
        else:
            report.buyers.append(photo)
    if skipped:
        report.notes.append(f"구매자 사진 {skipped}장은 포장된 상태이거나 같은 옷인지 확인하기 어려워 제외했어요.")
    if other:
        report.notes.append(f"구매자 사진 {other}장은 색이 크게 달라 다른 색상 옵션으로 보고 제외했어요.")
    if report.buyers:
        report.summary = _summary(report.buyers)
    return report
