# RTX A6000 서버에서 문장 생성

> 이전 DB 기반 제작 방식의 기록입니다. 현재 전시 앱의 실행과 연결 방법은 [README](../README.md)를 참고하세요.

## 범위와 확인 상태

사용자가 제공한 서버는 Ubuntu 20.04 / NVIDIA driver 550.90.07 / nvidia-smi CUDA 12.4 / RTX A6000 4장이다. 서버에 원격 접속하거나 아래 환경을 설치·실행하지는 않았다.
RTX A6000의 제품 사양은 48GB VRAM이다. 4B 모델의 BF16 가중치는 약 8GB이고 실행 중 추가 메모리가 필요하므로, 여유 메모리가 있는 한 장부터 사용한다. 현재 생성기는 양자화 없이 한 장에서 실행한다.
`nvidia-smi`의 CUDA 표시는 드라이버가 지원하는 CUDA 버전이며, 시스템에 설치된 Toolkit이나 Python의 PyTorch 런타임 버전과 같다는 뜻은 아니다. 아래는 기존 드라이버에 맞춰 PyTorch cu124 휠을 설치하는 시작 구성이다. 시스템 CUDA나 드라이버를 변경하지 않는다.

## 1. 파일 옮기기

현재 수정된 작업 폴더의 다음 파일을 서버의 새 작업 폴더로 복사한다. 커밋/푸시하지 않은 변경이므로 기존 원격 저장소를 clone하는 것만으로는 이 파일들이 반영되지 않는다.

- `generate_messages.py`, `compatibility.py`, `day_pillar.py`, `message_policy.py`
- `requirements-generation.txt`
- `data/pairs.day-pillar-show-v1.jsonl`
- 이 안내 문서

`dist/WMM-generation-kit.zip`에도 위 파일과 검수·등록 관련 코드/문서가 포함되어 있다. 서버의 새 폴더에 풀어서 사용할 수 있다. 모델 가중치와 개인정보, DB 비밀번호는 포함되어 있지 않다.

## 2. 독립 Python 환경

서버에 Conda가 있는 경우 아래 명령을 서버 작업 폴더에서 실행한다. Conda가 없다면 Python 3.11로 만든 별도 venv에서 pip 단계부터 실행할 수 있다. Ubuntu 20.04의 기본 Python을 교체할 필요는 없다.

```bash
conda create -n wmm-generation python=3.11 -y
conda activate wmm-generation
python -m pip install torch==2.6.0 --index-url https://download.pytorch.org/whl/cu124
python -m pip install -r requirements-generation.txt
python -m pip check
mkdir -p runs
python -m pip freeze > runs/environment.txt
```

GPU 상태를 확인하고, 사용 가능한 카드 한 장을 선택한다. 아래 0은 사용하려는 물리 GPU 번호로 바꿀 수 있다. 이미 다른 연구 작업이 사용 중인 카드를 종료하거나 점유하지 않는다.

```bash
nvidia-smi
export CUDA_VISIBLE_DEVICES=0
python -c "import torch; print('torch:', torch.__version__); print('runtime:', torch.version.cuda); print('cuda:', torch.cuda.is_available()); print('gpu:', torch.cuda.get_device_name(0)); print('bf16:', torch.cuda.is_bf16_supported())"
```

기대: torch 2.6.0+cu124, runtime 12.4, cuda True, gpu RTX A6000, bf16 True. 설치 구성만 제시한 것이며 실제 서버의 출력은 확인해야 한다. 기본 생성 모델은 `tellang/yeji-4b-instruct-v9`다. 모델 다운로드를 위한 인터넷과 캐시 저장 공간도 필요하다.

## 3. 모델 없이 입력 검사

```bash
python generate_messages.py data/pairs.day-pillar-show-v1.jsonl runs/check-unused.jsonl --validate-only --limit 30
```

30개 표본과 관계 분류 9개가 출력되어야 한다. 이 모드에서는 모델을 다운로드하지 않고 출력 파일도 만들지 않는다. 입력 파일의 점수·관계 분류가 현재 규칙과 일치하는지 확인한다.

## 4. 30개 표본 생성

```bash
python generate_messages.py data/pairs.day-pillar-show-v1.jsonl runs/sample.jsonl --limit 30
```

- main을 실제 모델 커밋 SHA로 한 번 해석하고 그 SHA로 tokenizer/model을 모두 읽는다. 기록마다 model_revision에 저장한다.
- 9가지 관계 분류에서 골고루 표본을 선택한다.
- 한 조합당 최대 3회 생성한다. 길이·어조·형식 검사 또는 같은 실행 내 완전 중복이 있으면 재시도한다.
- 각 시도의 seed와 raw_output을 attempts에 남긴다. 최종 후보가 검사에 실패해도 삭제하거나 그럴듯한 대체 문장을 넣지 않고 validation_issues를 남긴다.
- 자동 검사에 통과해도 approved는 항상 false다. 사람이 읽고 승인해야 한다.
- 기존 출력 파일은 덮어쓰지 않는다. 다시 실행하려면 다른 출력 이름을 사용한다. 현재 자동 재개 기능은 없다.

## 5. 같은 모델 버전으로 전체 생성

표본 문장이 원하는 분위기인지 확인한 다음 실행한다. MODEL_REVISION은 위 표본의 실제 SHA를 자동으로 읽는다.

```bash
MODEL_REVISION=$(python -c "import json; print(json.loads(open('runs/sample.jsonl', encoding='utf-8').readline())['model_revision'])")
python generate_messages.py data/pairs.day-pillar-show-v1.jsonl runs/all-candidates.jsonl --revision "$MODEL_REVISION" --limit 1830
```

기본 seed는 42다. 후보를 더 만들려면 예를 들어 `--seed 10042`와 새로운 출력 파일을 사용한다. 원래 JSONL을 보존하고 최종 승인용 파일을 따로 편집한다. 생성 속도는 실제 서버에서 측정해야 하며 소요 시간을 보장하지 않는다. 네 GPU에 대한 분산 실행은 현재 구현하지 않았다.

## 6. 검수 후 전시 PC로 이동

사람이 1,830개를 읽으며 다음을 확인한다.

- 누구에게나 따뜻한 말인지, 단점 지적이나 불길한 예측이 없는지.
- 친구나 동료가 읽어도 어색하지 않은지, 연애·결혼을 강요하지 않는지.
- 문장이 자연스럽고 비슷한 표현이 과도하게 반복되지 않는지.
- 점수와 무관하게 모든 조합이 긍정적인 경험으로 마무리되는지.

`runs/approved.jsonl`을 별도로 만들고 선택한 각 행의 message를 확정한 후 approved를 true로 바꾼다. 원문·attempts·metadata는 삭제하지 않는다. score/raw_score/stem_relation/branch_relation/rule_version은 수정하지 않는다. 최종 파일은 조합당 한 행, 총 1,830행이어야 한다.
이 파일을 전시 PC로 복사해 [데이터 파이프라인 안내](DATA_PIPELINE.md)의 MariaDB 준비/등록 순서를 따른다. 입력 개인정보를 연구실 서버에 전달할 필요가 없다.

## 출처와 검증 한계

- NVIDIA A6000 48GB 사양: https://www.nvidia.com/en-us/products/workstations/rtx-a6000/
- PyTorch 2.6.0 cu124 공식 설치 명령: https://pytorch.org/get-started/previous-versions/#v260
- NVIDIA CUDA 호환성: https://docs.nvidia.com/deploy/cuda-compatibility/latest/minor-version-compatibility.html
- Qwen3 Transformers 지원 안내: https://huggingface.co/Qwen/Qwen3-4B
- YEJI 모델 카드: https://huggingface.co/tellang/yeji-4b-instruct-v9

서버 실제 환경, 모델 출력 품질, 추론 시간은 미검증이다. 로컬에서 검증한 범위는 규칙 계산·입력 파일·문장 검사·재시도 로직이다.
