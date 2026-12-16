"""Hugging Face Inference Providers 호출을 한곳에 모은다."""
import base64
import json
import os
import re

from dotenv import load_dotenv
from huggingface_hub import InferenceClient
from PIL import Image

load_dotenv()

# 앞 모델이 실패하면 다음 모델로 넘어간다
VISION_MODELS = ["Qwen/Qwen4-35B-A3B", "google/gemma-4-31B-it"]
TEXT_MODELS = ["Qwen/Qwen4-35B-A3B", "google/gemma-4-31B-it"]
CLOTHES_MODEL = "sayeed99/segformer_b3_clothes"  # 사진에서 옷 영역을 찾는 모델


class AIError(Exception):
    """모든 모델 호출이 실패했을 때. 메시지는 화면에 그대로 보여준다."""


def _error(status: int | None) -> AIError:
    if status == 401:
        return AIError("허깅페이스 토큰이 올바르지 않아요. .env의 HF_TOKEN을 확인해 주세요.")
    if status == 402:
        return AIError("허깅페이스 무료 크레딧을 모두 썼어요. 크레딧이 채워진 뒤 다시 시도해 주세요.")
    return AIError("AI 모델이 응답하지 않아요. 잠시 후 다시 시도해 주세요.")


def client(headers: dict | None = None) -> InferenceClient:
    token = os.getenv("HF_TOKEN")
    if not token:
        raise AIError("HF_TOKEN이 없어요. .env 파일에 허깅페이스 토큰을 넣어 주세요.")
    return InferenceClient(api_key=token, timeout=90, headers=headers)


def parse_json(text: str) -> dict:
    """답변에서 JSON 객체를 꺼낸다. 생각 과정이나 코드 블록 표시가 섞여 있어도 된다."""
    text = re.sub(r"<think>.*?</think>", "", text or "", flags=re.S)
    start = text.find("{")
    if start < 0:
        raise ValueError("JSON이 없는 답변")
    data, _ = json.JSONDecoder(strict=False).raw_decode(text[start:])
    if not isinstance(data, dict):
        raise ValueError("객체가 아닌 답변")
    return data


def ask_json(prompt: str, image: bytes | list[bytes] | None = None, max_tokens: int = 3000, models=None) -> dict:
    """질문(과 이미지)을 보내고 JSON 답변을 받는다."""
    content: list[dict] = [{"type": "text", "text": prompt}]
    for one in [image] if isinstance(image, bytes) else image or []:
        url = "data:image/jpeg;base64," + base64.b64encode(one).decode()
        content.append({"type": "image_url", "image_url": {"url": url}})
    api = client()
    status = None
    for model in models or (VISION_MODELS if image else TEXT_MODELS):
        try:
            res = api.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": content}],
                temperature=0,
                max_tokens=max_tokens,
                # 생각 과정에 토큰을 다 쓰고 답변이 잘리는 일을 막는다
                extra_body={"reasoning_effort": "none"},
            )
            return parse_json(res.choices[0].message.content)
        except Exception as e:  # 제공 업체마다 오류 종류가 달라 모두 다음 모델로 넘긴다
            status = getattr(getattr(e, "response", None), "status_code", None) or status
    raise _error(status)


def segment_clothes(image: bytes) -> dict[str, Image.Image]:
    """JPEG 사진을 상의, 하의, 얼굴, 배경 등으로 나눈다. 부위 이름별 흑백 마스크를 돌려준다."""
    api, status = client({"Content-Type": "image/jpeg"}), None
    for _ in range(2):  # 모델이 쉬고 있으면 첫 호출이 실패할 수 있다
        try:
            found = api.image_segmentation(image, model=CLOTHES_MODEL)
            return {part.label: part.mask.convert("L") for part in found}
        except Exception as e:
            status = getattr(getattr(e, "response", None), "status_code", None) or status
    raise _error(status)
