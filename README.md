# ♟️ CHECKMATE (261216_bucheon_huggingface_kyr)

> **"좋다는 말은 누구나 하니까, 진짜 근거를 확인하세요."**

"보풀 걱정 없는 프리미엄 니트"라더니 한 번 입고 보풀이 생기고, 별점 5점 후기를 열어 보니 "까끌거려요!"가 적혀 있습니다.
광고는 자신만만한데, 그 말이 **무엇을 근거로 한 말인지**는 아무도 알려주지 않습니다. 🧐

**CHECKMATE**는 Hugging Face의 AI 모델로 만든 온라인 쇼핑 상품 검증 서비스입니다.
상품 주소를 넣으면 상세페이지의 품질 광고 문구를 찾아 소재, 상품 정보, 구매 후기, 사진과 하나씩 맞춰 보고 근거와 출처를 함께 보여줍니다.

### ☘️ Tech Stack

![Python](https://img.shields.io/badge/Python-3776AB?style=flat&logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?style=flat&logo=streamlit&logoColor=white)
![Hugging Face](https://img.shields.io/badge/Hugging_Face-FFD21E?style=flat&logo=huggingface&logoColor=black)
![BeautifulSoup](https://img.shields.io/badge/BeautifulSoup-34336B?style=flat&logoColor=white)<br/>
![Qwen](https://img.shields.io/badge/Qwen4-615CED?style=flat&logo=qwen&logoColor=white)
![Gemma](https://img.shields.io/badge/Gemma_4-4285F4?style=flat&logo=google&logoColor=white)
![SegFormer](https://img.shields.io/badge/SegFormer-76B900?style=flat&logo=nvidia&logoColor=white)
![Claude Code](https://img.shields.io/badge/Claude_Code-D97757?style=flat&logo=claude&logoColor=white)

## 기능

1. **이미지 속 광고 문구까지 읽기**:
   상세페이지의 글은 물론 긴 상세 이미지 안의 글자도 읽어 품질 광고 문구와 혼용률을 찾습니다. 문구가 적힌 이미지도 바로 볼 수 있습니다.
2. **광고 문구 5단계 판정**:
   보풀, 촉감, 신축성, 비침 등 14개 항목으로 나눠 근거를 왼쪽(반대)과 오른쪽(뒷받침)에 나란히 보여줍니다. 판정은 AI가 아니라 정해진 규칙이 합니다.
3. **별점 뒤에 숨은 불만 찾기**:
   별점 4~5점 후기에 적힌 불만을 따로 모으고, 항목별로 불만과 만족 후기 수를 비교합니다.
4. **판매자 사진과 구매자 사진 비교**:
   사진에서 옷만 오려내 실제 색을 나란히 놓고 색조와 밝기 차이를 계산합니다.
5. **원단 사진 관찰**:
   원단을 가까이 찍은 사진에서 짜임과 잔털처럼 눈에 보이는 특징만 설명합니다.
6. **구매 전 확인 목록**:
   근거가 부족하거나 불만이 반복된 항목을 판매자에게 물어볼 질문으로 바꿔 줍니다.
7. **캡처나 글로 분석, 후기 더하기**:
   자동 수집이 안 되는 쇼핑몰은 캡처나 글로 분석합니다. 다른 곳에서 본 후기를 붙여넣어 다시 분석할 수도 있습니다.

### 판정 기준

위에서부터 차례로 확인해 처음 맞는 것으로 정합니다. **정보가 부족하다는 것은 광고가 거짓이라는 뜻이 아닙니다.**

| 판정 | 기준 |
|---|---|
| 상충 정보 | 같은 페이지에 광고와 어긋나는 정보가 있음. 또는 반대 후기가 2개 이상이면서 관련 후기의 20% 이상 |
| 근거 확인 | 광고를 뒷받침하는 시험·인증 정보가 적혀 있음 |
| 일부 근거 | 관련 상품 정보, 유리한 소재 특성, 일치하는 후기 2개 이상 중 하나가 있음 |
| 판단 불가 | 혼용률도, 관련 정보나 후기도 없음 |
| 근거 부족 | 그 밖에 뒷받침할 자료를 찾지 못함 |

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
    A[상품 주소] --> B{수집이 허용된 페이지?}
    B -- 아니오 --> C[캡처나 글로 분석 안내]
    B -- 예 --> D[상품 정보 · 이미지 · 후기 수집]
    C --> E[캡처 · 글 입력]
    D --> F[광고 문구와 혼용률 찾기<br/>Qwen4]
    E --> F
    D --> G[후기를 불만과 만족으로 분류<br/>Qwen4]
    D --> H[사진에서 옷만 오리기<br/>SegFormer]
    H --> I[색조와 밝기 차이 계산<br/>코드]
    F --> J[광고 문구와 상품 정보 연결<br/>Qwen4]
    G --> K[5단계 판정<br/>코드 규칙]
    J --> K
    M[(소재 일반 지식)] --> K
    K --> R[리포트]
    I --> R
    R -. 다른 곳에서 본 후기 더하기 .-> G
```

## 실행 화면

| 1. 첫 화면 | 2. 광고 문구 검증 |
|:---:|:---:|
| <img src="images/1_home.png" width="400" alt="주소 입력창과 예시가 있는 첫 화면"> | <img src="images/2_claim.png" width="400" alt="광고 문구에 대한 반대 근거와 뒷받침 근거를 나란히 보여주는 화면"> |
| **3. 별점 뒤에 숨은 불만** | **4. 판매자 사진과 구매자 사진** |
| <img src="images/3_reviews.png" width="400" alt="별점 높은 후기 속 불만과 항목별 불만, 만족 수 화면"> | <img src="images/4_photos.png" width="400" alt="옷만 오려낸 판매자와 구매자 사진의 색 비교 화면"> |

> 화면 속 상품 정보와 사진의 권리는 각 판매자와 작성자에게 있으며, 수업 과제의 실행 예시로만 사용했습니다.

## 사용 모델

모두 Hugging Face Inference Providers로 호출합니다.

| 모델 | 쓰는 곳 | 라이선스 |
|---|---|---|
| [`Qwen/Qwen4-35B-A3B`](https://huggingface.co/Qwen/Qwen4-35B-A3B) | 이미지 읽기, 광고 문구와 후기 분석, 같은 옷인지 확인 | Apache-2.0 |
| [`google/gemma-4-31B-it`](https://huggingface.co/google/gemma-4-31B-it) | Qwen4가 응답하지 않을 때 예비 | Apache-2.0 |
| [`sayeed99/segformer_b3_clothes`](https://huggingface.co/sayeed99/segformer_b3_clothes) | 사진에서 옷 영역 찾기 | MIT |

**AI에게 맡기지 않은 일**

- **판정**: AI는 문구와 근거를 연결만 하고, 판정은 코드 규칙이 합니다.
- **인용**: AI가 찾은 문구와 후기가 원문에 실제로 있는지 확인하고, 없으면 버립니다.
- **색 비교**: AI가 다른 색을 같다고 답한 적이 있어, 오려낸 옷의 색을 직접 계산합니다.

## 알아둘 점

- robots.txt가 막은 페이지는 수집하지 않으며, 로그인이나 차단을 우회하지 않습니다.
- 수집한 내용은 파일이나 DB로 저장하지 않습니다. 같은 상품을 다시 볼 때를 위해 메모리에 최대 1시간 보관합니다.
- 소재 특성은 일반 지식이며 그 상품의 실제 성능이 아닙니다. 사진의 색도 조명과 카메라에 따라 달라질 수 있습니다.
- AI가 분석하므로 같은 상품도 후기 개수나 문구가 조금씩 다르게 나올 수 있습니다.
- 지금은 의류에 맞춰져 있고, 다른 판매처의 같은 상품을 찾아 비교하는 기능은 아직 없습니다.
