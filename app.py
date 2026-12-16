"""CHECKMATE: 상품 광고 문구를 실제 근거와 비교하는 서비스 (Streamlit)."""
import streamlit as st

import view
from collect import CollectError, Product, from_input, from_url, split_reviews
from hf import AIError
from report import run

EXAMPLES = {
    "카디건 (29CM)": "https://www.29cm.co.kr/products/4201480",
    "슬랙스 (룩파인)": "https://www.lookpine.com/product/made-미네뜨-하이웨스트-부츠컷-슬랙스-ver2/5550/category/1/display/2/",
    "니트 (29CM)": "https://www.29cm.co.kr/products/4194095",
}

st.set_page_config(page_title="CHECKMATE", page_icon="♟", layout="centered")
view.style()
view.header()


@st.cache_data(ttl=3600, max_entries=20, show_spinner=False)
def load(url: str) -> Product:
    """같은 상품을 다시 볼 때 쇼핑몰에 또 요청하지 않는다."""
    return from_url(url)


def start(make, reviews: str, photos) -> None:
    """수집부터 리포트까지 실행하고 결과를 저장한다."""
    st.session_state.pop("report", None)
    with st.status("상품 정보를 모으고 있어요.", expanded=True) as status:
        try:
            product = make()
            product.reviews += split_reviews(reviews)
            st.session_state.report = run(product, [f.getvalue() for f in photos or []], st.write)
            status.update(label="분석이 끝났어요.", state="complete", expanded=False)
        except (CollectError, AIError) as e:
            status.update(label="분석하지 못했어요.", state="error")
            st.error(str(e))


by_url, by_hand = st.tabs(["상품 주소로 분석", "캡처나 글로 분석"])
with by_url:
    url = st.text_input("상품 상세페이지 주소", placeholder="https://www.29cm.co.kr/products/…")
    go_url = st.button("분석하기", type="primary", key="go_url")
    with st.container(horizontal=True, vertical_alignment="center"):
        st.caption("예시로 해보기")
        picked = [link for name, link in EXAMPLES.items() if st.button(name)]
with by_hand:
    st.caption("무신사, 쿠팡, 스마트스토어처럼 자동 수집을 막은 쇼핑몰은 이렇게 분석해 주세요.")
    files = st.file_uploader("상세페이지 캡처", ["jpg", "jpeg", "png", "webp"], accept_multiple_files=True)
    text = st.text_area("상세페이지 내용", placeholder="광고 문구, 소재, 세탁 방법 등을 붙여넣어 주세요.", height=140)
    go_hand = st.button("분석하기", type="primary", key="go_hand")

with st.expander("후기 추가하기 (선택)"):
    pasted = st.text_area("구매 후기", placeholder="한 줄에 하나씩, 또는 빈 줄로 나눠 붙여넣어 주세요.", height=120)
    shots = st.file_uploader(
        "구매자 후기 사진", ["jpg", "jpeg", "png", "webp"], accept_multiple_files=True,
        help="판매자 사진과 색을 비교해요. 옷만 오려내 쓰고 사진은 저장하지 않아요.",
    )

if picked:
    start(lambda: load(picked[0]), pasted, shots)
elif go_url:
    start(lambda: load(url), pasted, shots)
elif go_hand:
    start(lambda: from_input(text, [f.getvalue() for f in files or []]), pasted, shots)

if "report" in st.session_state:
    view.report(st.session_state.report)
else:
    view.intro()
