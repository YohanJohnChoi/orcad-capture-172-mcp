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
git clone https://github.com/YohanJohnChoi/eda-mcp-core
git clone https://github.com/YohanJohnChoi/orcad-capture-172-mcp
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

> `YohanJohnChoi`는 이 레포를 배포하는 GitHub 계정(또는 조직) 이름으로 바꾸세요.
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
installed C:\Cadence\SPB_17.2\tools\capture\tclscripts\capAutoLoad\mcp_bridge_orcad_capture_172.tcl (with a random access token)
```
설치된 브리지에는 무작위 **접근 토큰**이 들어 있습니다. MCP 서버는 같은 토큰을
`%APPDATA%\eda-mcp\orcad-capture-172\bridge_token.txt`에서 읽습니다. 그래서 이 PC의 다른 프로그램은
Capture에 명령을 보낼 수 없습니다. `install-bridge`를 다시 실행해도 같은 토큰이 유지됩니다.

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

0.2에서 추가된 기능입니다. 회로를 그리고 검사하며, 쓰기 모드가 필요합니다.

- "SCHEMATIC1/PAGE2를 열고 (600, 300)에 voltage_divider 템플릿을 TOP=+5V, OUT=ADC_IN으로 배치한 다음 페이지를 검사해줘"
- "DISCRETE.OLB의 100n 커패시터를 U3 옆에 놓고 1번 핀은 +3V3, 2번 핀은 GND에 넷 라벨로 연결해줘"
- "PAGE1 미리보기를 보여주고 검사에서 나온 겹침을 모두 고쳐줘"
- "10k 저항 값을 전부 4.7k로 바꿔줘. 먼저 dry run 결과를 보여줘"

## 8단계 (선택): 설정 파일 조정

기본값(그리드 10 = 0.1인치, 1인치 = 100단위, 라벨 스텁 30단위, 페이지 영역)은 대부분의 도면에 맞습니다.
바꾸려면 설정 파일을 만든 뒤 메모장으로 편집하세요.

```powershell
uv run orcad-capture-172-mcp init-settings
uv run orcad-capture-172-mcp paths        # 파일 위치 확인
notepad "$env:APPDATA\eda-mcp\orcad-capture-172\settings.json"
```
주로 바꾸는 항목은 다음과 같습니다.
- `grid`
- `library_dirs`: `.olb`를 찾을 폴더
- `template_dirs`: 회사 템플릿 폴더. 공개 저장소에는 넣지 마세요.
- `layout.zones`
- `backup.keep`

모든 항목의 설명은 [TOOLS.ko.md](TOOLS.ko.md#설정-파일)에 있습니다.

## 9단계 (선택): PDF 검사용 Ghostscript

일반 사용에는 필요 없습니다. `capture_render_preview`는 Ghostscript 없이 미리보기를 그립니다.
`capture_export_pdf`만 Capture 자체 PDF 내보내기를 쓰며, 여기에는 PostScript 프린터 드라이버와
[Ghostscript](https://ghostscript.com)가 필요합니다. Ghostscript는 AGPL 라이선스로, 따로 설치해야 하며 이 프로젝트에는 포함되지 않습니다.
설치한 뒤 AI에게 `capture_pdf_environment`를 실행해 달라고 하면 남은 준비 사항을 알려 줍니다.

## 업데이트

```powershell
cd C:\mcp\eda-mcp-core;            git pull
cd C:\mcp\orcad-capture-172-mcp;  git pull; uv sync
```
업데이트 후 AI 앱을 재시작하세요. Capture 헬퍼는 자동으로 다시 로드됩니다.
**0.1에서 올리는 경우:** 브리지가 접근 토큰을 갖도록 `uv run orcad-capture-172-mcp install-bridge`를 한 번 더 실행하고 Capture를 재시작하세요.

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
| *Capture is not responding: a modal dialog box is probably open* | 원인은 위와 같습니다. 변경을 시도하기 전에 감지했으므로 아무것도 바뀌지 않았습니다. Capture의 대화상자를 닫으세요. |
| *could not place '…' from '…'* | 라이브러리 파일을 못 찾았거나 부품 이름이 틀렸습니다. `.olb` 전체 경로를 주거나, 설정 파일의 `library_dirs`에 폴더를 추가하거나, Capture의 Place Part 창에서 이름을 확인하세요. |
| *several pages exist; pass schematic and page* | 작업할 페이지를 알려 주세요. 예: "SCHEMATIC1 / PAGE2" |
| *needs EDA_MCP_ALLOW_EXEC=1* | 안전을 위해 임의 Tcl 실행은 기본적으로 꺼져 있습니다. [TOOLS.ko.md](TOOLS.ko.md#보안)를 참고하세요. |
| *disabled because EDA_MCP_MODE=read* | 읽기 전용 모드로 설정되어 있습니다. 변경이 필요하면 `EDA_MCP_MODE` 설정을 지우세요. |
| Claude에 툴이 안 보임 | JSON 문법(역슬래시 두 번, 쉼표)과 경로를 확인하고 Claude Desktop을 완전히 종료 후 재실행하세요. 로그: `%APPDATA%\Claude\logs\mcp*.log` |
| 한글이 깨짐 | Capture가 시스템 코드페이지(CP949)로 문자열을 넘기는 경우입니다. 예시와 함께 알려 주세요. |
| *unauthorized: bad bridge token* | 브리지 파일의 토큰이 서버의 토큰과 다릅니다. `install-bridge`를 다시 실행하고 Capture를 재시작하세요. `EDA_MCP_BRIDGE_TOKEN`을 썼다면 Capture와 서버에 같은 값을 넣으세요. |

## 고급 설정

| 환경변수 | 기본값 | 의미 |
|---|---|---|
| `ORCAD_CAPTURE_BRIDGE_PORT` | `47172` | 브리지 TCP 포트 (Capture와 서버에 같은 값) |
| `ORCAD_CAPTURE_TIMEOUT` | `120` | 요청 하나를 기다리는 시간(초) |
| `EDA_MCP_MODE` | `write` | `read`이면 설계 변경·코드 실행 툴 차단 |
| `EDA_MCP_BRIDGE_TOKEN` | (토큰 파일) | `bridge_token.txt`의 토큰 대신 사용 (Capture와 서버에 같은 값) |
| `EDA_MCP_ALLOW_EXEC` | (꺼짐) | `1`이면 `capture_exec_tcl`, `capture_describe_object`(임의 Tcl) 사용 가능 |
| `ORCAD_CAPTURE_CONFIG` | (APPDATA 경로) | 다른 설정 파일 사용 |
| `EDA_MCP_LOG_LEVEL` | `INFO` | 서버 로그 레벨 (로그는 stderr, 즉 클라이언트의 MCP 로그로 출력) |

**브리지 수동 실행** (Cadence 폴더에 파일을 복사하지 않는 방법):
```powershell
uv run orcad-capture-172-mcp print-bridge --output C:\mcp\bridge.tcl
```
Capture를 켤 때마다 Command Window에서 `source C:/mcp/bridge.tcl`을 입력합니다.
