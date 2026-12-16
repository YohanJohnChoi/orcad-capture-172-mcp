# 툴 레퍼런스: OrCAD Capture 17.2 MCP 서버

[English](TOOLS.md) | **한국어**

툴은 AI가 골라서 호출합니다. 사용자는 평소 말로 요청하면 됩니다.
이 문서는 무엇이 되고 무엇이 안 되는지 정리한 것입니다. 무엇을 요청할 수 있고 어떤 결과가 나올지 가늠할 때 참고하세요.
흔히 기대하지만 **안 되는** 기능은 **[LIMITATIONS.ko.md](LIMITATIONS.ko.md)**에 따로 정리했습니다.

- **모드**
  - `R`: 읽기 전용 모드(`EDA_MCP_MODE=read`)에서도 동작합니다.
  - `W`: 쓰기 모드(기본값)가 필요합니다.
  - `X`: 임의 Tcl을 실행하므로 `EDA_MCP_ALLOW_EXEC=1`도 필요합니다.
- **설계 변경**: Capture 메모리의 디자인이 바뀝니다. `.dsn` 파일에는 `capture_save_design`을 호출해야 반영됩니다.
- **백업**: `W` 툴은 무언가를 바꾸기 전에 저장된 `.dsn`을 옆의 `mcp_backups\`에 복사합니다([백업](#백업) 참고).
- 모든 구조화된 툴은 Capture Project Manager에서 선택된 **활성 디자인**에 대해 동작합니다.
- 상태 표시:
  - ✅ 구현됨. Capture API 목(mock)으로 테스트함.
  - 🧪 실험적. 사용 중인 Capture 빌드에서 확인이 필요함.
  - 아직 실제 Capture 17.2에서 검증된 기능은 없습니다([상태](#상태와-검증) 참고).

## 좌표

Capture는 위치를 **데이터베이스 단위(100 = 1인치)**로 저장합니다.
- 기본 그리드는 10(0.1인치)이며, 툴이 받은 모든 좌표는 **그리드에 맞춰 스냅**됩니다.
- x는 오른쪽으로 증가하고 y는 **아래쪽으로** 증가합니다. (0, 0)은 페이지 왼쪽 위입니다.
- A 사이즈 페이지는 1100 × 850입니다.

## 한눈에 보기

### 조회와 검토 (v0.1)

| # | 툴 | 하는 일 | 모드 | 설계 변경 |
|---|---|---|---|---|
| 1 | `capture_status` | 브리지 연결, Tcl 버전, 활성 디자인 | R | |
| 2 | `capture_list_designs` | 열린 디자인 | R | |
| 3 | `capture_list_pages` | 회로도 폴더와 페이지 | R | |
| 4 | `capture_list_parts` | 배치된 부품(값, 풋프린트, 라이브러리, 페이지) | R | |
| 5 | `capture_get_part` | 부품 하나의 모든 속성과 핀별 넷 | R | |
| 6 | `capture_list_nets` | 넷 이름 | R | |
| 7 | `capture_get_netlist` | 핀 단위 연결 정보 | R | |
| 8 | `capture_export_pads_netlist` | PADS-PCB 넷리스트 파일 작성 | R | 아니오(파일 작성) |
| 9 | `capture_compare_with_pads` | 회로도와 PADS 넷리스트/ASCII 비교 | R | |
| 10 | `capture_find_commands` | Capture의 Tcl 명령 검색 | R | |
| 11 | `capture_set_part_property` | 부품 속성 하나 변경 | W | 예 |
| 12 | `capture_save_design` | 활성 디자인 저장 | W | .dsn 저장 |
| 13 | `capture_run_menu` | Capture 메뉴 명령 실행 | W | 경우에 따라 |
| 14 | `capture_describe_object` | DBO 객체의 메서드 목록 | X | 경우에 따라 |
| 15 | `capture_exec_tcl` | Capture 안에서 임의 Tcl 실행 | X | 경우에 따라 |

### 안전장치 (0.2 신규)

| # | 툴 | 하는 일 | 모드 | 상태 |
|---|---|---|---|---|
| 16 | `capture_get_settings` | 적용 중인 설정과 설정 파일 경로 | R | ✅ |
| 17 | `capture_backup_design` | 저장된 .dsn 즉시 백업 | R | ✅ |
| 18 | `capture_list_backups` | 활성 디자인의 백업 목록(최신순) | R | ✅ |
| 19 | `capture_set_properties` | 여러 속성을 한 번에 변경. 전부 성공 아니면 전부 취소. **기본값 dry run** | W | ✅ |
| 20 | `capture_delete_parts` | 부품 삭제. **기본값 dry run** | W | ✅ 🧪 |

### 배치 (0.2 신규)

| # | 툴 | 하는 일 | 모드 | 상태 |
|---|---|---|---|---|
| 21 | `capture_open_page` | Capture 편집기에서 페이지 열기 | W | 🧪 |
| 22 | `capture_place_part` | 라이브러리 부품 배치. **새 레퍼런스를 돌려줌** | W | 🧪 |
| 23 | `capture_rotate_part` | 0/90/180/270° 회전(속성 글자도 함께 회전) | W | ✅ |
| 24 | `capture_mirror_part` | 미러 / 미러 해제 | W | ✅ |
| 25 | `capture_move_part` | 그리드 위치로 이동 | W | ✅ |
| 26 | `capture_place_wire` | 와이어 그리기 | W | 🧪 |
| 27 | `capture_place_net_alias` | 와이어에 넷 별칭(라벨) 붙이기 | W | 🧪 |
| 28 | `capture_connect_pin_by_label` | 핀 방향으로 짧은 스텁 와이어 + 넷 별칭 | W | 🧪 |
| 29 | `capture_get_pin_geometry` | 핀 절대 좌표와 방향 | R | ✅ |
| 30 | `capture_get_part_bbox` | 부품 영역(속성 글자 포함/제외) | R | ✅ |

### 검사와 시각 확인 (0.2 신규)

| # | 툴 | 하는 일 | 모드 | 상태 |
|---|---|---|---|---|
| 31 | `capture_get_page_geometry` | 페이지 원시 형상(부품, 핀, 와이어, 별칭, 심볼) | R | ✅ |
| 32 | `capture_check_page` | 겹침, 그리드 이탈, 와이어 교차, 미연결 핀, 끊긴 와이어, 별칭 충돌, 페이지 밖 객체 검사 | R | ✅ |
| 33 | `capture_render_preview` | DB로 그린 PNG 미리보기. 문제 위치는 빨간 원으로 표시 | R | ✅ |
| 34 | `capture_pdf_environment` | Capture PDF 내보내기에 필요한 것과 빠진 것 | R | ✅ |
| 35 | `capture_export_pdf` | Capture 자체 기능으로 PDF 내보내기 | R | 🧪 |
| 36 | `capture_pdf_to_images` | PDF 페이지를 전체 이미지 + 확대 타일로 변환 | R | ✅ |

### 템플릿과 자동 배치 (0.2 신규)

| # | 툴 | 하는 일 | 모드 | 상태 |
|---|---|---|---|---|
| 37 | `capture_list_templates` | 회로 블록 템플릿과 파라미터 목록 | R | ✅ |
| 38 | `capture_get_template` | 템플릿 하나의 정의 | R | ✅ |
| 39 | `capture_place_template` | 파라미터로 블록(부품 + 라벨) 배치. 실패하면 되돌림 | W | 🧪 |
| 40 | `capture_template_from_region` | 페이지 일부를 새 템플릿으로 저장 | R | ✅ |
| 41 | `capture_auto_place` | 기능 그룹을 페이지 영역에 충돌 없이 배치한 뒤 핀에 라벨 연결 | W | 🧪 |

여기서 🧪는 해당 툴이 Capture의 **UI 레벨 Tcl 명령**(`PlacePart`, `PlaceWire`, `PlaceNetAlias`, `OPage`)을 쓴다는 뜻입니다. 이 명령의 문법은 Capture 빌드마다 다를 수 있어 설정에서 바꿀 수 있습니다([설정 파일](#설정-파일) 참고). 같은 툴이라도 DB 레벨에서 하는 작업은 ✅입니다. 새 부품 찾기, 이름 붙이기, 회전, 다시 읽어 검증하기가 여기에 해당합니다.

## 할 수 있는 것과 없는 것

| 작업 | 지원 | 방법 |
|---|---|---|
| 페이지, 부품, 속성, 핀, 넷 조회 | ✅ | 2–7번 |
| 레퍼런스/페이지로 부품 찾기(와일드카드 `U*`, `*PWR*`) | ✅ | `capture_list_parts` |
| BOM 형태 목록, 풋프린트/값 누락 찾기 | ✅ | `capture_list_parts` + AI 분석 |
| 속성 하나 수정, 또는 미리보기·롤백과 함께 여러 개 수정 | ✅ | 11, 19번 |
| 저장(이전 파일 자동 백업) | ✅ | 12번 |
| PADS용 넷리스트, 회로도와 보드 비교 | ✅ | 8–9번 |
| 부품을 배치하고 바로 레퍼런스 받기 | ✅ 🧪 | 22번 |
| 부품 회전, 미러, 이동 | ✅ | 23–25번 |
| 넷 라벨로 핀 연결(스텁 + 별칭) | ✅ 🧪 | 28번 |
| 검증된 회로 블록 배치(분압, 풀업, RC, 디커플링, 크리스털 등) | ✅ 🧪 | 37–39번 |
| 부품 그룹을 페이지 영역에 정렬(전원은 위, 커넥터는 왼쪽, 신호는 왼쪽에서 오른쪽으로) | ✅ 🧪 | 41번 |
| 겹침, 그리드 이탈, 교차, 미연결 핀 등 페이지 검사 | ✅ | 32번 |
| 페이지를 이미지로 보기 | ✅ | 33번(추가 설치 없음), 35–36번(Ghostscript 필요) |
| 부품 삭제 | ✅ 🧪 | 20번(dry run 먼저) |
| 멀리 떨어진 핀 사이 와이어 자동 라우팅 | ❌ 의도적으로 제외 | 짧은 스텁 + 넷 라벨로 연결합니다. 더 안정적이고 읽기 쉽습니다 |
| 버스, 계층 블록, 포트, 오프페이지 커넥터 그리기 | ⚠️ 고급 | `capture_exec_tcl`로만 가능 |
| 와이어/별칭 삭제, 세션 전체 되돌리기 | ⚠️ | 백업 복원(18번) |
| Annotate, DRC, BOM 리포트, Allegro 등 다른 넷리스트 | ⚠️ Capture 자체 명령 사용 | `capture_run_menu` / `capture_exec_tcl`. 대화상자는 사람이 눌러야 합니다 |
| 라이브러리 부품(.olb) 편집 | ⚠️ 고급 | `capture_exec_tcl`로만 가능 |
| 계층 occurrence 속성 | ❌ | 인스턴스 속성만 다룸 |
| Capture CIS DB, PSpice, PCB 레이아웃 | ❌ | 미지원 |
| Capture 창 여러 개 동시 사용 | ❌ | 포트 하나에 브리지 하나. 먼저 뜬 Capture 창이 브리지를 가짐 |
| 원격 PC, 네트워크 접속 | ❌ | 의도적으로 localhost만 허용 |

## AI가 회로를 그리는 방식 (요청 요령)

**어디에** 놓을지는 서버가 정하고, **무엇을** 놓을지는 AI가 정합니다. 실제로는 이렇게 진행합니다.

1. 좌표를 직접 지정하기보다 **템플릿**(`capture_place_template`)이나 **자동 배치**(`capture_auto_place`)를 먼저 씁니다.
2. 긴 와이어 대신 **넷 라벨**(`capture_connect_pin_by_label`)로 연결합니다.
3. 단계마다 **`capture_check_page`**를 실행하고, 필요하면 **`capture_render_preview`**로 그림을 봅니다. 지적된 문제를 고친 뒤 다시 검사합니다.
4. 대량 수정과 삭제는 **dry run** 결과를 먼저 보여 줍니다.

요청 예: *"PAGE2에 자동 배치로 넣어줘. 입력 그룹: R 10k(1번 핀 IN_A, 2번 핀 ADC0), C 100n(ADC0, GND). U1 아래에 바이패스 커패시터 100n(VCC, GND). 그다음 페이지 검사하고 미리보기 보여줘."*

## 툴 상세

### 1–15: 조회, 수정, 내보내기 (0.1부터)

- **`capture_status`**
  - 실패하지 않습니다.
  - `connected`, `port`, `api_version`, `tcl_version`, `executable`, `active_design`(.dsn 경로)을 돌려줍니다. 연결이 안 되면 `error`를 돌려줍니다.
- **`capture_list_designs`**, **`capture_list_pages`**
  - 열린 디자인 목록을 돌려줍니다.
  - `[{schematic, pages}]` 형태이며 계층 하위 회로도도 포함합니다.
- **`capture_list_parts(schematic="", page="", ref_pattern="")`**
  - 필터는 대소문자를 구분하지 않는 와일드카드입니다.
  - `ref`, `value`, `footprint`, `source_part`, `source_lib`, `schematic`, `page`를 돌려줍니다.
  - 멀티 섹션 부품(U1A, U1B)은 섹션마다 따로 나옵니다.
  - 재사용된 계층 블록은 한 번만 나옵니다.
- **`capture_get_part(ref)`**
  - 적용된 모든 속성과 핀별 넷을 돌려줍니다.
  - 같은 레퍼런스가 여러 개면 첫 번째 부품을 돌려줍니다.
- **`capture_list_nets(pattern="")`**, **`capture_get_netlist()`**
  - 넷 이름 목록과 `{net: ["U1.7", ...]}`을 돌려줍니다.
  - 페이지 레벨 이름 기준입니다. 별칭, 전원 심볼, 오프페이지 커넥터는 이름이 같으면 합쳐집니다.
  - 계층 포트를 거친 이름 변경은 반영하지 **않으므로** 생산용이 아니라 검토용으로 쓰세요.
- **`capture_export_pads_netlist(output_path)`**
  - `*PADS-PCB*` 넷리스트를 씁니다.
  - 파트 타입은 Value(공백은 `_`로 바뀜), 디칼은 PCB Footprint입니다.
- **`capture_compare_with_pads(pads_file)`**
  - 회로도(`a`)와 PADS 넷리스트 또는 `.asc`(`b`)를 비교합니다.
  - 부품, 파트 타입, 넷, 핀 이동을 보여 줍니다.
  - 이름으로 비교하므로, 이름이 바뀐 넷은 하나가 빠지고 하나가 추가된 것으로 나옵니다.
- **`capture_find_commands(pattern="*Dbo*")`**: 사용 중인 빌드의 Tcl 명령을 검색합니다.
- **`capture_set_part_property(ref, name, value)`** (W)
  - 인스턴스 속성을 설정하고 다시 읽어 확인합니다.
  - 백업 정보도 함께 돌려줍니다.
- **`capture_save_design()`** (W)
  - 디자인을 저장합니다. `method`는 `dbo`이고, 안 되면 `menu`로 대신 저장합니다.
  - 이전에 저장된 파일을 먼저 백업합니다.
- **`capture_run_menu(menu_path)`** (W)
  - 메뉴 명령을 실행합니다. 예: `File::Save`. 영문 UI 이름 기준입니다.
  - 대화상자가 뜨는 명령은 사람이 닫을 때까지 기다립니다.
- **`capture_describe_object(tcl_expression)`**, **`capture_exec_tcl(script, timeout_seconds=120)`** (X)
  - 임의 Tcl을 실행합니다. **`EDA_MCP_ALLOW_EXEC=1`이 아니면 꺼져 있습니다**([보안](#보안) 참고).
  - Capture 17.2은 Tcl 8.4를 쓰므로 `dict`, `{*}`, `lmap`을 쓸 수 없습니다.
  - 스크립트에서 쓸 수 있는 헬퍼:
    - 탐색: `::mcpcap::activeDesign`, `::mcpcap::schematics`, `::mcpcap::pages`, `::mcpcap::partInsts`, `::mcpcap::pins`, `::mcpcap::locate`
    - 부품: `::mcpcap::refOf`, `::mcpcap::prop`, `::mcpcap::instGeom`, `::mcpcap::pageGeometry`
    - JSON 출력: `::mcpjson::*`

### 16. `capture_get_settings`
기본값에 설정 파일 내용을 합친, 실제로 적용 중인 설정을 돌려줍니다. 결과에 파일 경로(`_path`)와 파일이 있는지(`_exists`)도 나옵니다.

### 17–18. `capture_backup_design`, `capture_list_backups`
- `capture_backup_design`은 저장된 `.dsn`을 지금 복사합니다.
- `capture_list_backups`는 `path`, `size`, `time`을 최신순으로 돌려줍니다.
- 백업 복원 방법:
  1. Capture에서 디자인을 닫습니다.
  2. 백업 파일을 `.dsn` 위에 복사합니다.
  3. 디자인을 다시 엽니다.

### 19. `capture_set_properties(changes, dry_run=True)`
| 파라미터 | 의미 |
|---|---|
| `changes` | `[{"ref": "R1", "name": "Value", "value": "4k7"}, ...]` |
| `dry_run` | `true`(기본값)이면 `이전 → 새 값` 표만 돌려줌 |

- 모든 레퍼런스를 먼저 확인합니다. 변경 중 하나라도 실패하면 이미 바꾼 값을 **원래대로 되돌리고** 오류에 그 사실을 적습니다.
- `changes`(ref, property, old, new)와 `applied`를 돌려줍니다.

### 20. `capture_delete_parts(refs, dry_run=True)`
- dry run(기본값)에서는 삭제될 부품 목록만 보여 줍니다.
- 없는 레퍼런스가 하나라도 있으면 **아무것도** 지우지 않습니다.
- API로는 삭제를 되돌릴 수 없으며, 자동 백업으로 복원해야 합니다.
- 🧪 `DeletePartInst`, `DeleteObject`, `Delete` 메서드를 이 순서로 시도합니다.
- 삭제된 부품에 붙어 있던 와이어와 라벨은 그대로 남습니다. 삭제 후 `capture_check_page`를 실행하세요.

### 21. `capture_open_page(schematic, page)` 🧪
Capture 편집기에서 페이지를 엽니다. 배치 명령은 열린 페이지에 적용됩니다. 설정 템플릿 `ui.open_page`가 비어 있으면 이 단계를 건너뛰므로 페이지를 직접 열어야 합니다.

### 22. `capture_place_part(lib, part, x, y, rotation=0, mirror=False, reference="", value="", properties={}, schematic="", page="")` 🧪
| 파라미터 | 의미 |
|---|---|
| `lib` | 라이브러리 파일 이름(예: `DISCRETE.OLB`) 또는 전체 경로. 이름만 주면 설정의 `library_dirs`와 Capture의 `tools\capture\library`에서 찾음 |
| `part` | 해당 라이브러리 안의 부품 이름 |
| `x`, `y` | 원점, 데이터베이스 단위(그리드 스냅) |
| `rotation` | 0, 90, 180, 270 |
| `reference` | 비우면 접두어별로 다음 빈 번호를 씀(`R7`, `C12` …) |
| `value`, `properties` | 배치 직후 설정 |
| `schematic`, `page` | 주면 먼저 엶. 없으면 Capture에 열려 있는 페이지를 씀 |

- **레퍼런스**, 페이지, 찾아낸 라이브러리 경로, 부품 형상 전체를 돌려줍니다. 그래서 다음 단계에서 바로 이름으로 그 부품을 다룰 수 있습니다.
- 동작 방식:
  1. UI 명령 `PlacePart`로 부품을 놓습니다.
  2. 배치 전후의 디자인을 비교해 새 부품을 찾습니다.
  3. DB API로 레퍼런스, 값, 속성, 회전, 미러를 설정합니다.
- 부품이 생기지 않으면 분명한 오류를 돌려주고, 다른 것은 바꾸지 않습니다.

### 23–25. `capture_rotate_part(ref, rotation)`, `capture_mirror_part(ref, mirror=True)`, `capture_move_part(ref, x, y)`
- 부품의 새 형상(원점, 회전, 미러, 영역, 핀, 속성 글자)을 돌려줍니다.
- 속성 글자도 함께 회전합니다. `ui.init_commands`로 `RotateInstPropInContext`를 자동으로 켭니다.
- 부품을 옮겨도 연결된 와이어는 **따라오지 않습니다**. 넷 라벨 연결을 권장하며, 옮긴 뒤에는 페이지를 검사하세요.

### 26–27. `capture_place_wire(x1, y1, x2, y2)`, `capture_place_net_alias(x, y, name)` 🧪
- 열린 페이지에 적용됩니다.
- 좌표는 그리드에 스냅됩니다.
- 별칭은 와이어 위에 있어야 합니다.

### 28. `capture_connect_pin_by_label(ref, pin, net, stub_length=0)` 🧪
- `pin`은 핀 번호 또는 핀 이름입니다.
- 회전과 미러를 반영해 **핀이 향하는 방향**으로 스텁을 긋습니다.
- 스텁은 기본 30단위입니다. 왼쪽을 향한 핀은 라벨 글자가 와이어 위에 들어가도록 스텁을 늘립니다.
- 스텁 끝 근처에 별칭을 붙인 뒤 **페이지를 다시 읽어**, 와이어와 별칭이 확인되면 `verified: true`를 돌려줍니다.
- 숨은 전원 핀은 넷 이름으로 연결되므로 거부합니다.
- 라우팅은 하지 않습니다.

### 29–30. `capture_get_pin_geometry(ref)`, `capture_get_part_bbox(ref)`
- **핀**(`capture_get_pin_geometry`): 절대 좌표, `direction`(left/right/up/down), 넷, 숨김 여부.
- **영역**(`capture_get_part_bbox`): `body`, 그리고 보이는 속성 글자까지 포함한 `with_text`. 글자 크기는 설정의 text metrics로 추정합니다.

### 31–32. `capture_get_page_geometry`, `capture_check_page(schematic="", page="", max_issues=200)`
`schematic`과 `page`를 생략했을 때 디자인에 페이지가 하나뿐이면 그 페이지를 씁니다. 여러 개면 고를 수 있는 페이지 목록을 오류로 돌려줍니다.

`capture_check_page`는 `ok`, 유형별 개수가 담긴 `summary`, `issues`(유형, 메시지, x, y, refs)를 돌려줍니다. 검사 유형은 다음과 같습니다.

| 유형 | 의미 |
|---|---|
| `overlap_part_part` | 부품 몸체끼리 겹침 |
| `overlap_text` | 속성 글자가 다른 부품이나 글자와 겹침 |
| `off_grid` | 부품 원점, 핀, 와이어 끝이 그리드 밖 |
| `wire_crossing` | 와이어 교차(T 접속과 끝점 공유는 제외) |
| `unconnected_pin` | 와이어, 넷, NC 표시가 없는 보이는 핀 |
| `dangling_wire` | 아무 데도 닿지 않은 와이어 끝(라벨 스텁은 제외) |
| `conflicting_aliases` | 연결된 와이어 묶음 하나에 넷 이름이 둘 |
| `out_of_page` | 페이지 테두리 밖 객체 |

글자 크기는 설정의 `text_metrics`로 추정하므로 `overlap_text`는 약간 어긋날 수 있습니다. 나머지 검사는 정확합니다.

### 33. `capture_render_preview(schematic="", page="", region=None, highlight=True, max_px=1600)`
- **PNG 이미지**와 JSON 범례를 돌려줍니다.
- DB 정보로 그립니다: 그리드, 페이지 테두리, 핀이 달린 부품 박스, 와이어(초록), 넷 라벨(갈색), 속성 글자, 전원/오프페이지 심볼.
- `capture_check_page`에서 나온 문제는 **빨간 원과 번호**로 표시합니다.
- `region=[left, top, right, bottom]`을 주면 그 부분을 확대합니다.
- Capture 화면을 그대로 옮긴 것이 아니라 회로 스케치입니다. 배치 상태를 판단할 때 쓰고, 정확한 답은 `capture_check_page`로 확인하세요.

### 34–36. PDF
- **`capture_pdf_environment()`**는 PDF 내보내기가 가능한지와 무엇을 설치·설정해야 하는지 알려 줍니다.
  - Ghostscript 위치
  - 프린터 목록(PostScript 프린터 표시)
  - Capture의 PDF Tcl 패키지와 프로시저
  - 설정된 `pdf.export_tcl`
- **`capture_export_pdf(output_path)`** 🧪는 설정의 `pdf.export_tcl`에 적힌 Tcl을 실행합니다.
  - 자리표시자: `{output}`, `{ps_printer}`, `{ghostscript}`
  - Capture의 PDF 내보내기 명령은 빌드마다 다르므로, 직접 기록하기 전까지는 비어 있습니다. 기록 방법:
    1. Command Window에서 `SetOptionBool Journaling TRUE`를 실행합니다.
    2. **File ▸ Export ▸ PDF**를 한 번 실행합니다.
    3. 기록된 명령을 설정에 복사합니다.
- **`capture_pdf_to_images(pdf_path, page=1, dpi=200, tiles=2)`**는 PDF 페이지를 이미지로 바꿉니다(pypdfium2 사용).
  - 전체 이미지 1장
  - 8%씩 겹치는 `tiles × tiles`개의 확대 타일. 핀 번호까지 읽을 수 있습니다.

### 37–40. 템플릿
템플릿 파일 형식(JSON, 좌표는 블록 원점 기준 상대값):
```json
{
  "name": "pullup", "description": "...",
  "params": {"NET": {"default": "SDA"}, "RAIL": {"default": "+3V3"}, "R_VAL": {"default": "4k7"}},
  "parts": [{"id": "R", "lib": "${LIB}", "part": "R", "x": 0, "y": 0, "rotation": 90,
             "ref_prefix": "R", "value": "${R_VAL}"}],
  "pin_labels": [{"part": "R", "pin": "1", "net": "${RAIL}"}, {"part": "R", "pin": "2", "net": "${NET}"}],
  "wires": [[0, 0, 0, 20]], "labels": [{"x": 0, "y": 10, "net": "${NET}"}]
}
```
- **내장 범용 예제**: `voltage_divider`, `pullup`, `rc_lowpass`, `decoupling_x4`, `crystal_load_caps`
  - 기본값으로 `DISCRETE.OLB`의 R, C, CRYSTAL을 씁니다.
  - 사용하는 라이브러리에 맞게 `LIB`와 부품 파라미터를 바꾸세요.
- **직접 만든 템플릿**: `template_dirs`에 등록한 폴더에 넣습니다. 내장 템플릿과 이름이 같으면 직접 만든 쪽이 우선합니다.
- **`capture_place_template(name, x, y, params, schematic, page, dry_run=False)`**
  - dry run이면 절대 좌표로 계산한 계획을 돌려줍니다.
  - 실제 실행하면 새 레퍼런스로 부품을 놓고, 라벨을 붙여 검증한 뒤 페이지 검사까지 합니다.
  - 중간에 실패하면 그때까지 놓은 부품을 **다시 지웁니다**.
- **`capture_template_from_region(name, left, top, right, bottom, ...)`**는 사각형 안에 완전히 들어간 모든 것을 템플릿으로 만듭니다.
  - 값은 `<REF>_VALUE` 파라미터가 됩니다.
  - 넷 라벨도 파라미터가 됩니다.

  저장 위치는 `template_save_dir`(기본값 `%APPDATA%\eda-mcp\orcad-capture-172\templates`)이며, 이 저장소에는 절대 저장하지 않습니다.

> **회사 템플릿**에는 회사의 설계 노하우가 들어 있습니다. 비공개 폴더나 저장소에 보관하고, 이 프로젝트의 공개 포크에 커밋하지 마세요.

### 41. `capture_auto_place(spec, schematic="", page="", dry_run=False)` 🧪
```json
{"groups": [
  {"name": "LDO", "zone": "power", "parts": [
     {"lib": "DISCRETE.OLB", "part": "C", "value": "10u", "pins": {"1": "+3V3", "2": "GND"}},
     {"lib": "DISCRETE.OLB", "part": "C", "value": "100n", "pins": {"1": "+3V3", "2": "GND"},
      "near": {"ref": "U1", "side": "above"}}
  ]}],
 "connect": true}
```
- **영역**은 설정의 `layout.zones`에서 페이지 비율로 정합니다. 기본값은 다음과 같습니다.
  - 전원: 위쪽
  - 커넥터: 왼쪽
  - 입력 → 처리 → 출력: 왼쪽에서 오른쪽으로
- 부품을 하나씩 놓고 크기를 잽니다. 속성 글자와, 라벨 스텁이 차지할 공간까지 포함합니다.
- 그다음 기존 객체를 피하면서 `layout.gap` 간격으로 줄 단위로 채웁니다.
- `near`는 기존 부품 옆에 놓습니다. 요청한 쪽에 자리가 없으면 다른 쪽을 시도합니다.
- 영역이 가득 차면 오류로 알려 주고, 그때까지 놓은 부품을 지웁니다.
- 영역, 배치된 부품, 연결 정보와 페이지 검사 요약을 돌려줍니다.

## 설정 파일

`uv run orcad-capture-172-mcp init-settings`로 만듭니다. 파일은 `%APPDATA%\eda-mcp\orcad-capture-172\settings.json`에 저장되며, `ORCAD_CAPTURE_CONFIG`로 다른 파일을 지정할 수 있습니다. 파일에 없는 항목은 기본값을 씁니다.

| 항목 | 기본값 | 의미 |
|---|---|---|
| `grid` | `10` | 그리드, 데이터베이스 단위(0.1인치) |
| `units_per_inch` | `100` | 1인치당 데이터베이스 단위 |
| `page_size` | `1100 × 850` | 페이지 크기를 읽지 못할 때 사용 |
| `stub_length` | `30` | 라벨 스텁 길이 |
| `text_metrics` | `char_width 6, height 8` | 겹침 검사용 글자 크기 추정값 |
| `library_dirs` | `[]` | `.olb`를 찾을 폴더(하위 폴더 포함) |
| `cdsroot` | `""` | Cadence 폴더. 비우면 Capture에서 자동으로 찾음 |
| `template_dirs` | `[]` | 직접 만든 템플릿 폴더 |
| `template_save_dir` | `""` | 추출한 템플릿을 저장할 곳(기본값: 설정 폴더의 `\templates`) |
| `layout.zones` | 위 설명 참고 | `{이름: [left, top, right, bottom]}` 페이지 비율. 지정하면 기본 영역 전체를 대체 |
| `layout.gap` | `80` | 배치되는 부품 사이 간격 |
| `layout.near_depth` | `200` | `near`에 쓰는 띠의 깊이 |
| `backup.enabled` / `dir` / `keep` | `true` / `""` / `30` | 자동 백업. `dir`이 비면 .dsn 옆의 `mcp_backups` |
| `responsive_timeout` | `5` | "Capture is not responding(대화상자가 열려 있음?)"으로 판단하기까지 걸리는 초 |
| `ui.place_part` | `PlacePart {x} {y} {lib} {part} "" FALSE` | 부품 배치 Tcl 템플릿 |
| `ui.place_wire` | `PlaceWire {x1} {y1} {x2} {y2}` | 와이어 Tcl 템플릿 |
| `ui.place_net_alias` | `PlaceNetAlias {x} {y} {name}` | 넷 별칭 Tcl 템플릿 |
| `ui.open_page` | `OPage {schematic} {page}` | 페이지 열기 Tcl 템플릿(비우면 페이지를 직접 엶) |
| `ui.coordinate_scale` | `0.01` | 데이터베이스 단위를 UI 명령 단위(인치)로 바꾸는 배율 |
| `ui.offsets_relative` | `true` | DBO 핀 오프셋이 부품 원점 기준인지 여부 |
| `ui.init_commands` | `["SetOptionBool RotateInstPropInContext TRUE"]` | Capture 세션마다 한 번 실행 |
| `pdf.ghostscript` / `ps_printer` / `export_tcl` | `""` | PDF 내보내기(34–35번 참고) |

**`ui.*` 명령을 사용 중인 빌드에 맞추기**
1. Capture Command Window에서 `SetOptionBool Journaling TRUE`를 실행합니다.
2. 부품, 와이어, 넷 별칭을 손으로 하나씩 놓습니다.
3. 저널이나 Command Window에 기록된 Tcl을 확인합니다.
4. 기본값과 다르면 그 문법을 설정에 옮겨 적습니다. `{x}` 같은 자리표시자는 그대로 두세요.

## 백업

- **시점:** 첫 변경 전에 저장된 `.dsn`을 디자인 옆 `mcp_backups\<이름>.<YYYYmmdd-HHMMSS>.dsn`으로 복사합니다. 저장을 포함한 모든 `W` 툴에 적용됩니다.
- **중복 방지:** 저장된 버전 하나당 한 번만 복사하며, 파일이 다시 저장된 뒤에 새 사본을 만듭니다.
- **보관 개수:** 최신 `backup.keep`개(기본값 30)를 남깁니다.
- **범위:** 백업 대상은 디스크의 파일입니다. Capture 메모리에만 있는 저장 전 변경은 들어가지 않으니 자주 저장하세요.
- **복원:** Capture에서 디자인을 닫고, 백업 파일을 `.dsn` 위에 복사한 뒤 다시 엽니다.

## 보안

- **네트워크:** 브리지는 **127.0.0.1에서만** 연결을 받으므로 다른 컴퓨터는 접속할 수 없습니다.
- **접근 토큰:** `install-bridge`가 무작위 토큰을 만들어 브리지와 설정 폴더의 `bridge_token.txt`에 넣습니다. 토큰이 없는 요청은 거부하므로, 같은 PC의 다른 프로그램도 브리지로 Capture를 조작할 수 없습니다.
- **임의 Tcl 실행**(`capture_exec_tcl`, `capture_describe_object`)은 **기본적으로 꺼져 있습니다**.
  - 필요할 때만 `EDA_MCP_ALLOW_EXEC=1`로 켜세요.
  - 켜 두면 AI가 사용자 권한으로 Capture가 할 수 있는 모든 일(파일 접근, 다른 프로그램 실행 등)을 할 수 있습니다.
- **읽기 전용 모드:** `EDA_MCP_MODE=read`이면 설계를 바꾸는 툴이 모두 막힙니다.
- **설계 데이터는 AI 서비스로 전송됩니다.** 부품 목록, 넷리스트, 미리보기, 템플릿 내용은 대화의 일부로 클라이언트가 쓰는 AI 서비스에 전달됩니다. 다루는 설계를 AI 서비스로 보내도 되는지 회사 정책을 먼저 확인하세요.

## 제한사항

**검증**
- 모든 기능은 Capture DBO API 목과 Tcl 8.6으로 테스트했으며, **아직 실제 Capture 17.2에서는 확인하지 않았습니다**.
- 릴리스마다 이름이 다른 DBO 메서드는 후보를 순서대로 시도합니다. 사용 중인 빌드에 맞게 일부 조정이 필요할 수 있습니다.
- UI 레벨 명령(🧪)은 설정 변경이 필요할 가능성이 가장 큽니다.

**환경**
- Windows 전용이며, 브리지 포트 하나에 Capture 하나만 연결됩니다.
- 스크립트는 Capture의 UI 스레드에서 실행됩니다.
  - 요청을 처리하는 동안 Capture는 바쁜 상태입니다.
  - 모달 대화상자가 열려 있으면 요청이 막힙니다. 변경 전에 `responsive_timeout` 설정으로 이를 감지합니다.
- Capture에 프로젝트가 열려 있고 디자인이 활성 상태여야 합니다.

**그리기**
- 연결은 스텁 + 넷 라벨 방식만 지원하며, 멀리 떨어진 핀 사이 라우팅은 하지 않습니다.
- 부품을 옮겨도 와이어는 따라오지 않습니다.
- 부품을 삭제해도 와이어와 라벨은 남습니다.
- 템플릿이나 자동 배치가 중간에 실패하면 부품은 다시 지우지만, 실패 전에 그린 와이어와 라벨은 남습니다. 필요하면 백업을 복원하세요.
- 미리보기는 DB로 그리므로 심볼은 박스로 나오고 글자 크기는 추정값입니다.

**데이터**
- 넷리스트는 페이지 레벨 이름 기준이며, 계층 포트 이름 변경과 occurrence 데이터는 반영하지 않습니다.
- Capture가 문자열을 Windows 코드페이지로 넘기면 한글 같은 비ASCII 글자가 깨질 수 있습니다.
- 큰 디자인: 요청마다 디자인 전체를 훑으므로 부품이 수천 개면 몇 초 걸릴 수 있습니다.

## 상태와 검증

| 영역 | 구현 | 목으로 테스트 | 실제 Capture에서 확인 |
|---|---|---|---|
| 조회, 넷리스트, PADS 내보내기/비교 | ✅ | ✅ | 아직 |
| 백업, dry run, 롤백, 대화상자 감지, 토큰, exec 스위치 | ✅ | ✅ | 아직 |
| 회전, 미러, 이동, 핀 형상, 영역 | ✅ | ✅ | 아직 |
| 배치, 와이어, 별칭, 라벨, 템플릿, 자동 배치 | ✅ | ✅ | 아직. UI 명령 문법은 설정 조정이 필요할 수 있음 |
| 페이지 검사, 미리보기 이미지, PDF → 이미지 | ✅ | ✅ | 검사 자체는 순수 Python이라 Capture와 무관 |
| Capture를 통한 PDF 내보내기 | 🧪 진단 + 설정 가능한 명령 | 일부 | 아직 |

실제 Capture에서 이 기능들을 하나씩 확인하는 체크리스트는 **[manual-test.ko.md](manual-test.ko.md)**에 있습니다. 결과를 알려 주세요.
