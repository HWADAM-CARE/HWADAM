"""LangSmith 연결 설정.

LangSmith 는 설정값을 환경 변수에서 읽는다. .env 의 값은 settings 에만 들어가므로,
앱이 뜰 때 환경 변수로 옮겨 준다.
"""
from __future__ import annotations

import os

from config import settings

기본_프로젝트 = "capstone-ai"


def setup_tracing() -> bool:
    """LangSmith 기록을 켠다. 키가 없으면 아무것도 하지 않고 False 를 돌려준다.

    이미 있는 환경 변수는 바꾸지 않는다. 키를 둔 채 기록만 끄려면
    환경 변수 LANGSMITH_TRACING 을 false 로 준다.
    """
    if not settings.LANGSMITH_API_KEY:
        return False
    _비었으면_넣기("LANGSMITH_TRACING", "true")
    _비었으면_넣기("LANGSMITH_API_KEY", settings.LANGSMITH_API_KEY)
    # 배포 환경 파일에 이름만 있고 값이 비어 있으면 settings 의 기본값도 빈 문자열이 된다
    _비었으면_넣기("LANGSMITH_PROJECT", settings.LANGSMITH_PROJECT or 기본_프로젝트)
    return os.environ["LANGSMITH_TRACING"].lower() == "true"


def _비었으면_넣기(이름: str, 값: str) -> None:
    if not os.environ.get(이름, "").strip():
        os.environ[이름] = 값
