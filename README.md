# WMM · 사주 궁합 머신

양력 생일 → 일주 → 로컬 MariaDB 조회 연결은 [데이터 파이프라인 안내](docs/DATA_PIPELINE.md), RTX A6000 서버에서 문장을 만드는 방법은 [서버 실행 안내](docs/SERVER_GENERATION.md)를 참고하세요. 전시용 관계 규칙과 80~98점 표시 점수를 적용했습니다. 1,830개 생성 입력은 준비되어 있고, 모델 문장 생성·검수·DB 등록은 아직 수행하지 않았습니다. 기본 실행은 기존 샘플입니다.

Windows용 Python 클라이언트 앱입니다. 전시 PC에는 dist/WMM.exe 한 파일을 복사해 실행합니다. 캐릭터 GIF와 프레임 PNG는 실행 파일에 포함됩니다.

## 개발 및 빌드

Windows에서 Python 3.12와 Tkinter가 설치된 환경을 기준으로 합니다. 저장소 폴더에서 PowerShell로 실행합니다.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements-build.txt
.\.venv\Scripts\python app.py
```

app.py의 Result가 결과 데이터이고, ResultScreen.start(result)가 해당 결과의 분석 연출을 시작합니다. 기본값 SAMPLE은 예시 일주와 점수입니다. assets/sage.gif와 assets/frame.png를 교체하면 다음 실행부터 새 이미지가 표시됩니다. 실행 파일에 변경 사항을 반영하려면 다시 빌드합니다.

```powershell
.\.venv\Scripts\python -m PyInstaller --noconfirm --onefile --windowed --name WMM --add-data "assets;assets" app.py
```
