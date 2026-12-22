"""MCP 테스트가 같이 쓰는 가짜 출처와 메모리 안 클라이언트.

서버를 띄우지 않고 메모리 안 클라이언트(fastmcp.Client)로 바로 붙음.
출처는 정해 둔 공고만 돌려주는 가짜 두 개(FakeSource · OtherSource)라서 네트워크를 쓰지 않음.
conftest.py는 테스트 파일에서 import하지 않아서, 테스트는 아래 fixture 이름으로 받아 씀.
"""

import asyncio

import pytest
from fastmcp import Client
from pydantic import BaseModel, ConfigDict

from adapter.inbound.mcp.server import create_server
from domain.job import JobPosting
from port.outbound.source import JobSource
from service.job import JobService
from service.registry import RegistryService

POSTING = JobPosting(
    source="fake",
    id="1",
    company="ACME",
    title="AI Engineer",
    location="München",
    url="https://example.com/1",
)
# 다른 출처의 공고. id가 POSTING과 같음
OTHER_POSTING = POSTING.model_copy(update={"source": "other", "company": "Globex"})


class FakeRequestDTO(BaseModel):
    """가짜 출처의 검색 조건 형식."""

    model_config = ConfigDict(extra="forbid")

    keywords: list[str]


class FakeSource(JobSource):
    """HTTP 없이 POSTING만 돌려주는 출처."""

    def name(self) -> str:
        return "fake"

    def description(self) -> str:
        return "Fake postings"

    async def usage(self) -> type[BaseModel]:
        return FakeRequestDTO

    async def search(self, params: dict) -> list[JobPosting]:
        FakeRequestDTO.model_validate(params)
        return [POSTING]

    async def fetch(self, posting_id: str) -> JobPosting:
        return POSTING


class OtherRequestDTO(BaseModel):
    """다른 출처의 검색 조건 형식."""

    q: str


class OtherSource(FakeSource):
    """검색 조건과 공고가 FakeSource와 다른 출처."""

    def name(self) -> str:
        return "other"

    def description(self) -> str:
        return "Other postings"

    async def usage(self) -> type[BaseModel]:
        return OtherRequestDTO

    async def fetch(self, posting_id: str) -> JobPosting:
        return OTHER_POSTING


@pytest.fixture
def posting():
    """가짜 출처(fake)가 돌려주는 공고."""
    return POSTING


@pytest.fixture
def other_posting():
    """다른 출처(other)의 공고. id가 posting과 같음."""
    return OTHER_POSTING


@pytest.fixture
def fake_source():
    """가짜 출처 클래스. 출처를 직접 만들거나 search를 바꿔 끼울 때 씀."""
    return FakeSource


@pytest.fixture
def other_source():
    """다른 출처 클래스."""
    return OtherSource


@pytest.fixture
def run():
    """가짜 출처 두 개를 넣은 서버에 클라이언트를 붙여 check(client)를 돌리는 함수."""

    def run(check, client_info=None):
        async def main():
            registry = RegistryService([JobService(FakeSource()), JobService(OtherSource())])
            async with Client(create_server(registry), client_info=client_info) as client:
                return await check(client)

        return asyncio.run(main())

    return run
