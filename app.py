"""CHECKMATE: 상품 광고 문구를 실제 근거와 비교하는 서비스 (Streamlit)."""
from copy import deepcopy

import streamlit as st

import view
from collect import CollectError, Product, from_input, from_url, split_reviews
from hf import AIError
from report import run

IMAGES = ["jpg", "jpeg", "png", "webp"]
EXAMPLES = {
    "카디건 (29CM)": "https://www.29cm.co.kr/products/4201480",
    "슬랙스 (룩파인)": "https://www.lookpine.com/product/made-미네뜨-하이웨스트-부츠컷-슬랙스-ver2/5550/category/1/display/2/",
    "니트 (29CM)": "https://www.29cm.co.kr/products/4194095",
}
SUPPORT = """**주소만으로 확인한 쇼핑몰**  
29CM, 룩파인, 육육걸즈, 핫핑, 인사일런스. 수집을 허용한 다른 쇼핑몰도 시도해 볼 수 있어요.
구매 후기 자동 수집은 29CM에서만 돼요.

**캡처나 글로 분석해야 하는 쇼핑몰**  
무신사, 쿠팡, 스마트스토어, 지그재그, 에이블리, W컨셉, SSG, 11번가처럼 자동 수집을 막은 곳"""

st.set_page_config(page_title="CHECKMATE", page_icon="♟", layout="centered")
view.style()
view.header()


@st.cache_data(ttl=3600, max_entries=20, show_spinner=False)
def load(url: str) -> Product:
    """같은 상품을 다시 볼 때 쇼핑몰에 또 요청하지 않는다."""
    return from_url(url)


def start(make, photos=(), extracted=None) -> None:
    """수집부터 리포트까지 실행하고 결과를 저장한다."""
    with st.status("상품 정보를 모으고 있어요.", expanded=True) as status:
        try:
            product = make()
            st.session_state.report = run(product, [f.getvalue() for f in photos], st.write, extracted)
            if not extracted:
                st.session_state.base = deepcopy(product)  # 후기를 더하기 전의 상품
            status.update(label="분석이 끝났어요.", state="complete", expanded=False)
        except (CollectError, AIError) as e:
            status.update(label="분석하지 못했어요.", state="error")
            st.error(str(e))


by_url, by_hand = st.tabs(["상품 주소로 분석", "캡처나 글로 분석"])
with by_url:
    url = st.text_input("상품 상세페이지 주소", placeholder="https://", help=SUPPORT)
    with st.container(horizontal=True, vertical_alignment="center"):
        go_url = st.button("분석하기", type="primary", key="go_url")
        st.space("stretch")
        st.caption("예시 상품", width="content")
        picked = [link for name, link in EXAMPLES.items() if st.button(name)]
    st.caption("주소만으로 되는 곳: 29CM, 룩파인, 육육걸즈, 핫핑, 인사일런스. 그 밖의 쇼핑몰은 물음표 안내를 확인해 주세요.")
with by_hand:
    st.caption("무신사, 쿠팡, 스마트스토어처럼 자동 수집을 막은 쇼핑몰은 이렇게 분석해 주세요.")
    files = st.file_uploader("상세페이지 캡처", IMAGES, accept_multiple_files=True)
    text = st.text_area("상세페이지 내용", placeholder="광고 문구, 소재, 세탁 방법 등을 붙여넣어 주세요.", height=140)
    go_hand = st.button("분석하기", type="primary", key="go_hand")

progress = st.container()
if picked or go_url or go_hand:
    st.session_state.pop("report", None)
    with progress:
        if go_hand:
            start(lambda: from_input(text, [f.getvalue() for f in files or []]))
        else:
            start(lambda: load(picked[0] if picked else url))

if "report" not in st.session_state:
    view.intro()
    st.stop()

page = st.empty()
with st.container(key="extra"):
    with st.expander("부가 기능: 다른 곳에서 본 후기도 함께 분석하기"):
        st.caption("붙여넣은 내용은 이 분석에만 쓰고, 쇼핑몰에 올리거나 저장하지 않아요.")
        pasted = st.text_area("구매 후기", placeholder="한 줄에 하나씩, 또는 빈 줄로 나눠 붙여넣어 주세요.", height=120)
        shots = st.file_uploader(
            "구매자 후기 사진", IMAGES, accept_multiple_files=True, help="옷만 오려내 판매자 사진과 색을 비교해요."
        )
        if st.button("후기를 더해 다시 분석하기", disabled=not (pasted.strip() or shots)):

            def add_reviews() -> Product:
                product = deepcopy(st.session_state.base)
                product.reviews += split_reviews(pasted)
                return product

            start(add_reviews, shots or [], st.session_state.report.extracted)
with page.container():
    view.report(st.session_state.report)
