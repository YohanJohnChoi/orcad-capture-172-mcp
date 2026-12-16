# 툴 레퍼런스: OrCAD Capture 17.2 MCP 서버

[English](TOOLS.md) | **한국어**

툴은 AI 어시스턴트가 알아서 골라 호출하므로, 사용자는 자연어로 요청하기만 하면 됩니다.
이 문서는 무엇을 할 수 있는지 정확히 정리한 것입니다. 무엇을 요청할 수 있고 어떤 결과가 나올지 가늠하는 데 쓰세요.

- **모드**: `R`은 읽기 전용 모드(`EDA_MCP_MODE=read`)에서도 동작하고, `W`는 쓰기 모드(기본값)가 필요합니다.
- **설계 변경**: Capture 메모리 안의 설계를 바꾸는 툴입니다. `capture_save_design`을 호출해야 `.dsn` 파일에 저장됩니다.
- 구조화된 툴은 모두 **활성 디자인**(Capture Project Manager에서 선택된 디자인)을 대상으로 합니다.

## 한눈에 보기

| # | 툴 | 기능 | 모드 | 설계 변경 |
|---|---|---|---|---|
| 1 | `capture_status` | 브리지 연결, Tcl 버전, 활성 디자인 | R | |
| 2 | `capture_list_designs` | 열린 디자인 목록 | R | |
| 3 | `capture_list_pages` | 스키매틱 폴더와 페이지 | R | |
| 4 | `capture_list_parts` | 부품 목록(값, 풋프린트, 라이브러리, 페이지) | R | |
| 5 | `capture_get_part` | 부품 하나의 전체 속성과 핀별 넷 | R | |
| 6 | `capture_list_nets` | 넷 이름 목록 | R | |
| 7 | `capture_get_netlist` | 디자인 전체 핀 단위 연결 | R | |
| 8 | `capture_export_pads_netlist` | PADS-PCB 넷리스트 파일 생성 | R | 없음(파일만 생성) |
| 9 | `capture_compare_with_pads` | 회로도와 PADS 넷리스트/ASCII 비교 | R | |
| 10 | `capture_find_commands` | Capture에서 쓸 수 있는 Tcl 명령 검색 | R | |
| 11 | `capture_set_part_property` | 부품 속성 변경 | W | 있음 |
| 12 | `capture_save_design` | 활성 디자인 저장 | W | .dsn 저장 |
| 13 | `capture_run_menu` | Capture 메뉴 명령 실행 | W | 가능 |
| 14 | `capture_describe_object` | DBO 객체 메서드 목록 | W | 가능(Tcl 평가) |
| 15 | `capture_exec_tcl` | Capture 안에서 임의 Tcl 실행 | W | 가능 |

## 할 수 있는 것과 없는 것

| 작업 | 지원 | 방법 |
|---|---|---|
| 페이지·부품·속성·핀·넷 조회 | ✅ | 2–7번 툴 |
| 레퍼런스/페이지로 부품 찾기(와일드카드 `U*`, `*PWR*`) | ✅ | `capture_list_parts` |
| BOM 형태 목록(Ref, Value, Footprint) | ✅ | `capture_list_parts` 결과를 어시스턴트가 묶어서 정리 |
| 풋프린트·값 누락 점검 | ✅ | `capture_list_parts` + 어시스턴트 분석 |
| Value, PCB Footprint, 사용자 속성 수정 | ✅ | `capture_set_part_property` |
| 저장 | ✅ | `capture_save_design` |
| PADS용 넷리스트, 회로도-보드 비교 | ✅ | 8–9번 툴 |
| Annotate, DRC, BOM 리포트, Allegro 등 기타 넷리스트 | ⚠️ Capture 자체 명령으로 | `capture_run_menu` / `capture_exec_tcl`. 대화상자는 사람이 눌러야 함 |
| 부품·와이어·넷 알리아스 배치, 객체 삭제 | ⚠️ 고급 | `capture_exec_tcl`로 Capture Tcl 명령 실행(`capture_find_commands`로 탐색) |
| 라이브러리(.olb) 부품 편집 | ⚠️ 고급 | `capture_exec_tcl`로만 가능, 구조화된 툴 없음 |
| 프로젝트 열기/생성/닫기 | ⚠️ 고급 | `capture_run_menu` / `capture_exec_tcl` |
| 계층 설계의 occurrence 속성 | ❌ | 미지원(인스턴스 속성만 다룸) |
| Capture CIS 데이터베이스(Part Manager, CIS 조회) | ❌ | 미지원 |
| PSpice 시뮬레이션 | ❌ | 미지원 |
| PCB 레이아웃(Allegro / OrCAD PCB Editor) | ❌ | 별도 툴이며 이 서버의 범위가 아님 |
| Capture 여러 개 동시 사용 | ❌ | 포트당 브리지 1개, 먼저 실행된 Capture가 사용 |
| 원격 PC/네트워크 접근 | ❌ | 의도적으로 같은 PC(localhost)만 허용 |

## 툴 상세

### 1. `capture_status`
실패 없이 연결 상태를 확인합니다.

- **파라미터**: 없음
- **반환**:
  - 연결된 경우: `connected`, `port`, `api_version`, `tcl_version`, `executable`, `active_design`(.dsn 전체 경로)
  - 연결 안 된 경우: `connected`, `port`, `error`
- **요청 예**: "Capture 연결됐어?"

### 2. `capture_list_designs`
- **파라미터**: 없음
- **반환**: 디자인 경로 목록
- **제한**: 이 Capture 빌드에서 세션의 디자인 목록을 순회할 수 없으면 활성 디자인만 반환합니다.

### 3. `capture_list_pages`
- **파라미터**: 없음
- **반환**: `[{schematic, pages: [...]}]`. 계층 하위 스키매틱도 포함합니다.

### 4. `capture_list_parts`
| 파라미터 | 형식 | 기본값 | 의미 |
|---|---|---|---|
| `schematic` | 문자열 | `""`(전체) | 스키매틱 폴더 이름, 와일드카드 가능 |
| `page` | 문자열 | `""`(전체) | 페이지 이름, 와일드카드 가능 |
| `ref_pattern` | 문자열 | `""`(전체) | 레퍼런스 패턴, 예: `U*`, `R1?` |

필터는 대소문자를 구분하지 않습니다.
- **반환**: 부품별 `ref`, `value`, `footprint`, `source_part`, `source_lib`, `schematic`, `page`
- **제한**:
  - 멀티 섹션 부품(U1A, U1B)은 배치된 섹션마다 한 번씩 나옵니다.
  - 여러 번 쓰인 계층 블록의 부품은 그려진 대로 한 번만 나옵니다(occurrence 미전개).
  - 페이지 나누기가 없어서 부품이 수천 개인 큰 설계는 시간이 걸립니다.

### 5. `capture_get_part`
| 파라미터 | 형식 | 의미 |
|---|---|---|
| `ref` | 문자열 | 레퍼런스(대소문자 무시, 예: `u5`) |

- **반환**:
  - `part`: 4번과 같은 항목
  - `properties`: Capture에 표시되는 유효 속성 전체(이름 → 값)
  - `pins`: 핀별 `number`, `name`, `net`
- **제한**:
  - 같은 레퍼런스가 여러 개면 처음 찾은 부품을 반환합니다.
  - 연결되지 않은 핀은 `net`이 빈 값입니다.
  - 숨겨진 전원 핀은 페이지 수준에서 넷이 할당된 경우에만 넷이 표시됩니다.

### 6. `capture_list_nets`
| 파라미터 | 형식 | 기본값 | 의미 |
|---|---|---|---|
| `pattern` | 문자열 | `""` | 넷 이름 필터, 예: `*CLK*` |

- **반환**: 스키매틱 페이지에서 찾은 넷 이름. 중복을 제거하고 정렬합니다.

### 7. `capture_get_netlist`
- **파라미터**: 없음
- **반환**: `{ "GND": ["U1.7", "C3.2", ...], ... }`
- **제한**:
  - **페이지 수준 넷 이름**을 기준으로 만듭니다. 이름이 같은 넷은 합칩니다(알리아스, 전역 전원 심볼, 오프페이지 커넥터와 같은 동작).
  - **계층 포트를 통한 이름 변경은 추적하지 않습니다.**
  - 생산용 Capture 공식 넷리스트를 대신할 수 없습니다. 검토·비교 용도로 쓰세요.

### 8. `capture_export_pads_netlist`
| 파라미터 | 형식 | 의미 |
|---|---|---|
| `output_path` | 문자열 | 저장할 파일, 예: `C:\work\board.net` (같은 이름이 있으면 덮어씀) |

- **생성**: `*PADS-PCB*` 넷리스트
  - Part type = **Value**(없으면 원본 부품 이름), 공백은 `_`로 바꿉니다.
  - Decal = **PCB Footprint**
  - 연결 정보는 7번 툴 결과를 씁니다.
- **반환**: 경로와 개수
- **제한**: `capture_get_netlist`와 같습니다. Part type을 Value에서 가져오므로, ECO import 전에 PADS 라이브러리와 맞는지 확인하세요.

### 9. `capture_compare_with_pads`
| 파라미터 | 형식 | 의미 |
|---|---|---|
| `pads_file` | 문자열 | PADS 넷리스트(`*PADS-PCB*`) 또는 PADS Layout ASCII 내보내기 파일(`.asc`) |

- **반환**: `a` = 회로도, `b` = PADS 파일 기준의 차이
  - 한쪽에만 있는 부품, Part type이 바뀐 부품
  - 한쪽에만 있는 넷
  - 한쪽에만 있는 핀, 다른 넷에 연결된 핀
- **제한**: 이름으로 비교합니다. 넷 이름을 바꾸면 넷 하나가 삭제되고 하나가 추가된 것으로 나옵니다.

### 10. `capture_find_commands`
| 파라미터 | 형식 | 기본값 | 의미 |
|---|---|---|---|
| `pattern` | 문자열 | `*Dbo*` | Tcl glob, 예: `Menu*`, `Place*`, `DboTclHelper_*`, `capGet*` |

- **반환**: 일치하는 명령 이름. 어시스턴트가 사용자의 Capture 빌드에 있는 API를 찾을 때 씁니다.

### 11. `capture_set_part_property` (W)
| 파라미터 | 형식 | 의미 |
|---|---|---|
| `ref` | 문자열 | 레퍼런스 |
| `name` | 문자열 | 속성 이름, 예: `Value`, `PCB Footprint`, `Tolerance` |
| `value` | 문자열 | 새 값 |

- **반환**: Capture에서 다시 읽은 값
- **제한**:
  - 처음 찾은 부품의 **인스턴스** 속성을 바꿉니다.
  - 읽기 전용 속성(빌드에 따라 `Part Reference` 등)은 Capture가 거부합니다.
  - 12번 툴로 저장하기 전까지는 파일에 반영되지 않습니다. API로 바꾼 내용은 실행 취소(Ctrl+Z)가 안 될 수 있으니 먼저 백업하세요.

### 12. `capture_save_design` (W)
- **파라미터**: 없음
- **반환**: `saved`, `method`(`dbo` = API로 저장, `menu` = `File::Save` 메뉴로 대체 저장)

### 13. `capture_run_menu` (W)
| 파라미터 | 형식 | 의미 |
|---|---|---|
| `menu_path` | 문자열 | Capture가 기록하는 형식의 메뉴 경로, 예: `File::Save`, `Edit::Select All` |

- **제한**:
  - 메뉴 경로는 Capture 버전과 UI 언어에 따라 다릅니다. 영문 UI 이름을 기준으로 합니다.
  - 대화상자를 여는 명령은 사람이 닫을 때까지 기다리므로 타임아웃이 날 수 있습니다.

### 14. `capture_describe_object` (W)
| 파라미터 | 형식 | 의미 |
|---|---|---|
| `tcl_expression` | 문자열 | DBO 객체를 반환하는 Tcl, 예: `GetActivePMDesign` |

- **반환**: SWIG 오류 메시지에서 뽑은 메서드 이름 목록과 원문 메시지
- 식을 실제로 실행하므로 쓰기 모드가 필요합니다.

### 15. `capture_exec_tcl` (W)
| 파라미터 | 형식 | 기본값 | 의미 |
|---|---|---|---|
| `script` | 문자열 | | Capture 안에서 전역 수준으로 실행할 Tcl 코드 |
| `timeout_seconds` | 숫자 | 120 | 대기 시간(초) |

- **반환**: 스크립트 결과(문자열)
- **스크립트에서 쓸 수 있는 헬퍼**:
  - `::mcpcap::activeDesign`, `::mcpcap::schematics`, `::mcpcap::pages`, `::mcpcap::partInsts`, `::mcpcap::pins`
  - `::mcpcap::refOf`, `::mcpcap::prop`, `::mcpcap::cstr` / `::mcpcap::str`(CString 변환)
  - `::mcpjson::*`(JSON 생성)
- **제한**:
  - Capture 17.2에는 **Tcl 8.4**가 내장되어 있어 `dict`, `{*}`, `lmap`을 쓸 수 없습니다.
  - `puts` 출력은 결과가 아니라 Capture Command Window에 나옵니다.
  - 타임아웃이 지나도 스크립트는 Capture에서 계속 실행됩니다. 결과만 받지 못합니다.

## 제한사항

**검증**
- DBO API 모의 객체로 테스트했고, **실제 Capture 17.2에서는 아직 검증하지 않았습니다.**
- 릴리스마다 다른 DBO 메서드 이름은 후보를 차례로 시도합니다(예: `GetReferenceDesignator` → `GetReference`). 사용하는 빌드에 따라 조정이 필요할 수 있습니다.

**환경**
- Windows 전용입니다(Capture가 Windows 전용).
- 브리지 포트 하나에 Capture 하나만 연결됩니다.
- 브리지는 같은 PC에서 오는 연결만 받습니다.
- 스크립트는 Capture UI 스레드에서 한 번에 하나씩 실행됩니다.
  - 요청을 처리하는 동안 Capture가 잠시 멈춥니다.
  - 모달 대화상자가 열려 있으면 닫힐 때까지 요청이 처리되지 않습니다.
- 디자인 관련 툴을 쓰려면 Capture에 프로젝트가 열려 있고 디자인이 활성화되어 있어야 합니다.

**데이터**
- 넷리스트는 페이지 수준 이름 기준이며, 계층 포트 이름 변경과 occurrence 정보는 반영하지 않습니다.
- Capture가 한글 등 비ASCII 문자열을 Windows 코드페이지로 넘기면 글자가 깨질 수 있습니다.
- 요청마다 설계 전체를 순회하므로 부품이 수천 개면 수 초가 걸릴 수 있습니다.

**안전**
- `EDA_MCP_MODE=read`이면 11–15번 툴이 차단됩니다.
- 쓰기 모드에서는 어시스턴트가 사용자와 같은 권한으로 Capture 안에서 어떤 Tcl이든 실행할 수 있습니다. 중요한 설계는 어시스턴트가 제안하는 작업을 확인하고 백업을 유지하세요.
