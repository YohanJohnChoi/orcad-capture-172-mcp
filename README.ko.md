# orcad-capture-172-mcp

[English](README.md) | **한국어**

AI 어시스턴트(Claude Desktop, Claude Code 등 MCP 클라이언트)가 **OrCAD Capture 17.2** 회로도를 읽고 수정할 수 있게 해 주는
[MCP](https://modelcontextprotocol.io) 서버입니다. Capture에 내장된 Tcl/DBO API를 사용합니다.

```
AI 어시스턴트 ──MCP(stdio)──> orcad-capture-172-mcp ──TCP 127.0.0.1:47172──> Capture 안의 Tcl 브리지 ──> DBO API
```

## 할 수 있는 일

- 열려 있는 디자인 조회: 페이지, 부품, 값, 풋프린트, 속성, 핀, 넷
- 핀 단위 연결 정보 조회 (`넷 → U1.1, R3.2, ...`)
- 부품 속성 변경(Value, PCB Footprint, 사용자 속성)과 저장
- PADS-PCB 넷리스트 내보내기, PADS 넷리스트·보드 ASCII 파일과 회로도 비교(ECO 검토)
- 그 밖의 기능은 Capture Tcl 명령이나 메뉴 명령을 직접 실행해서 처리

전체 툴 목록과 파라미터, 제한사항은 **[docs/TOOLS.ko.md](docs/TOOLS.ko.md)**에 있습니다.

## 빠른 시작

> 처음이라면 단계별 **[설치 가이드](docs/INSTALL.ko.md)**를 따라 하세요.

```powershell
# 1. 두 레포를 같은 폴더에 나란히 받기
git clone https://github.com/YohanJohnChoi/eda-mcp-core
git clone https://github.com/YohanJohnChoi/orcad-capture-172-mcp
cd orcad-capture-172-mcp
uv sync

# 2. Capture에 Tcl 브리지 설치 후 Capture 재시작
uv run orcad-capture-172-mcp install-bridge

# 3. Capture를 켠 상태에서 연결 확인
uv run orcad-capture-172-mcp check

# 4. MCP 클라이언트에 등록 (Claude Code 예시)
claude mcp add orcad-capture-172 -- uv --directory "C:\path\to\orcad-capture-172-mcp" run orcad-capture-172-mcp
```

## 요구사항

| | |
|---|---|
| OS | Windows (Capture가 설치된 PC) |
| Capture | OrCAD Capture / Capture CIS **17.2** (Tcl Command Window 사용 가능) |
| Python | 3.10 이상 (`uv`가 자동 설치) |
| MCP 클라이언트 | Claude Desktop, Claude Code 등 |

## 안전

- 브리지는 **127.0.0.1에서만** 접속을 받으므로 다른 컴퓨터에서는 연결할 수 없습니다.
- `EDA_MCP_MODE=read`로 설정하면 설계를 바꾸거나 코드를 실행하는 툴이 모두 차단됩니다.
- `capture_save_design`을 호출하기 전까지는 `.dsn` 파일에 아무것도 저장되지 않습니다. 중요한 설계는 백업하거나 버전 관리를 하세요.

## 상태

버전 0.1.0입니다. 브리지와 헬퍼 로직은 DBO API를 흉내 낸 모의 객체로 테스트했고, **실제 Capture 17.2에서는 아직 검증하지 않았습니다.**
동작 여부를 알려 주시면 반영하겠습니다. [제한사항](docs/TOOLS.ko.md#제한사항)도 함께 확인하세요.

## 관련 레포

[`eda-mcp-core`](https://github.com/YohanJohnChoi/eda-mcp-core)(공통 코드) · [`orcad-capture-166-mcp`](https://github.com/YohanJohnChoi/orcad-capture-166-mcp) · [`pads-layout-vx-mcp`](https://github.com/YohanJohnChoi/pads-layout-vx-mcp)

## 라이선스

[MIT](LICENSE). OrCAD, Capture, Allegro는 Cadence Design Systems의 상표이고 PADS는 Siemens의 상표입니다. 이 프로젝트는 두 회사와 관련이 없으며 보증을 받지 않았습니다.
