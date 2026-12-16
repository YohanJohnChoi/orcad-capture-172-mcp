# orcad-capture-172-mcp

[English](README.md) | **한국어**

AI 어시스턴트(Claude Desktop, Claude Code 등 MCP 클라이언트)가 **OrCAD Capture 17.2**의 회로도를
읽고, 수정하고, **그리고 검사**할 수 있게 해 주는 [MCP](https://modelcontextprotocol.io) 서버입니다. Capture에 내장된 Tcl/DBO API를 사용합니다.

```
AI 어시스턴트 ──MCP (stdio)──> orcad-capture-172-mcp ──TCP 127.0.0.1:47172 + 토큰──> Capture 안의 Tcl 브리지 ──> DBO API
```

## 할 수 있는 일

**조회와 검토**
- 열린 디자인의 페이지, 부품, 값, 풋프린트, 속성, 핀, 넷을 물어볼 수 있습니다.
- 핀 단위 연결 정보(`net → U1.1, R3.2, ...`)를 얻을 수 있습니다.
- PADS-PCB 넷리스트를 내보내고, 회로도를 PADS 넷리스트나 보드 파일과 비교할 수 있습니다(ECO 검토).

**안전한 수정** (0.2 신규)
- 속성을 하나씩, 또는 여러 개를 한 번에 바꿉니다. 한 번에 바꿀 때는 **dry run 미리보기**와 **자동 롤백**을 지원합니다.
- 변경 전에는 항상 `.dsn`을 **자동 백업**합니다.
- 대량 수정과 삭제는 **기본값이 dry run**입니다.
- 대화상자가 Capture를 막고 있으면 **변경 전에 감지**합니다.

**그리기** (0.2 신규)
- 라이브러리 부품을 놓으면 레퍼런스를 바로 돌려받습니다.
- 부품을 회전, 미러, 이동합니다. 속성 글자도 함께 회전합니다.
- 각 핀 방향으로 **짧은 스텁과 넷 라벨**을 붙여 핀을 연결합니다.
- **회로 블록 템플릿**을 배치합니다(분압, 풀업, RC 필터, 디커플링, 크리스털 커패시터, 또는 직접 만든 것).
- 부품 그룹을 페이지 영역에 겹치지 않게 **자동 배치**합니다. 전원은 위, 커넥터는 왼쪽, 신호는 왼쪽에서 오른쪽으로 흐르게 놓습니다.

**검사와 시각 확인** (0.2 신규)
- `capture_check_page`: 겹침, 그리드 이탈, 와이어 교차, 미연결 핀, 끊긴 와이어, 넷 이름 충돌, 페이지 밖 객체를 찾습니다.
- `capture_render_preview`: 문제 위치를 표시한 **페이지 그림**을 돌려줍니다. 추가 설치가 필요 없습니다.
- 선택 사항: Capture와 Ghostscript로 PDF를 만들고, 확대 이미지로 변환할 수 있습니다.

툴은 모두 41개입니다. 파라미터, 상태, 제한사항을 포함한 전체 목록은 **[docs/TOOLS.ko.md](docs/TOOLS.ko.md)**에 있습니다.

**할 수 없는 것**(와이어 라우팅, 전원 심볼, ERC, Capture 없이 작업 등)은 **[docs/LIMITATIONS.ko.md](docs/LIMITATIONS.ko.md)**에 정리했습니다. 사용 전에 꼭 읽어 보세요.

## 빠른 시작

> 처음이라면 단계별 **[설치 가이드](docs/INSTALL.ko.md)**를 따라 하세요.

```powershell
# 1. 두 저장소를 같은 폴더에 나란히 받기
git clone https://github.com/YohanJohnChoi/eda-mcp-core
git clone https://github.com/YohanJohnChoi/orcad-capture-172-mcp
cd orcad-capture-172-mcp
uv sync

# 2. Capture에 Tcl 브리지 설치(무작위 접근 토큰 포함) 후 Capture 재시작
uv run orcad-capture-172-mcp install-bridge

# 3. Capture를 켠 상태에서 연결 확인
uv run orcad-capture-172-mcp check

# 4. MCP 클라이언트에 등록 (Claude Code 예시)
claude mcp add orcad-capture-172 -- uv --directory "C:\path\to\orcad-capture-172-mcp" run orcad-capture-172-mcp
```

선택: `uv run orcad-capture-172-mcp init-settings`를 실행하면 설정 파일(그리드, 라이브러리, 템플릿 폴더, 페이지 영역, 백업)이 만들어집니다.

## 요구 사항

| | |
|---|---|
| 지원 버전 | OrCAD Capture / Capture CIS **17.2** (16.6은 [orcad-capture-166-mcp](https://github.com/YohanJohnChoi/orcad-capture-166-mcp) 사용) |
| OS | **Windows 전용** (Capture가 Windows 전용) |
| 32비트 / 64비트 | 상관없습니다. 서버는 로컬 소켓으로 Capture와 통신하므로 Capture에 맞춘 32비트 Python이 **필요 없습니다**. |
| Python | 3.10 이상 (`uv`가 자동 설치) |
| MCP 클라이언트 | Claude Desktop, Claude Code 또는 다른 MCP 클라이언트 |
| 선택 사항 | [Ghostscript](https://ghostscript.com)(AGPL, 따로 설치)와 PostScript 프린터 드라이버. `capture_export_pdf`에만 필요하며, 페이지 미리보기는 이것 없이 동작합니다. |

## 안전, 백업, 보증 없음

- **백업:** 설계를 바꾸는 툴은 먼저 저장된 `.dsn`을 옆의 `mcp_backups\`에 복사합니다. 그래도 중요한 설계는 별도로 백업하거나 버전 관리를 하세요.
- **dry run:** 대량 수정과 삭제는 확인하기 전까지 계획만 보여 줍니다.
- **읽기 전용 모드:** `EDA_MCP_MODE=read`이면 설계를 바꾸는 툴이 모두 막힙니다.
- **저장 전 변경:** `capture_save_design`을 호출하기 전에는 `.dsn`에 아무것도 저장되지 않습니다.
- **보증 없음:** 이 소프트웨어는 **"있는 그대로" 제공되며 어떠한 보증도 하지 않습니다**([LICENSE](LICENSE) 참고). 설계에 가해진 변경은 사용자가 직접 확인해야 합니다.

## 보안 참고

- **로컬 전용:** 브리지는 **127.0.0.1**에서만 연결을 받습니다. 요청에는 `install-bridge`가 만든 무작위 **접근 토큰**이 있어야 합니다.
- **Tcl 실행:** Capture 안에서 임의 Tcl을 실행하는 기능(`capture_exec_tcl`)은 **기본적으로 꺼져 있습니다**. 필요할 때만 `EDA_MCP_ALLOW_EXEC=1`로 켜세요. 켜면 사용자 권한으로 Capture가 할 수 있는 모든 일을 할 수 있습니다.
- **AI 서비스로 가는 데이터:** 툴이 돌려주는 설계 데이터(부품 목록, 넷리스트, 미리보기 이미지, 템플릿)는 클라이언트가 쓰는 AI 서비스로 전송됩니다. 다루는 설계에 이것이 허용되는지 확인하세요.
- **회사 템플릿:** 회사 템플릿과 라이브러리는 비공개 폴더(`template_dirs`)에 두고, 공개 저장소에 커밋하지 마세요.

## 상태

버전 0.2.0입니다. 모든 기능을 Capture DBO API 목(mock)으로 테스트했지만, **실제 Capture 17.2 설치 환경에서는 아직 확인하지 않았습니다**.
- 배치 기능은 Capture의 UI 레벨 명령을 씁니다. 이 문법은 빌드마다 다를 수 있으며, 설정에서 조정할 수 있습니다.
- **[수동 테스트 체크리스트](docs/manual-test.ko.md)**로 검증을 도와주세요.

변경 내역: [CHANGELOG.md](CHANGELOG.md)

## 관련 저장소

[`eda-mcp-core`](https://github.com/YohanJohnChoi/eda-mcp-core) (공통 코드) · [`orcad-capture-166-mcp`](https://github.com/YohanJohnChoi/orcad-capture-166-mcp) · [`pads-layout-vx-mcp`](https://github.com/YohanJohnChoi/pads-layout-vx-mcp)

## 라이선스와 상표

[MIT](LICENSE)

This project is not affiliated with or endorsed by Cadence Design Systems. OrCAD is a trademark of Cadence Design Systems, Inc.
(이 프로젝트는 Cadence Design Systems와 관계가 없으며 Cadence의 보증을 받지 않았습니다. OrCAD는 Cadence Design Systems, Inc.의 상표입니다.)
PADS는 Siemens의 상표입니다. 이 저장소에는 Cadence의 소프트웨어, 문서, 라이브러리가 포함되어 있지 않습니다.
