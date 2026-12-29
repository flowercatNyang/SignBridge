# SignBridge

[English](README.md) · **한국어**

SignBridge는 한국수어(KSL)로 스마트폰에 요청을 입력하고, 앱이 해석한 내용을 확인한 뒤 원하는 기능을 실행하는 Android 앱입니다. **SignBridge는 13개 수어 단어를 개별 인식합니다.** 여러 단어를 차례로 입력해 요청을 만들 수 있습니다. 자유롭게 이어지는 수어 문장 전체를 인식하는 기능은 아직 지원하지 않습니다.

앱은 MediaPipe로 손과 상체의 관절을 추적합니다. 기기 안에서 ONNX 모델이 30프레임의 관절 위치, 속도, 가속도와 손 검출 여부를 분석해 단어를 예측합니다. 앱이 인식한 단어를 PC의 Python 서버로 보내면 서버는 미리 정의된 조합에 따라 질문하거나 NVIDIA의 언어 모델을 사용해 요청을 해석합니다. 사용자가 승인하면 휴대폰에서 알람 설정, 문자 초안 작성, 미디어 볼륨 조절, 전화 걸기, 길 찾기, 주변 병원 검색 등을 진행합니다.

## 모델 평가 결과

학습과 검증에서 제외한 수어자 1명의 영상 65개 중 **45개에서 모델의 첫 번째 예측이 정답과 일치했습니다(69.23%)**. 팀원 5명 중 3명의 영상은 학습에, 1명의 영상은 검증에, 나머지 1명의 영상은 테스트에 사용했습니다. 테스트 영상은 13개 단어별로 5개씩입니다.

| 평가 대상 | Top-1 정확도 | Top-3 정확도 | Top-5 정확도 | Macro F1 |
| --- | ---: | ---: | ---: | ---: |
| 수어자 1명 · 13단어 · 65개 영상 | **69.23%** | 89.23% | 93.85% | 0.666 |

Top-k 정확도는 모델이 높은 점수를 준 상위 k개 후보에 정답이 포함된 비율입니다. Macro F1은 단어별 F1 점수를 동일한 비중으로 평균한 값입니다. 이 결과는 한 사람이 단어를 하나씩 표현한 녹화 영상으로 측정했습니다. 실시간 카메라 인식률과 스마트폰 작업 완료율은 별도 평가가 필요합니다.

[평가 결과](reports/evaluation.json) · [데이터 분할 기록](reports/split_summary.json) · [학습 기록](reports/training_history.json)

## 파이프라인

![카메라로 수어를 입력하고 단어를 조합한 뒤 서버의 제안을 확인해 Android 기능을 실행하는 과정](results/pipeline.png)

1. **단어 인식** — 휴대폰이 양손과 상체의 관절을 추적하면 모델이 30프레임을 분석해 13개 단어의 점수를 계산합니다. 앱은 신뢰도 85% 이상인 예측을 한 번 받아들입니다. 이후 양손이 0.8초 이상 감지되지 않으면 다음 단어를 입력할 수 있습니다.
2. **요청 구성** — 예를 들어 **엄마 → 나 → 아프다**를 차례로 입력하고 **그렇다**로 확정하면 앱이 입력한 단어와 대화 이력을 서버로 보냅니다.
3. **제안 확인과 실행** — 서버가 “엄마에게 내가 아프다고 알릴까요?”라고 물으면 사용자는 내용을 추가하거나 제안을 거절할 수 있습니다. 문자 작성을 승인하면 Android 문자 앱에서 초안을 확인하고 전송할 수 있습니다.

## 모델 설정

| 구성 요소 | 설정 |
| --- | --- |
| 입력 | 30프레임 × 프레임당 452개 특징 |
| 프레임별 특징 | 관절 특징 150개, 1차 차분(속도) 150개, 2차 차분(가속도) 150개, 양손 검출 여부 2개 |
| 시간축 합성곱 | 깊이별 분리 합성곱(Depthwise Separable Conv1D) 블록 3개, 채널 452 → 64 → 128 → 64, 커널 크기 3, 그룹 정규화와 ReLU |
| 순환 인코더 | GRU 2개 층, 층당 은닉 유닛 64개, 층 사이 드롭아웃 0.5 |
| 단어 분류 | 30프레임의 중요도를 학습하는 어텐션 풀링, 드롭아웃 0.5, 출력 13개의 선형층 |
| 학습 설정 | AdamW 옵티마이저, 배치 크기 32, 난수 시드 42 |

| 단계 | 학습 방법 | 에포크 | 학습률 |
| --- | --- | ---: | ---: |
| 0 · 마스킹 복원 | 각 프레임을 30% 확률로 가리고, 가린 프레임의 관절·속도·가속도 특징 450개를 복원할 때 발생하는 평균제곱오차를 최소화합니다. | 20 | 0.001 |
| 1 · 전문가 데이터 사전학습 | 전문가 자료를 사용해 인코더와 단어 분류기를 교차 엔트로피 손실로 학습합니다. | 40 | 0.001 |
| 2 · 분류기 적응 | 인코더를 고정하고 전문가와 팀원 자료를 균등하게 섞어 단어 분류기를 학습합니다. | 15 | 0.0005 |
| 3 · 전체 미세조정 | 모델 전체를 학습합니다. 수어자 ID가 있는 자료에는 보조 수어자 분류기와 그래디언트 반전을 적용합니다. 보조 손실의 가중치는 0.1입니다. | 30 | 0.0001 |

2단계와 3단계에서는 배치마다 전문가 자료 16개와 팀원 자료 16개를 사용합니다. 두 집단의 검증 정확도를 평균해 가장 높은 체크포인트를 선택하고, 동점일 때는 평균 검증 손실이 더 낮은 쪽을 선택합니다.

[모델 구현](modules/models.py) · [학습 노트북](notebooks/Model_Training.ipynb) · [ONNX 검증 보고서](apps/mobile/assets/models/sign_language.json)

## 내 PC에서 서버를 열고 앱 사용하기

각 사용자가 자신의 PC에서 비서 서버를 실행하고, 앱에서 해당 PC의 주소와 연결 토큰을 설정합니다. 아래 설명은 Windows PowerShell과 Wi-Fi에 연결된 Android 휴대폰을 기준으로 합니다. PC는 유선 LAN을 사용해도 됩니다. 두 기기가 같은 네트워크에서 서로 통신할 수 있어야 합니다.

### 1. 개발 환경 준비

| 용도 | 준비할 환경 |
| --- | --- |
| 비서 서버 | Python 3.10 이상 |
| 앱 빌드 | Flutter 2.8.0에 포함된 Dart 2.15, JDK 11, Android SDK Platform 33 |
| 기기 연결 | Android SDK Platform-Tools |
| 앱 설치 | Android 7.0(API 24) 이상 |

Flutter SDK의 `bin` 폴더를 환경 변수 `PATH`에 추가합니다. Android Studio의 SDK Manager에서 Android SDK Platform 33과 Platform-Tools를 설치합니다. 다음 명령으로 Python과 Flutter 버전, Flutter가 사용하는 Java 경로를 확인합니다.

~~~powershell
python --version
flutter --version
flutter doctor -v
~~~

서버는 Python 표준 라이브러리로 실행됩니다. [requirements.txt](requirements.txt)의 패키지는 모델을 학습하거나 평가할 때 설치합니다.

### 2. PC에서 LLM 서버 실행

아래는 수동 설정 방법입니다. Windows에서는 [start_server.bat](start_server.bat)을 실행해도 됩니다. 최초 실행 시 설정 파일이 없으면 연결 토큰을 자동으로 생성합니다. 기존 설정은 유지합니다. 서버만 배포하려면 저장소 루트에서 `python scripts/package_backend.py`를 실행해 `dist/SignBridge-Backend.zip`을 만듭니다.

저장소 최상위 폴더에서 PowerShell을 열고 다음 명령을 실행합니다. 첫 줄은 설정 파일이 없을 때만 예제 파일을 복사합니다. 두 번째 줄에 출력되는 문자열은 휴대폰과 서버를 연결할 때 사용할 토큰입니다.

~~~powershell
if (!(Test-Path backend/.env)) { Copy-Item backend/.env.example backend/.env }
python -c "import secrets; print(secrets.token_urlsafe(32))"
notepad backend/.env
~~~

메모장에서 아래 항목을 찾아 수정합니다. 꺾쇠를 포함한 자리표시자 전체를 실제 값으로 바꾸고 각 항목은 한 줄씩 작성합니다. 모델 이름과 API 주소는 예제의 기본값을 사용합니다.

~~~dotenv
LLM_MODE=nvidia
NVIDIA_API_KEY=<본인이 발급받은 NVIDIA API 키>
HOST=0.0.0.0
PORT=8000
ASSISTANT_ACCESS_TOKEN=<방금 생성한 연결 토큰>
~~~

**NVIDIA API 키는 PC의 `backend/.env`에만 입력합니다.** 앱에는 별도로 생성한 연결 토큰을 입력합니다. 키와 토큰은 Git에 커밋하지 마세요. 키를 발급받기 전에 연결부터 시험하려면 `LLM_MODE=mock`으로 설정합니다.

파일을 저장한 뒤 같은 창에서 다음 명령을 실행합니다.

~~~powershell
ipconfig
python -m backend.server
~~~

서버 창을 열어 둔 상태에서 두 기기의 연결을 확인합니다.

1. PC 브라우저에서 `http://127.0.0.1:8000/health`를 엽니다.
2. `ipconfig` 결과에서 사용 중인 이더넷 또는 Wi-Fi 어댑터의 IPv4 주소를 찾습니다. 예를 들어 PC 주소가 `192.168.0.10`이면 휴대폰 브라우저에서 `http://192.168.0.10:8000/health`를 엽니다.
3. 휴대폰에서도 `status`가 `ok`로 표시되면 다음 단계로 넘어갑니다. PC에서만 접속된다면 두 기기가 같은 네트워크에 있는지, Windows 방화벽이 개인 네트워크에서 서버 연결을 허용하는지 확인합니다.

`.env`를 수정한 뒤에는 서버를 다시 시작합니다.

### 3. 앱에서 서버 연결하기

앱이 아직 없다면 4단계에서 먼저 빌드하고 설치합니다. 구버전 APK는 주소와 토큰을 바꿀 수 없으므로 새로 빌드한 버전이 필요합니다.

1. **설정 → 서버 연결 설정**을 엽니다. 비서 화면의 **LLM 서버 연결**을 눌러도 됩니다.
2. 서버 주소(예: `http://192.168.0.10:8000`)와 PC의 `ASSISTANT_ACCESS_TOKEN` 값을 입력합니다. 주소 끝에 `/health`는 붙이지 않습니다.
3. **연결 확인 및 저장**을 누르면 `/v1/connection`에서 토큰을 검증합니다. 이 과정에서는 NVIDIA를 호출하지 않습니다. Android에서는 토큰을 암호화해 저장하며, 웹에서는 현재 세션 동안만 유지합니다. 주소나 토큰이 바뀌면 앱에서 다시 저장합니다.

에뮬레이터는 `http://10.0.2.2:8000`을 사용합니다. USB 디버깅으로 연결했다면 PC에서 `adb reverse tcp:8000 tcp:8000`을 실행하고 `http://127.0.0.1:8000`을 입력합니다. HTTP는 통신을 암호화하지 않으므로 신뢰하는 사설망이나 USB에서만 사용하고 외부 서버에는 HTTPS를 사용하세요.

### 4. APK 빌드 및 설치

두 번째 PowerShell 창을 저장소 최상위 폴더에서 엽니다. 아래 JDK 경로를 자신의 PC에 설치된 JDK 11 폴더로 바꿔 실행합니다.

~~~powershell
cd apps/mobile
$env:JAVA_HOME = 'C:\Java\jdk-11'
$env:PUB_HOSTED_URL = 'https://pub.dev'
flutter pub get
flutter build apk --debug
~~~

빌드가 끝나면 저장소의 `apps/mobile/build/app/outputs/flutter-apk/app-debug.apk`를 휴대폰으로 옮겨 설치합니다. USB 디버깅을 사용 중이라면 같은 창에서 다음 명령으로 설치할 수도 있습니다.

~~~powershell
adb devices
adb install -r build/app/outputs/flutter-apk/app-debug.apk
~~~

Gradle 6.7 Wrapper를 저장소에 포함했습니다. JDK를 지정하려면 앱 폴더에서 [빌드 스크립트](apps/mobile/tools/build-android.ps1)를 `./tools/build-android.ps1 -JdkHome $env:JAVA_HOME`으로 실행합니다.

Android 앱 ID는 `com.signbridge.assistant`입니다. 이전 `com.example.testsign` 앱과 별도로 설치되며 로컬 설정은 이전되지 않습니다. 정식 배포 시 [서명 설정 예시](apps/mobile/android/key.properties.example)를 `android/key.properties`로 복사하고 팀에서 관리하는 키 저장소 정보를 입력한 뒤 `flutter build apk --release`를 실행합니다. 키와 설정 파일은 공유 저장소에 올리지 마세요.

### 5. 연결과 수어 입력 확인

앱에서 비서를 열고 알람 예시를 제출해 해석 결과를 확인합니다. `/health` 응답은 서버에 접속할 수 있다는 뜻입니다. NVIDIA API 키와 모델이 작동하는지는 실제로 언어 모델을 호출하는 요청으로 확인합니다. 인증 오류가 발생하면 앱과 실행 중인 서버의 연결 토큰이 일치하는지 확인합니다.

카메라 권한을 허용하고 단어를 차례로 입력한 뒤 **그렇다** 수어로 요청을 보냅니다. 앱이 제안한 내용을 확인하고 손을 내렸다가 다시 **그렇다**를 하면 승인합니다. **틀리다**는 제안을 거절할 때 사용합니다. 예를 들어 **엄마**를 입력하면 전화 걸기를 제안하고, 거절하면 문자 작성으로 이어갈 수 있습니다. 문자는 초안을 확인한 뒤 전송합니다.

회사까지 길을 안내받으려면 목적지를 미리 등록합니다. 기능에 따라 연락처나 위치 권한을 허용해야 합니다.

PC에서 화면을 미리 보려면 `apps/mobile`에서 `flutter run -d chrome --web-port 5300`을 실행한 뒤 설정에서 `http://127.0.0.1:8000`과 연결 토큰을 입력합니다. 스마트폰 제어 기능은 Android 기기에서 확인합니다.

## 모델과 학습 데이터

저장소에는 [배포 설정](apps/mobile/assets/models/sign_model.json), ONNX 모델, 라벨 순서, 단어 사전과 MediaPipe 파일이 들어 있습니다. **앱만 빌드할 때는 학습 데이터를 준비하거나 모델을 다시 변환할 필요가 없습니다.**

모델을 학습하려면 Python 가상환경을 만들고 `python -m pip install -r requirements.txt`를 실행한 뒤 해당 환경을 노트북 커널로 선택합니다. 커널은 저장소 최상위 폴더나 그 하위 폴더에서 시작합니다.

| 자료 | 저장 위치 |
| --- | --- |
| 전문가 NPY 배열과 해당 배열에 맞는 라벨 맵·사전 | `data/expert_data/` |
| 팀원 영상 325개 | `data/selfmade_data/` 바로 아래에 `시연자_방향_단어.mp4` 또는 `.MOV` 형식으로 저장 |

영상이 다른 위치에 있으면 전처리 노트북 첫 셀의 `video_dir`을 지정합니다. 상대경로는 저장소 최상위 폴더를 기준으로 해석합니다. 입력 경로와 수어자 ID를 확인한 뒤 아래 순서대로 실행합니다.

1. [데이터 전처리](notebooks/Data_Preprocessing.ipynb)에서 단어별 전문가 자료 50개와 팀원 영상 25개를 관절 시퀀스로 변환하고 파일 목록인 `manifest.csv`를 만듭니다.
2. [모델 학습](notebooks/Model_Training.ipynb)에서 수어자별로 데이터를 분리한 뒤 인코더 사전학습, 분류기 적응, 전체 모델 미세조정을 진행합니다.
3. [모델 평가](notebooks/Model_Evaluation.ipynb)에서 학습에 사용하지 않은 수어자의 자료로 저장된 모델을 평가합니다. 새 모델을 앱에 반영하려면 ONNX로 변환하고 검증한 뒤 기존 모델을 교체합니다.

다른 PC에서 학습 단계부터 시작하려면 `manifest.csv`와 `sequences/`를 포함한 `data/processed/` 폴더 전체를 같은 상대경로에 복사합니다. 저장한 체크포인트를 사용하려면 `models/`도 옮깁니다. 학습 데이터, PyTorch 체크포인트와 서버 비밀값은 Git에서 제외되므로 서버를 실행할 PC마다 환경 설정을 준비합니다.

## 저장소 구조

~~~text
apps/mobile/          Flutter 앱
  android/            카메라 처리와 Android 기능 실행
  assets/             ONNX 분류기, 라벨, MediaPipe 모델과 로고
  lib/                Flutter 화면, 수어 입력과 비서 서버 통신
  test/               앱 테스트와 추론 검증용 데이터
  tools/              빌드 보조 및 진단 도구
  web/                브라우저용 카메라와 추론 코드
assets/mediapipe/     영상 전처리에 사용하는 관절 추적 모델
backend/              Python 서버, 단계별 대화 처리와 LLM 연동
data/                 로컬 데이터와 전처리 결과(Git 제외)
  expert_data/        전문가 데이터 배열과 라벨 맵
  selfmade_data/      팀원이 직접 촬영한 원본 영상
  processed/          13단어의 관절 시퀀스와 파일 목록
docs/                 수어로 비서를 사용하는 방법
models/               로컬 PyTorch 체크포인트(Git 제외)
modules/              특징 추출, 데이터 샘플링과 모델 구현
notebooks/            데이터 전처리, 모델 학습과 평가
reports/              평가 지표, 데이터 분할과 학습 기록
results/              파이프라인 이미지와 발표 자료
scripts/data/         전문가 데이터 준비와 영상 전처리 도구
scripts/evaluation/   테스트 시퀀스에서 ONNX와 PyTorch의 추론 결과 비교
tests/                데이터, 모델과 앱 연동을 검증하는 Python 테스트
~~~

[수어로 비서 사용하기](docs/HANDS_FREE_ASSISTANT.ko.md)

## 기여자

| 이름 | 소속 대학 | 프로필 |
| --- | --- | --- |
| 김건우 | 경기과학기술대학교 | [LinkedIn](https://www.linkedin.com/in/%EA%B1%B4%EC%9A%B0-%EA%B9%80-b67ba1458/) |
| 김정우 | 경기과학기술대학교 | [LinkedIn](https://www.linkedin.com/in/%EC%A0%95%EC%9A%B0-%EA%B9%80-9a6677355/) |
| 노태권 | 경기과학기술대학교 | [LinkedIn](https://www.linkedin.com/in/taekwon-no-70a176231/) |
| 박세준 | 경기과학기술대학교 | [LinkedIn](https://www.linkedin.com/in/sejun-park-32bb0a3a5/) |
| 백인원 | 경기과학기술대학교 | [LinkedIn](https://www.linkedin.com/in/inwon-baek-696568458/) |
