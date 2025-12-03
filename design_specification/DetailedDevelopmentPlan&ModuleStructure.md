# **로그 마스킹 GUI 개발 상세 계획 및 모듈 구조 (Detailed Development Plan & Module Structure)**

## **I. 모듈 아키텍처 (Module Architecture)**

본 프로젝트는 유지보수성, 확장성 및 테스트 용이성을 극대화하기 위해 PyQt의 **MVC(Model-View-Controller)** 패턴을 따르는 모듈 구조를 채택합니다. 모든 파일 I/O 및 마스킹 작업은 GUI의 응답성을 유지하기 위해 **비동기 스레드**에서 처리되어야 합니다.

| 파일/모듈 경로 | 역할 (Role) | 핵심 클래스/함수 (Core Components) | 상호작용 대상 (Interacts With) |
| :---- | :---- | :---- | :---- |
| main.py | 애플리케이션 진입점 및 초기화 | QApplication, MainWindow 인스턴스화 | gui/MainWindow.py, ConfigManager |
| config/config\_manager.py | 설정 파일(JSON/YAML) 관리 및 저장소 | ConfigManager, RuleModel | GUI (Rules Editor), MaskingLogic |
| logic/masking\_logic.py | 핵심 마스킹 알고리즘 구현 | MaskingLogic, mask\_hierarchy\_path(), apply\_regex\_rules() | WorkerThread |
| logic/worker\_thread.py | 비동기 파일 처리 및 모니터링 | WorkerThread (QThread 상속), pyqtSignal | MaskingLogic, FileStructureManager, MainWindow (Signal) |
| logic/file\_structure\_manager.py | 출력 파일 계층 구조 보존 관리 | FileStructureManager, calculate\_common\_root(), generate\_output\_path() | WorkerThread, MaskingLogic |
| gui/main\_window.py | 메인 GUI 레이아웃 및 사용자 이벤트 처리 | MainWindow (QMainWindow 상속) | 모든 GUI 컴포넌트, WorkerThread |
| gui/rules\_editor.py | 마스킹 규칙 동적 편집 화면 | RulesEditor (QWidget), RulesTableModel | ConfigManager |
| gui/file\_selector.py | 파일/폴더 선택 및 제외 Treeview 관리 | FileSelector (QWidget), FileSelectionModel, 동적 TreeView 루트 관리 | MainWindow |
| gui/preview\_window.py | 마스킹 미리보기 및 비교 인터페이스 | PreviewWindow (QDialog), FileComparisonWidget | MainWindow, MaskingLogic |

## **II. 데이터 흐름 및 컴포넌트 상호작용 (Data Flow and Component Interaction)**

### **2.1. 설정 데이터 흐름 (Configuration Flow)**

1. **초기화 (Start-up):** main.py는 ConfigManager를 초기화하고, ConfigManager는 디스크의 설정 파일(config.json )을 로드하여 **Top Module Name** 및 **추가 마스킹 규칙**을 내부 메모리(RuleModel)에 캐시합니다.  
   * 설정파일은 파일이 실행된 현재 경로에서 우선 찾으며 (.masking\_config/config.json) 해당 파일이 존재하지 않을 경우 빈 파일을 생성합니다.  
   * 설정파일은 특정 경로에서 불러올 수 있습니다. 이때 설정파일은 .masking\_config/config.json 에 저장이 됩니다. 즉, 불러온 원본은 변경하지 않습니다.  
1. **규칙 변경 (GUI → Config):**  
   * 사용자가 gui/rules\_editor.py 내의 QTableView를 통해 규칙을 수정/추가/삭제합니다.  
   * RulesTableModel은 변경 사항을 ConfigManager의 인스턴스로 전달하여 **메모리에서만 업데이트**합니다.  
   * ConfigManager는 내부 데이터를 업데이트하지만, **명시적으로 저장 버튼을 클릭할 때만 파일 I/O를 통해 설정 파일에 변경 사항을 반영**합니다.  
2. **로직 전달 (Config → Logic):**  
   * '마스킹 실행' 버튼 클릭 시, MainWindow는 WorkerThread를 시작하면서 ConfigManager로부터 **Top Module Name** 및 **최신 규칙 목록**을 인자로 전달받아 MaskingLogic에 주입합니다.

### **2.2. 마스킹 실행 흐름 (Execution Flow \- 비동기)**

대용량 파일 처리의 응답성 보장을 위해 PyQt의 QThread를 사용한 비동기 처리가 필수입니다.

1. **트리거 (GUI):** MainWindow.py에서 사용자가 **'Start Masking'** 버튼을 클릭합니다.  
2. **작업자 생성 (Worker Creation):** MainWindow는 WorkerThread 인스턴스를 생성하고, 마스킹 대상 파일 목록(선택된 파일만)과 규칙을 전달하여 WorkerThread.start()를 호출합니다.  
3. **작업 실행 (Execution):** WorkerThread 내의 run() 메서드에서 파일 목록을 순회하며 MaskingLogic.process\_file() 함수를 파일별로 호출합니다.  
4. **피드백 (Logic → GUI):**  
   * WorkerThread는 각 파일의 처리 진행 상태(예: 처리된 파일 수, 현재 파일 이름)를 \*\*pyqtSignal\*\*을 통해 메인 스레드로 **비동기적**으로 전송합니다.  
   * MainWindow는 이 Signal을 Slot으로 연결하여 **진행률 표시줄(Progress Bar)** 및 상태 메시지를 실시간으로 업데이트합니다.  
5. **완료:** 모든 파일 처리가 끝나면, WorkerThread는 **task\_finished Signal**을 발생시키고, MainWindow는 작업 완료를 알리고 요약 보고서를 표시합니다.

## **III. 핵심 기능 구현 상세 명세 (Detailed Implementation Specification)**

### **4.3.1. 입력 파일 및 폴더 (File/Folder Selection)**

파일 선택 및 제외 기능은 PyQt의 Model/View 아키텍처를 기반으로 구현하며, 사용자가 **계층 구조**로 파일을 확인하고 필요 없는 파일을 체크박스로 제외할 수 있도록 합니다.

| 기능 | 구현 방법 (PyQt) | 기술적 상세 |
| :---- | :---- | :---- |
| **계층 구조 표시** | QTreeView 위젯 사용 및 QFileSystemModel 상속/커스텀 | FileTreeView는 사용자가 선택한 폴더의 경로를 QFileSystemModel을 통해 계층적으로 표시해야 합니다. |
| **체크박스 구현 및 제외** | QFileSystemModel을 상속받은 FileSelectionModel 커스텀 클래스 구현 | 1\. FileSelectionModel.data() 메서드를 오버라이드하여 Qt.CheckStateRole 요청 시 체크 상태를 반환합니다. 2\. FileSelectionModel.setData() 메서드를 오버라이드하여 사용자의 클릭에 따라 상태를 변경하고, 이 상태를 \*\*내부 딕셔너리(self.\_checked\_states)\*\*에 저장합니다. |
| **계층적 선택 (Hierarchical Selection)** | 폴더 체크 시 하위 항목 자동 선택/해제 기능 | 1\. **폴더 체크 시**: 해당 폴더의 모든 하위 파일과 서브 디렉터리를 재귀적으로 체크 상태로 설정합니다. 2\. **폴더 체크 해제 시**: 하위 모든 항목을 체크 해제 상태로 설정합니다. 3\. **부분 선택 표시**: 폴더 내 일부 파일만 선택된 경우 폴더를 부분 체크 상태(Qt.PartiallyChecked)로 표시합니다. 4\. **상위 폴더 상태 업데이트**: 하위 항목 변경 시 상위 폴더들의 체크 상태를 자동으로 재계산합니다. |
| **기본 상태 및 필터링** | FileSelectionModel의 초기화 및 MainWindow의 데이터 추출 로직 | 모든 파일은 기본적으로 \*\*체크된 상태(Qt.Checked)\*\*로 설정되어야 합니다. MainWindow는 'Start Masking' 시 **체크된 파일 경로**만 필터링하여 WorkerThread에 전달합니다. |
| **동적 TreeView 업데이트** | 다중 파일/폴더 선택 시 TreeView 루트 동적 변경 | 1\. **새로운 파일 추가 시**: 기존 선택된 파일들과 새 파일들의 공통 상위 디렉터리를 계산하여 TreeView 루트를 재설정합니다. 2\. **다른 경로 파일 추가**: 서로 다른 상위 경로의 파일들이 선택되면 파일시스템 최상위 루트(`""`)로 TreeView를 변경하여 모든 파일을 표시합니다. 3\. **루트 변경 로직**: `current_root_indices` 리스트를 관리하여 기존 루트와 새로운 루트가 다를 경우 TreeView를 업데이트하고 모든 파일의 표시 상태를 새로고침합니다. 4\. **상태 동기화**: TreeView 루트 변경 시 모든 파일의 체크 상태를 유지하되, 새로 표시되는 영역의 미선택 파일들은 자동으로 체크 해제합니다. |

#### **4.3.1.1. 파일 선택기 동적 업데이트 로직 (gui/file_selector.py)**

파일 선택기는 사용자가 서로 다른 경로의 파일들을 연속적으로 추가할 때 TreeView를 동적으로 업데이트해야 합니다.

| 상황 | 구현 방법 | 기술적 상세 |
| :---- | :---- | :---- |
| **단일 디렉터리 파일 추가** | 공통 부모 디렉터리를 TreeView 루트로 설정 | 1\. **경로 분석**: 선택된 모든 파일의 `Path.parent`를 비교하여 동일 디렉터리 여부 확인 2\. **루트 설정**: `tree_view.setRootIndex(file_model.index(parent_dir))`로 부모 디렉터리를 루트로 설정 3\. **체크 상태 관리**: 선택된 파일만 체크하고 동일 디렉터리의 다른 파일들은 자동 체크 해제 |
| **다중 디렉터리 파일 추가** | 파일시스템 루트로 TreeView 확장 | 1\. **경로 충돌 감지**: 기존 선택 파일들과 새로운 파일들의 부모 디렉터리가 다를 경우 감지 2\. **루트 확장**: `tree_view.setRootIndex(file_model.index(""))` 호출하여 최상위 루트로 변경 3\. **전체 뷰 활성화**: 모든 드라이브와 디렉터리가 표시되도록 TreeView 확장 4\. **선택 상태 유지**: 기존 선택 파일들의 체크 상태는 유지하면서 새 파일들 추가 |
| **연속적인 파일 추가** | `current_root_indices` 기반 루트 변경 감지 | 1\. **루트 이력 관리**: `self.current_root_indices` 리스트에 기존 TreeView 루트들을 저장 2\. **변경 감지**: 새로운 파일 추가 시 계산된 최적 루트와 기존 루트 비교 3\. **점진적 확장**: 필요시 현재 루트에서 상위 디렉터리로 점진적으로 확장 4\. **루트 재설정**: `tree_view.setRootIndex()` 호출하여 새로운 루트로 업데이트 |
| **체크 상태 동기화** | 루트 변경 시 모든 파일 상태 재계산 | 1\. **상태 보존**: `file_model._checked_states` 딕셔너리에서 모든 선택 파일의 상태 보존 2\. **신규 영역 처리**: 새로 표시되는 디렉터리의 파일들은 기본적으로 체크 해제 상태로 설정 3\. **뷰 새로고침**: `file_model.dataChanged` 시그널 발생으로 TreeView 체크박스 상태 업데이트 4\. **선택 요약 갱신**: `_update_selection_summary()` 호출하여 선택된 파일 수 표시 업데이트 |
| **계층적 폴더 선택** | 폴더 클릭 시 하위 항목 자동 선택 처리 | 1\. **재귀적 선택**: 폴더 체크 시 `QDirIterator`를 사용하여 모든 하위 항목을 순회하며 체크 상태 설정 2\. **부분 선택 감지**: 하위 항목 중 일부만 선택된 경우 상위 폴더를 `Qt.PartiallyChecked` 상태로 표시 3\. **상태 전파**: 하위 항목 변경 시 상위 폴더들의 체크 상태를 재귀적으로 업데이트 4\. **성능 최적화**: 대용량 디렉터리 처리 시 배치 업데이트 및 시그널 억제로 응답성 보장 |

#### **4.3.1.2. 계층적 선택 구현 (Hierarchical Selection Implementation)**

폴더 체크 시 하위 항목들이 자동으로 선택되도록 하는 계층적 선택 기능을 구현합니다.

| 기능 | 구현 방법 | 기술적 상세 |
| :---- | :---- | :---- |
| **폴더 체크 시 하위 항목 선택** | FileSelectionModel.setData() 메서드에서 재귀적 처리 | 1\. **디렉터리 감지**: `QFileInfo.isDir()`로 선택된 항목이 폴더인지 확인 2\. **하위 항목 순회**: `QDirIterator(QDirIterator.Subdirectories)`를 사용하여 모든 하위 파일/폴더 탐색 3\. **배치 상태 업데이트**: 하위 항목들의 체크 상태를 일괄적으로 `_checked_states`에 반영 4\. **시그널 최적화**: 개별 항목마다 `dataChanged` 시그널 발생 대신 범위 시그널로 성능 향상 |
| **부분 선택 상태 표시** | Qt.PartiallyChecked 상태 관리 | 1\. **상태 계산**: 폴더의 하위 항목 중 일부만 체크된 경우 부분 선택으로 판단 2\. **시각적 표시**: TreeView에서 부분 체크된 폴더를 회색 체크박스로 표시 3\. **상태 구분**: `Qt.Checked`, `Qt.Unchecked`, `Qt.PartiallyChecked` 세 가지 상태 관리 4\. **실시간 업데이트**: 하위 항목 변경 시 상위 폴더 상태 즉시 재계산 |
| **상위 폴더 상태 자동 업데이트** | 하위 항목 변경 시 상위 경로 재계산 | 1\. **경로 추적**: 변경된 항목의 `Path.parent` 경로들을 상위로 순회 2\. **상태 집계**: 각 상위 폴더에 대해 하위 항목들의 체크 상태 집계 3\. **상태 결정**: 모두 체크(`Qt.Checked`), 모두 해제(`Qt.Unchecked`), 혼합(`Qt.PartiallyChecked`) 판단 4\. **연쇄 업데이트**: 상위 폴더 상태 변경이 더 상위 폴더에 미치는 영향까지 처리 |
| **대용량 디렉터리 최적화** | 성능 향상을 위한 배치 처리 | 1\. **시그널 억제**: 대량 업데이트 중 불필요한 UI 갱신 방지를 위해 `blockSignals(True)` 사용 2\. **지연 업데이트**: 모든 하위 항목 처리 완료 후 한 번에 UI 업데이트 3\. **백그라운드 처리**: 매우 큰 디렉터리의 경우 QThread를 사용한 백그라운드 처리 고려 4\. **진행률 표시**: 대용량 폴더 처리 시 사용자에게 진행 상황 표시 |

### **4.3.2. 안전한 출력 관리 (Safe Output Management)**

출력 관리는 사용자 선택 옵션을 최소화하고 안전성을 최우선으로 하는 고정 정책을 적용합니다.

| 정책 | 구현 방식 | 기술적 상세 |
| :---- | :---- | :---- |
| **원본 파일 절대 보호** | 모든 출력이 별도 디렉터리로 강제 | 사용자가 선택할 수 있는 옵션 없음. 시스템이 항상 별도 출력 경로 사용을 강제하여 원본 파일 변경 방지 |
| **구조 보존 항상 적용** | preserve\_structure=True 고정 | 사용자 선택 옵션 제거. 항상 원본 디렉터리 구조를 출력에 완전히 복제 |
| **기본 출력 디렉터리** | ./output\_masking 자동 생성 | 사용자가 출력 디렉터리를 지정하지 않으면 현재 경로에 output\_masking 폴더 자동 생성 |
| **충돌 처리만 사용자 확인** | 파일 존재 시에만 다이얼로그 표시 | 출력 파일이 이미 존재할 때만 덮어쓰기/건너뛰기 확인. 다른 모든 동작은 자동화 |

### **4.3.3. 마스킹 미리보기 시스템 (gui/preview\_window.py)**

실시간 마스킹 결과 미리보기를 위한 별도 창과 비교 뷰어를 구현합니다.

| 기능 | 구현 방법 (PyQt) | 기술적 상세 |
| :---- | :---- | :---- |
| **독립 미리보기 창** | QDialog 또는 QMainWindow를 상속받은 PreviewWindow 클래스 | 메인 창에서 'Preview' 버튼 클릭 시 새로운 독립 창 생성. 모달 또는 비모달 선택 가능하며, 창 크기 조절 및 위치 저장 지원 |
| **파일 선택 인터페이스** | QComboBox + QFileDialog 조합 | 1\. 메인 창에서 선택된 파일 목록을 QComboBox에 표시 2\. 'Browse' 버튼으로 추가 파일 선택 가능 3\. 선택된 파일 경로 표시 및 유효성 검증 |
| **좌우 분할 비교 뷰** | QSplitter + 2개의 QTextEdit 위젯 | 1\. QSplitter로 좌우 패널 분할 (비율 조절 가능) 2\. 좌측: 원본 파일 내용 (읽기 전용) 3\. 우측: 마스킹 적용 후 내용 (읽기 전용) |
| **라인 번호 표시** | 커스텀 LineNumberArea 위젯 구현 | 1\. QTextEdit의 paintEvent를 오버라이드하여 라인 번호 영역 추가 2\. 폰트 크기에 맞는 라인 번호 너비 자동 계산 3\. 스크롤과 연동된 라인 번호 업데이트 |
| **변경 라인 하이라이팅** | QTextCharFormat + QSyntaxHighlighter 활용 | 1\. 마스킹된 라인은 배경색 변경 (예: 연한 노란색) 2\. 변경된 텍스트는 굵은 글씨 또는 다른 색상으로 표시 3\. 실시간 하이라이팅 업데이트 |
| **동기화 스크롤** | QScrollBar 시그널 연결 | 1\. 좌우 QTextEdit의 수직 스크롤바를 서로 연결 2\. 한쪽 스크롤 시 다른 쪽도 동일 위치로 이동 3\. 마우스 휠 및 키보드 스크롤 모두 동기화 |
| **실시간 규칙 반영** | MainWindow와의 데이터 공유 | 1\. ConfigManager 인스턴스 공유로 최신 규칙 반영 2\. 'Preview Update' 버튼 클릭 시 MaskingLogic.get\_preview() 호출 3\. 규칙 변경 시 자동 알림 및 재적용 옵션 제공 |
| **변경사항 통계 표시** | QLabel을 통한 변경 요약 정보 표시 | 1\. 'Preview Update' 버튼 클릭 후 변경된 라인 수를 계산하여 표시 (예: "23 lines changed") 2\. 변경사항이 없을 경우 "No changes detected" 메시지 표시 3\. 에러 발생 시 "Preview failed: [error message]" 표시 4\. 통계 정보는 미리보기 창 상단에 눈에 띄게 배치 |
| **변경사항 네비게이션** | 이전/다음 버튼을 통한 변경 라인 빠른 이동 | 1\. "Previous Change" 및 "Next Change" 버튼 제공 2\. 버튼 클릭 시 변경된 다음/이전 라인으로 자동 스크롤 이동 3\. 현재 변경사항 위치 표시 (예: "Change 5 of 23") 4\. 마지막/첫 번째 변경사항에서 순환 이동 또는 비활성화 5\. 키보드 단축키 지원 (F3: Next, Shift+F3: Previous) 6\. 이동 시 해당 라인을 화면 중앙에 위치시키고 잠시 하이라이팅 강화 |

### **4.3.4. 동적 마스킹 규칙 관리 (gui/rules\_editor.py & config/config\_manager.py)**

규칙 관리 인터페이스는 사용자가 정규식 지식이 없더라도 쉽게 규칙을 추가하고 영구 보존할 수 있도록 설계합니다.

| 기능 | 구현 방법 (PyQt) | 기술적 상세 |
| :---- | :---- | :---- |
| **규칙 목록 표시** | QTableView 위젯 및 QAbstractTableModel을 상속받은 RulesTableModel 사용 | 규칙 데이터(단어, 치환 내용)를 테이블 형태로 표시하며, QTableView의 delegates를 사용하여 인라인 편집(In-line Editing)을 지원합니다. |
| **규칙 추가 ('Add')** | GUI 입력 필드(QLineEdit)의 내용을 ConfigManager로 전달 | 'Add' 버튼 클릭 시: 1\. RulesTableModel에 데이터를 추가하고 뷰를 업데이트합니다. 2\. 변경 사항은 **메모리에만 반영**되며, **'Save Configuration' 버튼 클릭 시에만 JSON/YAML 파일에 저장**됩니다. |
| **규칙 순서 변경 ('Move Up/Down')** | 선택된 규칙의 순서를 변경하는 버튼 제공 | 1\. QTableView에서 규칙 행을 선택한 상태에서 'Move Up(↑)' 또는 'Move Down(↓)' 버튼 클릭 2\. RulesTableModel 내부에서 선택된 행과 인접 행의 위치를 교환 3\. 모델의 beginMoveRows() 및 endMoveRows() 메서드를 사용하여 안전한 이동 처리 4\. 순서 변경 후 ConfigManager의 규칙 리스트도 동일하게 업데이트 5\. JSON 저장 시 변경된 순서가 그대로 유지됨 6\. 첫 번째 규칙에서 'Move Up' 또는 마지막 규칙에서 'Move Down' 버튼은 비활성화 |
| **설정 저장 ('Save Configuration')** | GUI의 Save 버튼 및 메뉴를 통한 명시적 저장 | 1\. Rules Editor 및 File 메뉴에 'Save Configuration' 버튼/메뉴 제공 2\. 클릭 시 ConfigManager.save\_config()를 호출하여 현재 메모리의 모든 설정을 파일에 저장 3\. 저장 완료 시 사용자에게 확인 메시지 표시 |
| **설정 불러오기 ('Load Configuration')** | 외부 설정 파일 로드 기능 | 1\. Rules Editor 및 File 메뉴에 'Load Configuration' 버튼/메뉴 제공 2\. 파일 다이얼로그를 통해 JSON/YAML 설정 파일 선택 3\. 선택된 파일을 읽어서 .masking\_config/config.json에 저장 (원본 파일은 변경하지 않음) 4\. 로드된 설정을 GUI에 즉시 반영 |
| **Top Module Name 설정** | MainWindow 또는 RulesEditor 내에 전용 QLineEdit 위젯 사용 | 이 값은 ConfigManager가 직접 관리하며, 규칙과 함께 설정 파일에 저장됩니다. 이 필드는 마스킹 실행 시 필수(Not Null)로 검증되어야 합니다. |
| **Hierarchy Delimiter 선택** | QComboBox 또는 QRadioButton을 통한 선택 인터페이스 | 1\. 사용자가 `.` (dot) 또는 `/` (slash) delimiter를 선택할 수 있는 GUI 제공 2\. 선택된 delimiter는 ConfigManager에 저장되어 마스킹 로직에서 사용 3\. 기본값은 `.` (dot)으로 설정 4\. Preview 창에서도 선택된 delimiter가 즉시 반영되어야 함 |
| **Flattening 마스킹 옵션** | QCheckBox를 통한 선택적 활성화 | 1\. "Mask Flattening Paths" 체크박스를 SoC Hierarchy Configuration 섹션에 추가 2\. 체크 시 Top Module과 첫 delimiter 사이의 추가 문자를 `<FLATTENING>`으로 마스킹 3\. 예시: `tb_dut_a_b_c.d.e` → `tb_dut<FLATTENING>.*.e` 4\. 기본값은 비활성화(False) 5\. 설정은 ConfigManager에 저장되어 마스킹 로직과 Preview에 반영 |

### **4.3.5. SoC Hierarchy Path 마스킹 로직 (logic/masking\_logic.py)**

마스킹 로직은 경로의 **Top 및 Leaf 요소를 보존**하고 **중간 요소의 개수를 유지**하는 커스텀 알고리즘을 구현합니다.

| 기능 | 구현 함수 | 기술적 상세 및 알고리즘 |
| :---- | :---- | :---- |
| **경로 탐지 및 마스킹** | mask\_hierarchy\_path(line, top\_module\_name, delimiter='.', mask\_flattening=False) | 1\. **정규식 탐지:** 입력된 top\_module\_name과 delimiter를 사용하여 로그 라인 내에서 계층 경로를 탐지합니다. 2\. **Flattening 검사:** mask\_flattening이 True일 경우, Top Module과 첫 delimiter 사이에 추가 문자가 있는지 확인합니다. (예: `tb_dut_a_b_c.d.e`에서 `_a_b_c` 부분) 3\. **분할:** 탐지된 경로 문자열을 사용자 선택 구분자(`.` 또는 `/`)를 기준으로 **리스트**로 분할합니다. 각 구분자 사이의 요소는 모듈명+인덱스(예: `port[0]`) 또는 신호명+특수문자(예: `data[7:0]`)를 포함할 수 있습니다. 4\. **요소 분리:** 첫 번째 요소(Top Module + Flattening 부분)와 마지막 요소(Leaf Signal + 비트범위/인덱스)를 추출하고, 중간 모듈 요소들을 식별합니다. 5\. **마스킹 처리:** Flattening 부분이 있으면 `<FLATTENING>`으로 대체하고, 중간 모듈 요소 개수(N)만큼 `*`를 생성합니다. 6\. **재결합:** Top Module + Flattening 마스킹, 마스킹된 중간 요소들, Leaf Signal을 **동일한 delimiter로 재결합**합니다. 7\. **치환:** 원본 로그 라인에서 탐지된 경로를 최종 마스킹 경로로 대체합니다. |
| **일반 규칙 적용** | apply\_regex\_rules(line, rules) | ConfigManager에서 로드된 **추가 마스킹 규칙** 목록(단어/Regex 및 치환 내용)을 순회하며, 로그 라인에 대해 re.sub() 함수를 호출하여 치환을 수행합니다. **규칙은 JSON에 정의된 순서대로 순차적으로 적용**되며, 이전 규칙의 결과에 다음 규칙이 적용됩니다. 이때, **Hierarchy Path 마스킹이 일반 규칙보다 먼저 실행**되어야 충돌을 방지할 수 있습니다. |
| **계층 경로 구분 처리** | distinguish\_module\_vs\_signal\_elements() | 1\. **모듈 인덱스 마스킹**: Generate 문으로 생성된 모듈의 인덱스(`port[0]`, `memory[1]`)는 해당 모듈과 함께 마스킹 대상이 됩니다. 2\. **신호 특수문자 보존**: 최종 신호명(Leaf)의 비트 범위(`[31:0]`), 배열 인덱스(`[15]`) 등은 보존됩니다. 3\. **구분 기준**: 마지막 delimiter 이후의 요소는 신호명으로 취급하여 보존하고, 그 이전 요소들은 모듈 경로로 취급하여 마스킹합니다. 4\. **정규식 패턴**: `top_module(\.|\/)([^\/\.]+)(\.|\/).*`와 같은 패턴으로 delimiter를 기준으로 분할하되, 각 구분자 사이의 모든 문자(대괄호 포함)를 하나의 요소로 취급합니다. |

### **4.3.6. 출력 파일 계층 구조 보존 및 안전한 저장 (logic/file\_structure\_manager.py)**

원본 파일 보호 및 계층 구조 보존을 위한 안전한 출력 관리 기능을 담당합니다.

| 기능 | 구현 방식 | 기술적 상세 |
| :---- | :---- | :---- |
| **출력 디렉터리 결정** | determine\_output\_directory(user\_specified: str = None) -> str | 1\. 사용자 지정 경로가 있으면 해당 경로 사용 2\. 미지정 시 현재 경로에 'output\_masking' 폴더 생성 3\. 디렉터리 존재 여부 확인 및 자동 생성 |
| **파일 충돌 검사** | check\_file\_conflicts(file\_mappings: Dict[str, str]) -> List[str] | 출력 경로에 기존 파일이 존재하는지 미리 검사하여 충돌 목록을 반환합니다. GUI에서 사용자 확인 다이얼로그 표시를 위해 사용됩니다. |
| **공통 루트 경로 감지** | calculate\_common\_root(file\_paths: List[str]) -> str | 입력된 파일 경로들의 공통 상위 디렉터리를 자동으로 계산합니다. pathlib.Path.parents를 활용하여 모든 파일이 공유하는 가장 깊은 디렉터리를 찾습니다. |
| **상대 경로 계산** | get\_relative\_path(file\_path: str, root\_path: str) -> str | 각 파일의 공통 루트를 기준으로 한 상대 경로를 계산합니다. 이 상대 경로가 출력 디렉터리 구조의 기준이 됩니다. |
| **출력 경로 생성** | generate\_output\_path(input\_file: str, output\_dir: str) -> str | 1\. 항상 계층 구조를 보존합니다(preserve\_structure=True 고정) 2\. 출력 경로 = output\_dir + 상대\_경로 형태로 생성 3\. 필요시 중간 디렉터리들을 재귀적으로 생성(mkdir -p) |
| **안전한 파일 쓰기** | safe\_write\_file(content: str, output\_path: str, overwrite: bool) -> bool | 1\. 원본 파일 변경 방지를 위한 안전장치 2\. overwrite 플래그에 따른 파일 덮어쓰기 처리 3\. 임시 파일 사용 후 원자적 이동(atomic move) |


### **4.3.7. 비동기 파일 처리 (logic/worker\_thread.py)**

대용량 로그 파일 처리를 위한 비동기 I/O 및 안전한 출력 관리를 담당합니다.

| 기능 | 구현 방식 | 기술적 상세 |
| :---- | :---- | :---- |
| **출력 디렉터리 관리** | 시작 시 출력 경로 결정 및 충돌 검사 | 1\. FileStructureManager.determine\_output\_directory()를 호출하여 출력 경로 결정 2\. 파일 충돌 검사 후 GUI로 결과 전달 3\. 사용자 확인 후 처리 진행 |
| **백그라운드 처리** | WorkerThread 클래스 내의 run() 메서드에 파일 처리 로직 구현 | WorkerThread의 run() 메서드 내에서 파일 목록을 순회하며 MaskingLogic.process\_file() 함수를 호출합니다. **원본 파일 보호를 위해 항상 별도 출력 경로 사용**합니다. |
| **파일 인코딩 검증** | UTF-8 호환성 사전 검증을 통한 파일 필터링 | 1\. **100바이트 UTF-8 테스트**: 파일 처리 전 첫 100바이트를 UTF-8로 디코딩 시도하여 텍스트 파일 여부 확인 2\. **바이너리 파일 자동 제외**: tar.gz, 실행 파일 등 바이너리 형식은 처리 대상에서 자동 제외 3\. **검증 실패 시 처리**: UTF-8 디코딩 실패 파일은 처리 목록에서 제거하고 사용자에게 알림 4\. **지원 파일 형식**: 텍스트 기반 로그 파일만 처리 대상으로 제한 |
| **인코딩 오류 내성 처리** | errors='replace' 파라미터를 사용한 안전한 파일 읽기 | 1\. **오류 내성 읽기**: 파일 읽기 시 `encoding='utf-8', errors='replace'` 사용하여 인코딩 오류 발생 시 '�' 문자로 대체 2\. **경고 시스템**: 인코딩 문제가 발견된 라인과 위치를 추적하여 사용자에게 경고 표시 3\. **처리 지속**: 일부 라인에서 인코딩 오류가 발생해도 전체 파일 처리는 계속 진행 4\. **결과 보고**: 처리 완료 후 인코딩 경고 건수를 요약 보고서에 포함 |
| **안전한 파일 I/O** | 스트림(Stream) 기반 처리 + 원자적 쓰기 | 1\. 파일을 라인별로 읽어 처리 (메모리 효율성) 2\. 마스킹된 내용은 **임시 파일**에 먼저 작성 3\. 처리 완료 후 **안전한 원자적 이동**으로 최종 출력 경로에 배치 4\. **원본 파일은 절대 변경되지 않도록 보장** |
| **진행률 보고** | pyqtSignal 사용 | WorkerThread 클래스 내부에 progress\_signal \= pyqtSignal(int, str) 등을 정의하고, 파일 하나를 처리할 때마다 이 시그널을 emit하여 메인 스레드의 Progress Bar를 업데이트합니다. |

