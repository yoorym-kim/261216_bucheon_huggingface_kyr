# ♟️ CHECKMATE

> **"좋다는 말은 누구나 하니까, 진짜 근거를 확인하세요."**
>
> Hugging Face AI 모델을 통해 상품 상세페이지의 광고 문구를 소재, 구매 후기, 사진과 비교하고 근거를 보여주는 쇼핑 상품 검증 웹 서비스입니다.

"보풀 걱정 없는 프리미엄 니트"라더니 한 번 입고 보풀이 생기고, 별점 5점 후기를 열어 보니 "까끌거려요!"가 적혀 있습니다.
광고는 자신만만한데, 그 말이 **무엇을 근거로 한 말인지**는 아무도 알려주지 않습니다. 🧐

**CHECKMATE**에 상품 주소를 넣으면 품질 광고 문구를 하나씩 찾아 근거와 맞춰 보고, 어디에서 나온 근거인지 출처까지 함께 보여줍니다.

<!-- 서비스 카드용 대표 화면
![CHECKMATE 첫 화면](images/01_home.png)
-->

### ☘️ Tech Stack

<p><img src="https://img.shields.io/badge/Python-3776AB?style=flat&logo=python&logoColor=white" alt="Python"> <img src="https://img.shields.io/badge/Streamlit-FF4B4B?style=flat&logo=streamlit&logoColor=white" alt="Streamlit"> <img src="https://img.shields.io/badge/Hugging_Face-FFD21E?style=flat&logo=huggingface&logoColor=black" alt="Hugging Face"> <img src="https://img.shields.io/badge/BeautifulSoup-34336B?style=flat&logoColor=white" alt="BeautifulSoup"><br/><img src="https://img.shields.io/badge/Qwen4-615CED?style=flat&logo=qwen&logoColor=white" alt="Qwen"> <img src="https://img.shields.io/badge/Gemma_4-4285F4?style=flat&logo=google&logoColor=white" alt="Gemma"> <img src="https://img.shields.io/badge/SegFormer-76B900?style=flat&logo=nvidia&logoColor=white" alt="SegFormer"> <img src="https://img.shields.io/badge/Claude_Code-D97757?style=flat&logo=claude&logoColor=white" alt="Claude Code"></p>

## 기능

1. **이미지 속 광고 문구까지 읽기**: 긴 상세 이미지 안의 글자까지 AI가 읽어 품질 광고 문구와 혼용률을 찾습니다.<br/>
   문구가 적힌 원본 이미지도 바로 펼쳐 볼 수 있습니다.
2. **광고 문구 5단계 판정**: 문구마다 반대 근거와 뒷받침 근거를 좌우로 비교해 5단계로 판정합니다.<br/>
   보풀, 촉감, 신축성, 비침 등 14개 항목을 다루며, 판정은 AI가 아니라 정해진 규칙이 합니다.
3. **별점 뒤에 숨은 불만 찾기**: 별점 4~5점 후기 속에 적힌 불만을 찾아 따로 모아 보여줍니다.<br/>
   항목별로 불만과 만족 후기 수도 비교합니다.
4. **판매자·구매자 사진 색 비교**: 사진에서 옷만 오려내 실제 색조와 밝기 차이를 계산합니다.<br/>
   포장된 사진이나 다른 옷을 찍은 사진은 비교에서 뺍니다.
5. **구매 전 확인 목록**: 근거가 부족하거나 불만이 반복된 점을 판매자에게 물어볼 질문으로 바꿔 줍니다.
6. **원단 사진 관찰**: 원단을 가까이 찍은 사진에서 짜임과 잔털처럼 눈에 보이는 특징을 설명합니다.
7. **캡처나 글로 분석**: 주소로 수집할 수 없는 쇼핑몰은 상세페이지 캡처나 글을 넣어 분석합니다.
8. **후기 더해 다시 분석**: 다른 곳에서 본 후기와 사진을 붙여넣어 함께 분석합니다.

### 판정 기준

위에서부터 차례로 확인해 처음 맞는 것으로 정합니다.

| 판정 | 기준 |
|---|---|
| 상충 정보 | 같은 페이지에 광고와 어긋나는 정보가 있음. 또는 반대 후기가 2개 이상이면서 관련 후기의 20% 이상 |
| 근거 확인 | 광고를 뒷받침하는 시험·인증 정보가 적혀 있음 |
| 일부 근거 | 관련 상품 정보, 절반 이상을 차지하는 유리한 소재, 일치하는 후기 2개 이상 중 하나가 있음 |
| 판단 불가 | 혼용률도, 관련 정보나 후기도 없음 |
| 근거 부족 | 그 밖에 뒷받침할 자료를 찾지 못함 |

<sub>참고: 정보가 부족하다는 것이 광고가 거짓이라는 뜻은 아닙니다.</sub>

### 지원 쇼핑몰

| 방법 | 쇼핑몰 | 구매 후기 |
|---|---|---|
| 주소 입력 | 29CM | 공개 페이지에 담긴 만큼 자동 수집 |
| 주소 입력 | 룩파인, 육육걸즈, 핫핑, 인사일런스 | 직접 붙여넣기 |
| 캡처나 글 | 무신사, 쿠팡, 스마트스토어, 지그재그, 에이블리 등 자동 수집을 막은 곳 | 직접 붙여넣기 |

## 파일 구성

| 파일 | 역할 |
|---|---|
| `app.py` | 입력부터 결과까지 전체 흐름 (Streamlit) |
| `view.py`, `style.css` | 리포트 화면과 체스판 디자인 |
| `report.py` | 수집한 상품을 분석해 리포트 한 장으로 묶기 |
| `collect.py` | 상품 정보, 이미지, 후기 수집 (robots.txt 확인) |
| `extract.py` | 글과 이미지에서 광고 문구, 혼용률, 원단 특징 찾기 |
| `reviews.py` | 후기를 항목별 불만과 만족으로 분류 |
| `photos.py` | 사진에서 옷만 오려 색 비교 |
| `verify.py` | 광고 문구와 근거를 연결하고 5단계로 판정 |
| `materials.json` | 소재별 일반 특성 |
| `hf.py` | Hugging Face 모델 호출, 실패하면 예비 모델로 전환 |
| `tests/` | 자동 테스트 |
| `.streamlit/config.toml` | 남보라 테마와 글꼴 |
| `requirements.txt` | 필요한 라이브러리 목록 |
| `.env.example` | HF 토큰 입력 양식 |
| `.gitignore` | `.env` 등 깃에 올리지 않을 목록 |

## 설치

Python 3.11에서 만들고 확인했습니다.

```bash
git clone https://github.com/yoorym-kim/261216_bucheon_huggingface_kyr.git
cd 261216_bucheon_huggingface_kyr
pip install -r requirements.txt
```

## HF 토큰 설정 (HF_TOKEN)

1. [huggingface.co/settings/tokens](https://huggingface.co/settings/tokens)에서 **Inference Providers 권한**이 있는 토큰을 발급받습니다.
2. `.env.example`을 복사해 `.env` 파일을 만들고 토큰을 넣습니다.

```
HF_TOKEN=hf_여기에-본인-토큰
```

> `.env`는 `.gitignore`에 등록되어 있어 깃허브에 올라가지 않습니다.
> 분석할 때마다 본인 계정의 Inference Providers 크레딧을 사용합니다.

## 실행

```bash
streamlit run app.py
```

브라우저에서 `http://localhost:8501`이 열립니다. **예시 상품으로 먼저 보기**를 누르면 바로 체험할 수 있습니다. 종료는 터미널에서 `Ctrl + C`.

테스트는 `pip install pytest` 후 `python -m pytest tests`로 실행합니다. AI를 실제로 호출하지 않아 크레딧이 들지 않습니다.

## 동작 흐름도 (Flowchart)

```mermaid
flowchart TD
    A[상품 주소 입력<br/>또는 예시 상품 고르기] --> B{수집이 허용된<br/>페이지?}
    B -- 아니오 --> M[상세페이지 캡처나<br/>글 붙여넣기]
    B -- 예 --> C[상품 정보 · 이미지 · 후기 수집]

    M --> D[광고 문구와 혼용률 찾기<br/>Qwen4]
    C --> D
    C --> E[후기를 불만과 만족으로<br/>분류 · Qwen4]
    C --> F[사진에서 옷만 오려 색 비교<br/>SegFormer + 코드]
    X([다른 곳에서 본<br/>후기 · 사진 더하기]) -.-> E
    X -.-> F

    D --> L[원단 사진 관찰]
    D --> G[소재 · 상품 정보 · 후기와<br/>맞춰 5단계 판정<br/>코드 규칙]
    E --> G
    E --> H[별점 뒤에 숨은 불만]
    F --> I[판매자 · 구매자 사진 비교]

    L --> R[[분석 리포트]]
    G --> R
    H --> R
    I --> R

    R -.-> Y1([광고 문구가 적힌<br/>원본 이미지 보기])
    R -.-> Y2([후기 문장<br/>모두 보기])
    R -.-> Y3([구매 전<br/>확인 목록])

    classDef extra fill:#F8F8FB,stroke:#8280B8,stroke-dasharray:4 3,color:#34336B
    classDef report fill:#34336B,stroke:#15162E,color:#fff
    class X,Y1,Y2,Y3 extra
    class R report
```

<sub>점선은 부가 기능입니다. Qwen4가 응답하지 않으면 예비 모델 Gemma 4가 대신 답합니다.</sub>

## 실행 화면

### 시작하기

| 첫 화면 | 예시 상품 고르기 · 분석 진행 상황 |
|:---:|:---:|
| <img src="images/01_home.png" width="430" alt="주소 입력창과 기능 소개가 있는 첫 화면"> | <img src="images/02_examples.png" width="430" alt="예시 상품 세 개를 펼친 화면"><br/><img src="images/03_progress.png" width="430" alt="분석 진행 상황을 알려주는 화면"> |

### 분석 리포트

| 상품 정보와 요약 · 구매 전 확인 목록 | 광고 문구 검증 |
|:---:|:---:|
| <img src="images/04_product.png" width="430" alt="상품 사진, 가격, 혼용률과 요약 화면"><br/><img src="images/09_checklist.png" width="430" alt="구매 전 확인 목록 화면"> | <img src="images/05_claim.png" width="430" alt="반대 근거와 뒷받침 근거를 좌우로 나눈 화면"> |
| **별점 뒤에 숨은 불만** | **판매자 사진과 구매자 사진** |
| <img src="images/06_reviews.png" width="430" alt="별점 높은 후기 속 불만과 항목별 불만, 만족 수 화면"> | <img src="images/07_photos.png" width="430" alt="옷만 오려낸 판매자와 구매자 사진의 색 비교 화면"> |

### 펼쳐서 더 보기

| 후기 문장 모두 보기 | 광고 문구가 적힌 이미지 보기 |
|:---:|:---:|
| <img src="images/10_all_reviews.png" width="430" alt="항목별 불만과 만족 후기를 모두 펼친 화면"> | <img src="images/11_claim_image.png" width="430" alt="광고 문구가 적힌 원본 이미지를 펼친 화면"> |

### 부가 기능

| 캡처나 글로 분석 · 다른 곳에서 본 후기 더하기 | 글로 분석한 결과 |
|:---:|:---:|
| <img src="images/12_manual_input.png" width="430" alt="상세페이지 내용을 붙여넣은 화면"><br/><img src="images/14_add_reviews.png" width="430" alt="후기와 사진을 더하는 화면"> | <img src="images/13_manual_claim.png" width="430" alt="도톰하다는 광고와 두께감 얇음 표기의 모순을 찾은 화면"> |

| AI가 원단 사진에서 본 모습 |
|:---:|
| <img src="images/08_fabric.png" width="600" alt="원단 확대 사진과 눈에 보이는 특징 설명 화면"> |

<sub>화면 속 상품 정보와 사진의 권리는 각 판매자와 작성자에게 있으며, 수업 과제의 실행 예시로만 사용했습니다. 글로 분석한 화면의 문구는 직접 만든 예시입니다.</sub>

## 사용 모델

모두 Hugging Face Inference Providers로 호출합니다.

| 모델 | 쓰는 곳 | 라이선스 |
|---|---|---|
| [`Qwen/Qwen4-35B-A3B`](https://huggingface.co/Qwen/Qwen4-35B-A3B) | 이미지 읽기, 광고 문구와 후기 분석, 같은 옷인지 확인 | Apache-2.0 |
| [`google/gemma-4-31B-it`](https://huggingface.co/google/gemma-4-31B-it) | Qwen4가 응답하지 않을 때 예비 | Apache-2.0 |
| [`sayeed99/segformer_b3_clothes`](https://huggingface.co/sayeed99/segformer_b3_clothes) | 사진에서 옷 영역 찾기 | MIT |

<sub>참고: 소재 특성은 일반 지식이며, 사진의 색은 조명과 카메라에 따라 달라질 수 있습니다. AI가 분석하므로 같은 상품도 결과가 조금씩 다를 수 있습니다. 지금은 의류에 맞춰져 있고, 다른 판매처의 같은 상품을 찾아 비교하는 기능은 아직 없습니다.</sub>

## 구현 방식

**"AI는 읽고, 판단은 코드가 한다"** 를 원칙으로 만들었습니다.
글자와 문맥을 이해하는 일은 AI가 맡고, 사실 확인과 계산, 판정은 항상 같은 기준으로 움직이는 코드가 맡습니다.

| 단계 | AI가 하는 일 | 코드가 하는 일 |
|---|---|---|
| 수집 | | 수집 허용 확인, 상품 정보와 이미지, 후기 추출 |
| 추출 | 이미지 속 글자 옮기기, 광고 문구와 혼용률 찾기 | 긴 이미지 나누기, 원문에 있는 문장인지 대조 |
| 후기 | 품질 경험을 항목별 불만과 만족으로 분류 | 인용문 대조, 중복 제거, 별점과 비교 |
| 사진 | 옷 영역 찾기, 같은 옷인지 확인 | 옷만 오리기, 색조와 밝기 차이 계산 |
| 검증 | 광고 문구와 관련된 상품 정보 연결 | 5단계 판정, 요약과 확인 목록 작성 |

### 1. 긴 상세 이미지를 글자가 잘리지 않게 읽기

- 쇼핑몰 광고 문구는 대부분 세로로 긴 이미지 안에 있습니다. 통째로 보내면 글자가 뭉개지고, 일정한 높이로 자르면 문장이 끊깁니다.
- 가로줄마다 밝기 차이를 구해 **빈 여백을 찾아 그 자리에서 자르고**, 아무 내용이 없는 조각은 보내지 않습니다.
- 조각은 최대 8개씩 동시에 읽습니다. 너무 길면 광고 문구가 있는 앞쪽과 소재표가 있는 뒤쪽을 우선합니다.

### 2. AI가 지어낸 말을 걸러내기

- AI가 찾은 광고 문구와 후기는 **원문에 글자 그대로 있는지 대조**하고, 없으면 버립니다. 출처 번호가 틀리면 실제 위치로 바로잡습니다.
- 혼용률은 원문에 그 숫자가 있을 때만 인정합니다.
- 판매자가 같은 자랑을 되풀이한 문장은 근거에서 뺍니다. 광고를 광고의 근거로 삼지 않기 위해서입니다.
- 상품 페이지나 후기 안에 AI를 향한 지시문이 있어도 따르지 않도록 자료와 지시를 구분했습니다.

### 3. 후기 몇 개에 휘둘리지 않는 판정

- 불만이 한두 개 있다고 바로 상충으로 보지 않습니다. 반대 후기가 **2개 이상이면서 관련 후기의 20% 이상**일 때만 상충 정보로 판정합니다.
- 한 사람이 같은 이야기를 여러 번 적어도 한 번만 셉니다.
- 소재 일반 지식은 실제 확인한 근거와 섞이지 않게 화면에서도 따로 묶었습니다.

### 4. 조명과 배경에 덜 흔들리는 색 비교

- 사진 전체를 비교하면 배경색이 섞입니다. SegFormer로 **옷 영역만 오려낸 뒤** 떨어져 나온 작은 조각을 지우고, 그림자나 로고의 영향이 적은 중앙값으로 대표 색을 정합니다.
- RGB를 사람이 느끼는 색 차이에 가까운 **Lab 색 공간**으로 바꿔 색조와 밝기를 따로 계산합니다. 어둡게 찍힌 사진을 다른 색으로 오해하는 일을 줄여 줍니다.
- 포장된 사진, 다른 옷을 찍은 사진, 다른 색상 옵션으로 보이는 사진은 비교에서 뺍니다.

### 5. 직접 시험해 보고 고른 모델과 설정

| 시험한 것 | 결과 | 적용 |
|---|---|---|
| 후기 분류: mDeBERTa 제로샷과 Qwen4 (직접 만든 후기 18개) | 0개 정답, 17개 정답 | Qwen4 사용 |
| Qwen4의 긴 추론 끄기 (같은 질문) | 19초 → 2초, 약 3,000 → 450토큰 | 모든 호출에 적용 |
| AI에게 사진 두 장의 색이 같은지 묻기 | 다른 색도 "일치"라고 답함 | 색은 코드로 계산 |

### 6. 빠르고, 일부가 실패해도 멈추지 않게

- 광고 문구, 후기, 사진을 **동시에 분석**해 보통 10~30초 안에 결과가 나옵니다.
- Qwen4가 응답하지 않거나 답변 형식이 깨지면 Gemma 4로 자동 전환합니다. 후기나 사진 분석이 실패해도 나머지 결과는 보여줍니다.
- 후기를 더해 다시 분석할 때는 이미 읽은 광고 문구를 재사용해 시간과 크레딧을 아낍니다.

### 7. 안전한 수집

- robots.txt를 확인해 허용된 페이지만 읽고, AI 입력을 거부한 사이트(`ai-input=no`)도 분석하지 않습니다. 로그인이나 차단은 우회하지 않습니다.
- 내부망 주소 요청을 막고, 페이지가 다른 주소로 이동할 때마다 허용 여부를 다시 확인합니다.
- 수집한 글은 화면에 넣기 전에 처리해, 페이지에 섞인 HTML이나 스크립트가 실행되지 않습니다.
- 수집한 내용은 파일이나 DB로 저장하지 않고, 같은 상품을 다시 볼 때를 위해 메모리에 최대 1시간만 보관합니다.

### 8. 자동 테스트 48개

판정 기준의 경계값, robots.txt 규칙, 지어낸 인용문 제거, 색 계산, 실제 화면 동작을 AI 호출 없이 검사합니다.
