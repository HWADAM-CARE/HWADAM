"""LangSmith 연결 설정 단위 테스트."""
import os

import pytest

from services import tracing

_이름들 = ("LANGSMITH_TRACING", "LANGSMITH_API_KEY", "LANGSMITH_PROJECT")


@pytest.fixture(autouse=True)
def _환경_되돌리기(monkeypatch):
    # 먼저 넣고 지워야, 시험 중에 새로 생긴 값도 끝난 뒤 지워진다
    for 이름 in _이름들:
        monkeypatch.setenv(이름, "")
        monkeypatch.delenv(이름)


def _설정(monkeypatch, 키="", 프로젝트=""):
    monkeypatch.setattr(tracing.settings, "LANGSMITH_API_KEY", 키)
    monkeypatch.setattr(tracing.settings, "LANGSMITH_PROJECT", 프로젝트)


def test_does_nothing_without_key(monkeypatch):
    _설정(monkeypatch, 키="", 프로젝트="p")
    assert tracing.setup_tracing() is False
    assert not any(이름 in os.environ for 이름 in _이름들)


def test_moves_settings_to_environment(monkeypatch):
    _설정(monkeypatch, 키="k", 프로젝트="p")
    assert tracing.setup_tracing() is True
    assert [os.environ[이름] for 이름 in _이름들] == ["true", "k", "p"]


def test_empty_project_falls_back_to_default(monkeypatch):
    monkeypatch.setenv("LANGSMITH_PROJECT", "")
    _설정(monkeypatch, 키="k", 프로젝트="")
    tracing.setup_tracing()
    assert os.environ["LANGSMITH_PROJECT"] == tracing.기본_프로젝트


def test_tracing_can_be_turned_off_with_key(monkeypatch):
    monkeypatch.setenv("LANGSMITH_TRACING", "false")
    _설정(monkeypatch, 키="k", 프로젝트="p")
    assert tracing.setup_tracing() is False
    assert os.environ["LANGSMITH_TRACING"] == "false"
