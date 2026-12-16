# 설치 가이드: OrCAD Capture 17.2 MCP 서버

[English](INSTALL.md) | **한국어**

Python이나 MCP를 처음 접하는 분도 따라 할 수 있게 썼습니다. 15분 정도 걸립니다.
모든 명령은 **PowerShell**에 입력합니다. `Win` 키를 누르고 `PowerShell`을 입력해 실행하세요.

## 무엇을 설치하나요

구성 요소는 세 가지입니다.

1. **MCP 서버**(이 레포): AI 어시스턴트가 백그라운드에서 실행하는 작은 프로그램입니다.
2. **Tcl 브리지**: Capture의 자동 실행 폴더에 복사되는 스크립트 파일 1개입니다. Capture가 시작될 때 함께 실행되어 `127.0.0.1:47172`에서 명령을 기다립니다.
3. **MCP 클라이언트**: Claude Desktop이나 Claude Code 같은 AI 앱입니다. 이 앱에 MCP 서버를 실행하는 방법을 등록합니다.

```
Claude ──> MCP 서버 ──> Tcl 브리지(Capture 내부) ──> 회로도
```

## 시작 전 확인

- [ ] **OrCAD Capture 17.2**이 설치되어 정상 동작하는 Windows PC
- [ ] MCP 클라이언트: [Claude Desktop](https://claude.ai/download) 또는 Claude Code
- [ ] 첫 설치 때 인터넷 연결

## 1단계: uv 설치 (Python 패키지 관리자)

`uv`가 Python과 필요한 라이브러리를 모두 자동으로 받아 줍니다.

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

새 명령이 인식되도록 **PowerShell을 닫고 새 창을 연 다음** 확인합니다.

```powershell
uv --version
```
`uv 0.x.y`처럼 나오면 됩니다. *"uv 용어가 인식되지 않습니다"*라고 나오면 Windows에서 로그아웃했다가 다시 로그인하세요.

## 2단계: 코드 받기

**두 폴더가 같은 위치에 나란히** 있어야 합니다: `eda-mcp-core`(공통 코드), `orcad-capture-172-mcp`.

**방법 A: git 사용** (`git --version`이 동작하는 경우)

```powershell
mkdir C:\mcp
cd C:\mcp
git clone https://github.com/<OWNER>/eda-mcp-core
git clone https://github.com/<OWNER>/orcad-capture-172-mcp
```

**방법 B: ZIP 다운로드**

1. 각 GitHub 페이지에서 **Code ▸ Download ZIP**을 누릅니다.
2. 두 ZIP을 `C:\mcp`에 압축 해제합니다.
3. GitHub가 붙인 `-main`을 지우고 **폴더 이름을 바꿉니다**:
   `eda-mcp-core-main` → `eda-mcp-core`, `orcad-capture-172-mcp-main` → `orcad-capture-172-mcp`.

결과는 다음과 같아야 합니다.
```
C:\mcp\
├─ eda-mcp-core\
└─ orcad-capture-172-mcp\
```

> `<OWNER>`는 이 레포를 배포하는 GitHub 계정(또는 조직) 이름으로 바꾸세요.
> `C:\mcp`는 예시입니다. 다른 폴더를 써도 되지만, 이후 단계에서도 같은 경로를 써야 합니다.
> `C:\Program Files`처럼 관리자 권한이 필요한 폴더는 피하세요.

## 3단계: 서버 설치

```powershell
cd C:\mcp\orcad-capture-172-mcp
uv sync
```
처음에는 Python과 라이브러리를 받느라 1분 정도 걸립니다. 빨간 오류 없이 끝나면 됩니다.

## 4단계: Capture에 Tcl 브리지 설치

```powershell
uv run orcad-capture-172-mcp install-bridge
```
정상이면 다음과 같이 나옵니다.
```
installed C:\Cadence\SPB_17.2\tools\capture\tclscripts\capAutoLoad\mcp_bridge_orcad_capture_172.tcl
```

- *"installation not found"*: Capture가 다른 경로에 설치된 경우입니다. `tools\capture`가 들어 있는 폴더를 지정하세요.
  `uv run orcad-capture-172-mcp install-bridge --cdsroot "D:\Cadence\SPB_17.2"`
- *"Permission denied"*: PowerShell을 **관리자 권한으로 실행**한 뒤 다시 실행하세요.

## 5단계: Capture 실행 후 브리지 확인

1. **OrCAD Capture 17.2**을 실행합니다(이미 켜져 있었다면 재시작).
2. **Command Window**를 엽니다: 메뉴 **View ▸ Command Window** (빌드에 따라 **Window ▸ Command Window**).
   다음 줄이 보여야 합니다.
   ```
   [mcp-bridge] listening on 127.0.0.1:47172
   ```
3. 프로젝트를 열고 **Project Manager에서 디자인(.dsn)을 클릭**해 활성 디자인으로 만듭니다.
4. PowerShell로 돌아와서 확인합니다.
   ```powershell
   uv run orcad-capture-172-mcp check
   ```
   `OK: connected to OrCAD Capture 17.2`와 함께 활성 디자인 이름이 나오면 성공입니다.

Windows 방화벽이 Capture의 네트워크 허용 여부를 물으면 **취소/거부**해도 됩니다.
브리지는 이 PC 안(`127.0.0.1`)에서 오는 연결만 받고, 방화벽은 이런 연결을 막지 않습니다.

## 6단계: AI 앱에 서버 등록

### Claude Desktop

1. Claude Desktop에서 **Settings ▸ Developer ▸ Edit Config**를 누르면
   `%APPDATA%\Claude\claude_desktop_config.json` 파일이 열립니다.
2. 아래 내용을 넣습니다. 파일에 이미 `"mcpServers"`가 있으면 안쪽 항목만 추가하세요.
   JSON에서는 경로의 `\`를 모두 `\\`로 써야 합니다.
   ```json
   {
     "mcpServers": {
       "orcad-capture-172": {
         "command": "uv",
         "args": ["--directory", "C:\\mcp\\orcad-capture-172-mcp", "run", "orcad-capture-172-mcp"]
       }
     }
   }
   ```
3. **Claude Desktop을 완전히 종료**(트레이 아이콘 우클릭 ▸ Quit)한 뒤 다시 실행합니다.
4. 채팅 입력창의 도구 아이콘에 `capture_...` 툴들이 보이면 성공입니다.

### Claude Code

```powershell
claude mcp add orcad-capture-172 -- uv --directory "C:\mcp\orcad-capture-172-mcp" run orcad-capture-172-mcp
claude mcp list
```

### 읽기 전용 모드 (처음 써 볼 때 권장)

아무것도 바뀌지 않게 하려면 `env` 항목을 추가합니다(Claude Desktop 기준).
```json
"orcad-capture-172": {
  "command": "uv",
  "args": ["--directory", "C:\\mcp\\orcad-capture-172-mcp", "run", "orcad-capture-172-mcp"],
  "env": { "EDA_MCP_MODE": "read" }
}
```
Claude Code에서는 `claude mcp add -e EDA_MCP_MODE=read orcad-capture-172 -- uv ...`로 등록합니다.

## 7단계: 사용해 보기

Capture에서 디자인을 활성화한 상태로 이렇게 요청해 보세요.

- "Capture 연결 상태와 활성 디자인을 알려줘"
- "U로 시작하는 부품을 값, 풋프린트와 함께 보여줘"
- "GND 넷에 연결된 핀 목록 알려줘"
- "PCB Footprint가 비어 있는 부품 찾아줘"
- "R12 값을 4.7k로 바꾸고 저장해줘" (쓰기 모드 필요)
- "C:\work\board.net으로 PADS 넷리스트를 내보내고 C:\work\board.asc와 비교해줘"

## 업데이트

```powershell
cd C:\mcp\eda-mcp-core;            git pull
cd C:\mcp\orcad-capture-172-mcp;  git pull; uv sync
```
업데이트 후 AI 앱을 재시작하세요. 릴리스 노트에 특별한 안내가 없으면 브리지는 다시 설치하지 않아도 됩니다.
Capture 헬퍼는 자동으로 다시 로드됩니다.

## 제거

```powershell
cd C:\mcp\orcad-capture-172-mcp
uv run orcad-capture-172-mcp uninstall-bridge
```
그다음 MCP 클라이언트 설정에서 항목을 지우고 `C:\mcp` 폴더를 삭제합니다.

## 문제 해결

| 증상 | 원인과 해결 |
|---|---|
| `check`에서 *cannot reach the Tcl bridge* | Capture가 꺼져 있거나, `install-bridge` 후 재시작하지 않았거나, 브리지가 시작되지 못한 경우입니다. Command Window에서 `[mcp-bridge]` 줄을 확인하세요. |
| Command Window에 *could not start on port 47172* | 다른 프로그램이나 두 번째 Capture 창이 포트를 쓰고 있습니다. 다른 Capture를 닫거나, Capture와 MCP 서버 **양쪽에** 같은 `ORCAD_CAPTURE_BRIDGE_PORT` 값을 설정하세요. |
| *No active design* | 프로젝트를 열고 Project Manager에서 `.dsn`을 클릭하세요. |
| *timed out waiting for the EDA tool* | Capture에 대화상자가 열려 있습니다. 닫고 다시 시도하세요. 오래 걸리는 작업은 `ORCAD_CAPTURE_TIMEOUT`(초)으로 대기 시간을 늘릴 수 있습니다. |
| *disabled because EDA_MCP_MODE=read* | 읽기 전용 모드로 설정되어 있습니다. 변경이 필요하면 `EDA_MCP_MODE` 설정을 지우세요. |
| Claude에 툴이 안 보임 | JSON 문법(역슬래시 두 번, 쉼표)과 경로를 확인하고 Claude Desktop을 완전히 종료 후 재실행하세요. 로그: `%APPDATA%\Claude\logs\mcp*.log` |
| 한글이 깨짐 | Capture가 시스템 코드페이지(CP949)로 문자열을 넘기는 경우입니다. 예시와 함께 알려 주세요. |
| *unauthorized: bad bridge token* | Capture 쪽과 MCP 서버 `env`의 `EDA_MCP_BRIDGE_TOKEN` 값이 다릅니다. 양쪽에 같은 값을 넣거나 양쪽 모두 지우세요. |

## 고급 설정

| 환경변수 | 기본값 | 의미 |
|---|---|---|
| `ORCAD_CAPTURE_BRIDGE_PORT` | `47172` | 브리지 TCP 포트 (Capture와 서버에 같은 값) |
| `ORCAD_CAPTURE_TIMEOUT` | `120` | 요청 하나를 기다리는 시간(초) |
| `EDA_MCP_MODE` | `write` | `read`이면 설계 변경·코드 실행 툴 차단 |
| `EDA_MCP_BRIDGE_TOKEN` | (없음) | Capture와 서버 간 공유 비밀(선택) |
| `EDA_MCP_LOG_LEVEL` | `INFO` | 서버 로그 레벨 (로그는 stderr, 즉 클라이언트의 MCP 로그로 출력) |

**브리지 수동 실행** (Cadence 폴더에 파일을 복사하지 않는 방법):
```powershell
uv run orcad-capture-172-mcp print-bridge --output C:\mcp\bridge.tcl
```
Capture를 켤 때마다 Command Window에서 `source C:/mcp/bridge.tcl`을 입력합니다.
