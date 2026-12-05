# Logfire Hands-on Guide

Job Matching Agent 프로젝트의 Logging, Tracing, Metrics 및 Agent/MCP 모니터링을 로컬에서 테스트하기 위한 예제입니다.

Python 코드를 실행하면 관측 데이터가 Logfire로 전송되며, Logfire Live 화면에서 확인할 수 있습니다.

## 1. 환경 설정

**Requirements**
- Python 3.12+
- uv
- Logfire Account

### 1.1. 개인 Logfire 계정 및 프로젝트 생성

Logfire 무료 플랜(Personal)은 다음과 같은 제한이 있습니다.

- 관리자 계정 1명
- 읽기 전용 Guest 2명
- 최대 3개의 프로젝트
- 월 1,000만 건의 Logs, Spans, Metrics
- 데이터 보관 기간 30일

인원 제한으로 인해 모든 팀원이 공용 Logfire 프로젝트를 자유롭게 사용하기 어렵습니다. 따라서 Hands-on 테스트를 위해 **각자 개인 Logfire 계정에 가입하고 개인 테스트 프로젝트를 생성해 주세요.**

- [Logfire 가입](https://logfire.pydantic.dev/)
- [계정 가입 및 프로젝트 생성 가이드](https://pydantic.dev/docs/logfire/get-started/first-trace/)
- [Logfire 무료 플랜 및 가격 정책](https://pydantic.dev/pricing)

프로젝트 이름은 `job-matching-agent-lab` 또는 원하는 이름으로 설정하면 됩니다.

### 1.2. 패키지 설치

```bash
cd infra/logfire_demo
uv sync --locked
```

### 1.3. Logfire 인증 및 프로젝트 연결

```bash
uvx logfire-cli auth
uvx logfire-cli init
```

또는 개인 프로젝트에서 발급받은 Write Token을 환경변수로 설정합니다.

```bash
export LOGFIRE_TOKEN="<your-write-token>"
```

Write Token은 Logfire 프로젝트의 **Settings → Write tokens**에서 확인할 수 있습니다.

개인 테스트 환경에서는 팀 공용 운영 프로젝트의 Token을 사용하지 않으며, Token을 GitHub에 커밋하지 않도록 주의합니다.

## 2. Logging

Python Standard Logging을 Logfire로 전송하는 예제입니다.

```bash
uv run python standard_logging.py
```

**확인 항목**
- Log Level (INFO, WARNING)
- Structured Logging
- Custom Attributes

## 3. Tracing

함수 및 작업 단계별 실행 흐름과 소요 시간을 확인합니다.

```bash
uv run python tracing.py
```

**확인 항목**
- Parent / Child Spans
- Execution Time
- Trace 내 개별 로그

## 4. FastAPI & Metrics

FastAPI 서버를 실행합니다.

```bash
uv run uvicorn main:app --port 8000
```

별도의 터미널에서 API를 호출합니다.

```bash
curl http://localhost:8000/health
curl http://localhost:8000/jobs
curl http://localhost:8000/match
curl 'http://localhost:8000/match?slow=true'
curl http://localhost:8000/error
```

Load Test:

```bash
uv run python load_test.py
```

**확인 항목**
- HTTP Requests / Errors
- Request Latency
- Database / External API / LLM Spans (Mock)
- Custom Metrics
- System Metrics

## 5. Agent & MCP Monitoring

Terminal 1 — MCP Server:

```bash
uv run python agent_lab/mcp_server.py
```

Terminal 2 — Agent:

```bash
uv run python agent_lab/mcp_agent.py
```

여러 번의 Agent 실행:

```bash
AGENT_RUNS=10 uv run python agent_lab/mcp_agent.py
```

MCP 서버의 지연 및 오류 상황도 테스트할 수 있습니다. 기존 MCP 서버를 종료한 후 다음 모드 중 하나로 다시 실행합니다.

```bash
MCP_MODE=slow uv run python agent_lab/mcp_server.py
```

```bash
MCP_MODE=error uv run python agent_lab/mcp_server.py
```

**확인 항목**
- Agent Workflow
- MCP Tool Calls
- Tool Execution Time
- Error Traces

해당 예제는 Pydantic AI의 TestModel을 사용하므로 별도의 LLM API Key가 필요하지 않습니다.

## 6. Logfire Dashboard

[Logfire](https://logfire.pydantic.dev/)에 접속하여 연결한 개인 프로젝트의 Live 화면을 확인합니다.

Python 코드를 실행하면서 Logs, Traces, Metrics가 수집되는 과정을 확인할 수 있습니다.

다음 Service Name을 기준으로 데이터를 필터링할 수 있습니다.

| Service Name | Component |
|---|---|
| `logfire-lab` | Logging / Tracing |
| `job-matching-api` | FastAPI / Metrics |
| `local-mcp-agent` | Agent |
| `local-mcp-server` | MCP Server |

모든 예제의 Environment는 `local`입니다.

## 7. 프로젝트 적용

실제 애플리케이션의 Logfire 설정은 다음 파일을 참조합니다.

- [`backend/src/observability.py`](../../backend/src/observability.py)
- [`backend/src/main.py`](../../backend/src/main.py)

로그 분류, 수집할 메트릭, Dashboard 구성은 DevOps, BE, LLM 담당자들과 협의 후 결정합니다.

이력서, 사용자 개인정보, Prompt/Response 원문 및 API Key가 Logfire에 전송되지 않도록 주의합니다.

## References

- [Logfire Official Documentation](https://pydantic.dev/docs/logfire/)
- [Logfire Getting Started](https://pydantic.dev/docs/logfire/get-started/first-trace/)
- [Logfire Pricing & Plans](https://pydantic.dev/pricing)
- [Pydantic AI Documentation](https://ai.pydantic.dev/)
- [OpenTelemetry Documentation](https://opentelemetry.io/docs/)

## Related Issues

- #49 — Agent / MCP Observability
- #106 — Logfire Dashboard & Workflow
- #125 — Application Logging
- #138 — Logfire Hands-on PoC
