# SignBridge

**English** · [한국어](README.ko.md)

SignBridge lets a Korean Sign Language (KSL) user enter a request with a phone camera, review the assistant's interpretation and confirm a phone action. **SignBridge recognizes 13 isolated signs.** A sequence of recognized words can form a request. Recognition of unrestricted, continuous KSL sentences is outside the scope of this model.

The Android app tracks the hands and upper body with MediaPipe and runs a bundled ONNX classifier on 30 frames of landmark positions, velocity, acceleration and hand-detection flags. The phone sends the words to a Python server. Supported combinations follow a guided conversation, and other requests can use an NVIDIA-hosted language model. The phone handles approved actions such as alarms, SMS drafts, media volume, calls, directions and nearby hospital searches.

## Results

The model's first prediction was correct for **45 of 65 clips (69.23%)** from one team member held out of training and validation. The test set contained five recordings per sign. Three other team members contributed training clips, and a fourth provided validation clips.

| Evaluation | Top-1 accuracy | Top-3 accuracy | Top-5 accuracy | Macro F1 |
| --- | ---: | ---: | ---: | ---: |
| 13 signs, one held-out signer | **69.23%** | 89.23% | 93.85% | 0.666 |

Top-k accuracy measures how often the correct sign appears among the model's first k predictions. Macro F1 gives each sign equal weight. These scores cover isolated recordings from a single test signer. Live camera performance and task completion require separate evaluation.

[Evaluation report](reports/evaluation.json) · [Dataset split](reports/split_summary.json) · [Training history](reports/training_history.json)

## Pipeline

![SignBridge pipeline from camera input through landmark extraction, sign recognition, request confirmation and Android actions](results/pipeline-en.png)

1. **Recognize a sign.** The phone tracks both hands and the upper body. The classifier scores 13 signs from a 30-frame sequence. The app accepts a prediction at 85% confidence or higher and waits for both hands to be absent for 0.8 seconds before accepting the next sign.
2. **Build a request.** For example, the user signs **엄마 → 나 → 아프다** (Mom → I → hurt), then **그렇다** (yes) to submit the words and conversation history.
3. **Confirm the action.** The server can ask whether the user wants to tell their mother they feel unwell. The user can add details, approve a proposed message or decline it. After approval, Android opens the SMS draft for review.

## Model settings

| Component | Setting |
| --- | --- |
| Input | 30 frames × 452 features per frame |
| Frame features | 150 landmark features, 150 first differences, 150 second differences and two hand-detection flags |
| Temporal convolutions | Three depthwise-separable 1D blocks, 452 → 64 → 128 → 64 channels, kernel size 3, group normalization and ReLU |
| Recurrent encoder | Two GRU layers, 64 hidden units per layer, dropout 0.5 between layers |
| Classification | Learned attention over 30 frames, dropout 0.5 and a linear layer with 13 outputs |
| Training | AdamW, batch size 32, random seed 42 |

| Stage | Training objective | Epochs | Learning rate |
| --- | --- | ---: | ---: |
| 0 · Masked reconstruction | Mask frames with probability 0.30 and minimize mean squared error on the 450 motion and landmark features of masked frames | 20 | 0.001 |
| 1 · Expert pretraining | Train the encoder and classifier on expert samples with cross-entropy loss | 40 | 0.001 |
| 2 · Classifier adaptation | Freeze the encoder and train the classifier on balanced expert and team batches | 15 | 0.0005 |
| 3 · Fine-tuning | Update the full model with an auxiliary signer classifier and gradient reversal for known signer IDs (loss weight 0.1) | 30 | 0.0001 |

Stages 2 and 3 use 16 expert and 16 team samples per batch. In these two stages, the training notebook selects checkpoints by averaging expert and team validation accuracy, using lower mean validation loss to break ties.

[Model implementation](modules/models.py) · [Training notebook](notebooks/Model_Training.ipynb) · [ONNX validation report](apps/mobile/assets/models/sign_language.json)

## Run SignBridge with your own server

Each user runs the assistant backend on their own PC and connects the app through its Settings screen. The steps below use Windows PowerShell and a physical phone on Wi-Fi. The PC may use Ethernet. Both devices must be able to reach each other on the same local network.

### 1. Match the development environment

Install Python 3.10 or newer for the server. For the APK, select Flutter 2.8.0 (which includes Dart 2.15), JDK 11 and Android SDK Platform 33. Add the selected Flutter SDK's bin directory to PATH. In Android Studio's SDK Manager, install Platform 33 and Platform-Tools. The phone must run Android 7.0 (API 24) or newer.

~~~powershell
python --version
flutter --version
flutter doctor -v
~~~

Check which Flutter SDK and Java installation these commands report. The server uses Python's standard library. Only model training and evaluation need the packages in [requirements.txt](requirements.txt).

### 2. Start the LLM server on your PC

For a Windows shortcut, use [start_server.bat](start_server.bat). It creates a random token on first run if the configuration file is missing and preserves existing settings. To package the server separately, run `python scripts/package_backend.py` at the repository root to produce `dist/SignBridge-Backend.zip`. Manual setup follows.

In the repository root, create your local configuration and generate a private connection token:

~~~powershell
if (!(Test-Path backend/.env)) { Copy-Item backend/.env.example backend/.env }
python -c "import secrets; print(secrets.token_urlsafe(32))"
notepad backend/.env
~~~

Update these entries in the file, replacing both placeholders with your own values. Keep the model name and API endpoint from the example unless your deployment uses a different model.

~~~dotenv
LLM_MODE=nvidia
NVIDIA_API_KEY=<your NVIDIA API key>
HOST=0.0.0.0
PORT=8000
ASSISTANT_ACCESS_TOKEN=<the token you just generated>
~~~

The NVIDIA key stays on your PC. The connection token is the separate value that your phone sends to your backend. Keep these credentials out of Git. To test the connection before getting an NVIDIA key, set LLM_MODE=mock.

~~~powershell
ipconfig
python -m backend.server
~~~

Keep the server running. On the PC, open **http://127.0.0.1:8000/health**. Then use the IPv4 address of your active Ethernet or Wi-Fi adapter to open the same endpoint on the phone, for example **http://192.168.0.10:8000/health**. Continue when the phone receives a response with status `ok`. If only the PC succeeds, check that both devices share the LAN and that Windows Firewall allows the server on the private network. Restart the server after changing its environment file.

### 3. Connect the app to your server

If you do not have the updated app, build and install it using step 4 first. Older APKs with hardcoded credentials must be replaced.

1. Open **Settings → Server connection** (설정 → 서버 연결 설정), or tap **LLM 서버 연결** in the assistant.
2. Enter the server origin, e.g. `http://192.168.0.10:8000`, without `/health`, and the value of `ASSISTANT_ACCESS_TOKEN` from your PC.
3. Tap **연결 확인 및 저장**. The app verifies the token at `/v1/connection` without calling NVIDIA. Android stores the token encrypted. Web settings last for the current session. To change the address or token, repeat these steps without rebuilding.

For an emulator, use `http://10.0.2.2:8000`. For USB debugging, run `adb reverse tcp:8000 tcp:8000` and use `http://127.0.0.1:8000`. HTTP is unencrypted. Use it only on a trusted LAN or USB connection. Use HTTPS for remote servers.

### 4. Build, install and verify

In a second PowerShell window, start at the repository root. Replace the JDK path with the installation on your PC:

~~~powershell
cd apps/mobile
$env:JAVA_HOME = 'C:\Java\jdk-11'
$env:PUB_HOSTED_URL = 'https://pub.dev'
flutter pub get
flutter build apk --debug
~~~

The APK is at **apps/mobile/build/app/outputs/flutter-apk/app-debug.apk**. Transfer it to the phone and open it to install. With USB debugging enabled, you can instead install it from the same terminal:

~~~powershell
adb devices
adb install -r build/app/outputs/flutter-apk/app-debug.apk
~~~

The Gradle 6.7 wrapper is included. To pin the JDK, run [the Windows helper](apps/mobile/tools/build-android.ps1) with `./tools/build-android.ps1 -JdkHome $env:JAVA_HOME` from the app folder.

The Android application ID is `com.signbridge.assistant`. It installs separately from `com.example.testsign` and does not migrate local preferences. For a release, copy [the signing template](apps/mobile/android/key.properties.example) to `android/key.properties`, enter the team keystore details, and run `flutter build apk --release`. Keep the keystore and credentials outside Git.

Open the assistant and submit the alarm example to test an interpretation. A successful health check confirms connectivity. Use a request that reaches the language model to test the API key. Guided requests can be answered locally. If the app reports an authentication error, compare its connection token with the running server's value.

Open the camera and grant camera permission. Enter signs, then sign **그렇다** to submit the collected words. Review the question or proposed action, release your hands and sign **그렇다** again to approve. **틀리다** declines a proposal. For example, **엄마** proposes calling your mother and can lead to composing a message. Set the company destination before requesting directions. Grant contact or location access when the selected action needs it. SMS opens a draft for review.

For a desktop browser preview, run `flutter run -d chrome --web-port 5300` from `apps/mobile`, then enter `http://127.0.0.1:8000` and the token in Settings. Use Android for device actions.

## Dataset and training

The [deployment configuration](apps/mobile/assets/models/sign_model.json), ONNX weights, label order, dictionary and MediaPipe assets are versioned. Building the app on another PC requires no training data or model conversion.

To reproduce training, create a Python environment, run `python -m pip install -r requirements.txt` and select that environment as the notebook kernel. Copy the private expert arrays and their matching dictionaries to `data/expert_data/` and the 325 team videos directly into `data/selfmade_data/` inside your checkout. Use the filename pattern `signer_angle_word.mp4` or `.MOV`. For another location, set `video_dir` in the first preprocessing cell. Relative overrides start at the repository root. Start the notebook kernel inside the checkout (the root or any subdirectory). Check the input paths and signer IDs before running the notebooks in order:

1. [Data preprocessing](notebooks/Data_Preprocessing.ipynb) builds the sequences and manifest from 50 expert examples and 25 team recordings per class.
2. [Model training](notebooks/Model_Training.ipynb) separates signers, pretrains the encoder, adapts the classifier and fine-tunes the full model.
3. [Model evaluation](notebooks/Model_Evaluation.ipynb) evaluates the saved checkpoint against the held-out data. A newly trained checkpoint must be converted and validated before replacing the app's ONNX weights.

On a second training PC, copy `data/processed/` in full (including manifest.csv and sequences/) to start with the training notebook and reuse preprocessed sequences and `models/` to reuse saved checkpoints. Git excludes local datasets, Python checkpoints and server secrets. Set up the server environment separately on each machine that hosts it.

## Repository layout

~~~text
apps/mobile/          Flutter application
  android/            Native camera pipeline and Android actions
  assets/             ONNX classifier, labels, MediaPipe models and branding
  lib/                Flutter screens, sign input and assistant client
  test/               Mobile tests and inference fixtures
  tools/              Build helpers and diagnostic tools
  web/                Browser camera and inference code
assets/mediapipe/     Landmark models for offline preprocessing
backend/              Python server, guided conversations and LLM integration
data/                 Local datasets and processed sequences (Git-ignored)
  expert_data/        Expert arrays and label map
  selfmade_data/      Original team recordings
  processed/          Sequences and manifest for the 13 signs
docs/                 Hands-free interaction guide
models/               Local PyTorch checkpoints (Git-ignored)
modules/              Shared feature extraction, sampling and model code
notebooks/            Preprocessing, training and evaluation
reports/              Evaluation metrics, data splits and training history
results/              Pipeline diagram and presentation figures
scripts/data/         Expert data preparation and video preprocessing tools
scripts/evaluation/   ONNX and PyTorch comparison on held-out sequences
tests/                Python tests for data, models and app integration
~~~

[Interaction guide](docs/HANDS_FREE_ASSISTANT.md)

## Contributors

| Name | University | Profile |
| --- | --- | --- |
| Geonu Kim | Gyeonggi Science Technology University | [LinkedIn](https://www.linkedin.com/in/건우-김-b67ba1458/) |
| Jeongwoo Kim | Gyeonggi Science Technology University | [LinkedIn](https://www.linkedin.com/in/%EC%A0%95%EC%9A%B0-%EA%B9%80-9a6677355/) |
| Taekwon No | Gyeonggi Science Technology University | [LinkedIn](https://www.linkedin.com/in/taekwon-no-70a176231/) |
| Sejun Park | Gyeonggi Science Technology University | [LinkedIn](https://www.linkedin.com/in/sejun-park-32bb0a3a5/) |
| Inwon Baek | Gyeonggi Science Technology University | [LinkedIn](https://www.linkedin.com/in/inwon-baek-696568458/) |
