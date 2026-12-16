"""리포트 화면. 수집한 글은 모두 이스케이프한 뒤 보여준다."""
import base64
from html import escape
from pathlib import Path

import streamlit as st

from report import Report, checklist, overview
from verify import CONFIRMED, CONFLICT, LACKING, PARTIAL, UNKNOWN, main_material

STYLE = Path(__file__).parent / "style.css"
CLASS = {CONFIRMED: "ok", PARTIAL: "some", LACKING: "lack", CONFLICT: "clash", UNKNOWN: "unknown"}
FIBER_COLORS = ["#34336B", "#8280B8", "#C8C7E0", "#15162E", "#9596AC", "#E1E0EE"]
SHOWN = 3  # 반대와 뒷받침 칸에 각각 보여줄 근거 수


def style() -> None:
    st.html(f"<style>{STYLE.read_text(encoding='utf-8')}</style>")


def _uri(data: bytes, kind: str = "jpeg") -> str:
    return f"data:image/{kind};base64,{base64.b64encode(data).decode()}"


def _text(value) -> str:
    return escape(str(value)).replace("\n", "<br>")


def header() -> None:
    # 오른쪽 판은 폰이 지키는 퀸에게 구석의 킹이 잡힌 체크메이트 장면이다
    pieces = "".join(f'<span class="{c}">{p}\ufe0e</span>' for c, p in
                     (("king", "♚"), ("queen", "♛"), ("rook", "♜"), ("pawn", "♟")))
    st.html(
        '<header class="cm-head"><div><h1>CHECKMATE</h1>'
        "<p>좋다는 말은 누구나 하니까,<br>진짜 근거를 확인하세요.</p></div>"
        f'<div class="cm-board" aria-hidden="true">{pieces}</div></header>'
    )


def _info(text: str) -> str:
    """누르면 펼쳐지는 작은 안내 버튼."""
    return f'<details class="cm-info"><summary aria-label="안내 보기">i</summary><span>{_text(text)}</span></details>'


def intro() -> None:
    """분석 전 첫 화면: 이 서비스가 하는 일을 예시 하나로 보여준다."""
    steps = [("read", "읽기", "상세페이지의 글과 이미지에서 광고 문구와 혼용률을 찾아요."),
             ("match", "맞춰보기", "소재 특성, 상품 정보, 구매 후기를 문구마다 비교해요."),
             ("compare", "비교하기", "판매자 사진과 구매자 사진에서 옷만 오려 색을 비교해요.")]
    cards = "".join(f'<li class="{icon}"><b>{t}</b>{d}</li>' for icon, t, d in steps)
    st.html(
        '<section class="cm-intro"><div class="say"><small>판매자의 말</small><q>보풀 걱정 없는 프리미엄 니트</q></div>'
        '<div class="real"><small>구매자의 말 <span>★★★★★</span></small><q>한 번 입었는데 보풀이 생겼어요</q></div>'
        '</section><p class="cm-note">별점 뒤에 숨은 차이를 찾아 근거와 함께 보여드려요. (이해를 돕기 위한 예시)</p>'
        f'<ul class="cm-steps">{cards}</ul>'
    )


def _section(title: str, note: str = "", info: str = "") -> None:
    extra = f"<p>{_text(note)}</p>" if note else ""
    st.html(f'<div class="cm-section"><h2>{_text(title)}{_info(info) if info else ""}</h2>{extra}</div>')


def _product(r: Report) -> None:
    p = r.product
    image = ""
    if p.image.startswith("https://"):
        image = f'<img src="{escape(p.image)}" alt="상품 사진" referrerpolicy="no-referrer">'
    elif p.images:
        image = f'<img src="{_uri(p.images[0])}" alt="올린 이미지">'
    rows = [("브랜드", p.brand), ("판매처", p.seller), ("가격", f"{p.price:,}원" if p.price else "")]
    facts = "".join(f"<div><dt>{k}</dt><dd>{_text(v or '확인하지 못함')}</dd></div>" for k, v in rows)

    material, bar = main_material(r.extracted), ""
    if material:
        known = [f for f in material["fibers"] if f["percent"]]
        parts = "".join(
            f'<i style="width:{min(f["percent"], 100)}%;background:{FIBER_COLORS[i % 6]}"></i>'
            for i, f in enumerate(known)
        )
        names = "".join(
            f'<li><b style="background:{FIBER_COLORS[i % 6]}"></b>{_text(f["name"])} '
            f'{f["percent"]:g}%</li>' if f["percent"] else f'<li>{_text(f["name"])}</li>'
            for i, f in enumerate(known + [f for f in material["fibers"] if not f["percent"]])
        )
        where = r.extracted.section(material["section"]).source
        bar = (
            f'<div class="cm-fiber"><h3>소재 ({_text(material["part"])})</h3>'
            f'<div class="cm-bar">{parts}</div><ul>{names}</ul><small>출처: {_text(where)}</small></div>'
        )
    else:
        bar = '<div class="cm-fiber"><h3>소재</h3><p>혼용률을 확인하지 못했어요.</p></div>'
    link = ""
    if p.source.startswith(("http://", "https://")):
        link = f'<a href="{escape(p.source)}" target="_blank" rel="noopener noreferrer">상품 페이지 열기</a>'
    st.html(
        f'<section class="cm-card cm-product">{image}<div><h2>{_text(p.name or "직접 입력한 상품")}</h2>'
        f"<dl>{facts}</dl>{bar}{link}</div></section>"
    )


def _overview(r: Report) -> None:
    empty = {"확인된 정보": "아직 확인된 정보가 없어요.", "주의할 점": "발견된 내용이 없어요.",
             "더 확인할 점": "없어요."}
    columns = ""
    for (title, items), tone in zip(overview(r).items(), ("ok", "clash", "lack")):
        body = "".join(f"<li>{_text(i)}</li>" for i in items) or f'<li class="none">{empty[title]}</li>'
        columns += f'<div class="{tone}"><h3>{title}</h3><ul>{body}</ul></div>'
    st.html(f'<section class="cm-overview">{columns}</section>')


def _side(tone: str, title: str, rows: list[dict], limit: int | None) -> str:
    items = ""
    for e in rows[:limit]:
        source = e["source"]
        if e["kind"] == "구매 후기":
            source = "구매 후기" + (f" · 별점 {e['rating']}점" if e.get("rating") else "")
        items += f"<li>{_text(e['text'])}<small>{_text(source)}</small></li>"
    left = len(rows) - len(rows[:limit])
    if left:
        items += f'<li class="none">외 {left}개는 아래 ‘후기 문장 모두 보기’에 있어요.</li>'
    items = items or '<li class="none">찾지 못했어요.</li>'
    return f'<div class="{tone}"><h4>{title}<b>{len(rows)}</b></h4><ul>{items}</ul></div>'


def _versus(minus: list[dict], plus: list[dict], titles: tuple[str, str], limit: int | None = None) -> str:
    """왼쪽에는 반대, 오른쪽에는 뒷받침하는 근거를 나란히 놓는다."""
    if not minus and not plus:
        return ""
    return f'<div class="cm-versus">{_side("minus", titles[0], minus, limit)}{_side("plus", titles[1], plus, limit)}</div>'


def _knowledge(rows: list[dict]) -> str:
    """이 상품에서 확인한 근거가 아닌 소재 일반 지식은 따로 묶는다."""
    items = "".join(f"<li>{_text(e['text'])}</li>" for e in rows)
    return f'<aside class="cm-know"><h4>소재 일반 지식</h4><ul>{items}</ul></aside>' if items else ""


def _claims(r: Report) -> None:
    _section("광고 문구 검증", info="정보가 부족하다는 것은 광고가 거짓이라는 뜻이 아니에요.")
    if not r.results:
        st.info("품질을 내세운 광고 문구를 찾지 못했어요. 아래에서 소재와 후기 내용을 확인해 보세요.")
        return
    for x in r.results:
        traits = [e for e in x.evidence if e["kind"] == "소재 특성"]
        # 상품 정보에서 나온 근거를 후기보다 먼저 보여준다
        found = sorted((e for e in x.evidence if e not in traits), key=lambda e: e["kind"] == "구매 후기")
        minus, plus = ([e for e in found if e["effect"] == mark] for mark in "-+")
        quotes = "".join(
            f"<blockquote>“{_text(q['quote'])}”<small>{_text(r.extracted.section(q['section']).source)}</small></blockquote>"
            for q in x.quotes
        )
        with st.container(key=f"claim_{CLASS[x.verdict]}_{r.results.index(x)}"):
            st.html(
                f'<article><div class="cm-top"><h3>{_text(x.topic)}</h3>'
                f'<strong class="cm-badge {CLASS[x.verdict]}">{x.verdict}</strong></div>'
                f'{quotes}<div class="cm-sum">{_text(x.summary)}{_info(x.caution)}</div>'
                f"{_versus(minus, plus, ('반대', '뒷받침'), SHOWN)}{_knowledge(traits)}</article>"
            )
            tiles = {q["section"]: r.extracted.section(q["section"]).image for q in x.quotes}
            tiles = [t for t in tiles.values() if t]
            if tiles:
                with st.expander("이 문구가 적힌 이미지 보기"):
                    for tile in tiles:
                        st.image(tile, width=480)


def _reviews(r: Report) -> None:
    v = r.reviews
    total = r.product.review_total
    scope = f"후기 {v.count}개를 분석했어요."
    if total and total > v.count:
        scope += f" 판매처에 표시된 전체 후기는 {total}개예요."
    _section("구매 후기", scope if v.count else "")
    if not v.count:
        st.info("이 쇼핑몰에서는 후기를 자동으로 가져올 수 없어요. 맨 아래 부가 기능에 후기를 붙여넣으면 광고와 비교해 드려요.")
        return
    if v.hidden:
        cards = "".join(
            f'<li><span>{"★" * int(h["rating"])}</span><q>{_text(h["text"])}</q><small>{_text(h["topic"])}</small></li>'
            for h in v.hidden[:6]
        )
        st.html(f'<section class="cm-card cm-hidden"><h3>별점만 봤다면 놓쳤을 이야기</h3><ul>{cards}</ul></section>')
    if not v.topics:
        st.write("품질에 관한 이야기는 찾지 못했어요.")
        return
    most = max(len(x["+"]) + len(x["-"]) for x in v.topics.values())
    rows = ""
    for topic, x in sorted(v.topics.items(), key=lambda t: -len(t[1]["-"])):
        good, bad = len(x["+"]), len(x["-"])
        rows += (
            f'<div class="cm-row"><b>{_text(topic)}</b><div class="cm-track">'
            f'<i class="bad" style="width:{bad / most * 100}%"></i><i class="good" style="width:{good / most * 100}%"></i>'
            f"</div><span>불만 {bad} · 만족 {good}</span></div>"
        )
    st.html(f'<section class="cm-card"><h3>후기에 나온 품질 이야기</h3>{rows}</section>')
    with st.expander("후기 문장 모두 보기"):
        for topic, x in v.topics.items():
            st.html(f"<h4>{_text(topic)}</h4>{_versus(x['-'], x['+'], ('불만', '만족'))}")


def _photos(r: Report) -> None:
    ph = r.photos
    if not ph.seller or not ph.buyers:
        return
    _section("판매자 사진과 구매자 사진", ph.summary, "조명과 카메라에 따라 색이 달라질 수 있어 참고용이에요.")

    def figure(photo, title, note):
        color = "#%02x%02x%02x" % photo.rgb
        return (
            f'<figure><div><img src="{_uri(photo.cutout, "png")}" alt="{title}에서 오려낸 옷"></div>'
            f'<i style="background:{color}"></i><figcaption>{title}<small>{note}</small></figcaption></figure>'
        )

    figures = figure(ph.seller, "판매자 사진", "기준 색")
    for i, b in enumerate(ph.buyers, 1):
        light = "더 밝음" if b.light > 8 else "더 어두움" if b.light < -8 else "밝기 비슷"
        figures += figure(b, f"구매자 사진 {i}", f"색조 {b.level} · {light}")
    st.html(f'<section class="cm-photos">{figures}</section>')


def _looks(r: Report) -> None:
    looks = r.extracted.looks
    if not looks:
        return
    _section("AI가 원단 사진에서 본 모습", info="사진에 보이는 것만 적었어요. 촉감이나 성능을 확인한 결과는 아니에요.")
    cards = "".join(
        f'<figure><img src="{_uri(r.extracted.section(x["section"]).image)}" alt="원단 확대 사진">'
        f'<figcaption>{_text(x["text"])}</figcaption></figure>' for x in looks
    )
    st.html(f'<section class="cm-looks">{cards}</section>')


def report(r: Report) -> None:
    _product(r)
    _overview(r)
    _claims(r)
    _reviews(r)
    _photos(r)
    _looks(r)
    items = checklist(r)
    if items:
        _section("구매 전에 확인하세요")
        rows = "".join(f"<li><b>{_text(t)}</b>{_text(a)}</li>" for t, a in items)
        st.html(f'<section class="cm-card cm-check"><ul>{rows}</ul></section>')
    if r.notes:
        with st.expander("분석 범위와 확인하지 못한 것"):
            for n in r.notes:
                st.markdown(f"- {escape(n)}")
