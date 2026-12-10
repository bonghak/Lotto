# 로또 6/45 분석기 (재미용) — 웹앱 + 안드로이드 APK

최근 10년 당첨번호(본번호 6 + 보너스)로 번호별 출현율을 보여주고, 그 출현율을 가중치로 번호를 추천합니다.
**재미용**입니다. 과거 출현율은 다음 회차 당첨 확률을 바꾸지 않습니다(모든 조합의 1등 확률은 1/8,145,060).

## 폴더 구성
| 경로 | 설명 |
|---|---|
| `www/` | 앱 본체(웹). `index.html` `app.js` `app.css` `sw.js` `lotto-manifest.json` + 아이콘 |
| `build_data.py` | 당첨 데이터 수집·검증 → `www/app.js` 와 `data/lotto_10y.json` 갱신 |
| `data/lotto_10y.json` | 검증된 10년치 데이터(522회, 732~1253회) |
| `assets/` | 안드로이드 아이콘 원본 |
| `package.json`, `capacitor.config.json` | 웹앱을 APK로 감싸는 설정(Capacitor 8) |
| `.github/workflows/build-apk.yml` | GitHub에서 APK를 자동으로 빌드·게시하는 설정 |

## 1. 폰에서 바로 써보기 (웹으로)
PC에서 `www` 폴더에서 `python3 -m http.server 8000` 실행 → 같은 와이파이의 폰 크롬에서 `http://PC주소:8000` 접속.
(`index.html`을 그냥 더블클릭해도 PC에서는 열리지만, 오프라인 캐시(서비스워커)는 웹서버로 열 때만 동작합니다.)

## 2. APK 만들기 (PC에 안드로이드 개발도구 설치 불필요)
APK는 GitHub이 대신 빌드합니다.

1. GitHub에서 새 저장소를 만듭니다. (아버지 폰에서 링크로 받게 하려면 **Public**이 편합니다. 코드에 개인정보는 없습니다.)
2. 이 폴더의 **모든 파일(숨김 폴더 `.github` 포함)** 을 저장소에 올립니다.
3. 저장소 **Actions** 탭 → **Build Android APK** → **Run workflow**.
4. 5~10분 뒤 저장소 오른쪽의 **Releases**에 `lotto645.apk`가 생깁니다. 이 페이지 주소가 곧 다운로드 링크입니다.

### (권장) 업데이트가 가능한 서명 키 만들기 — 한 번만
서명 키가 없으면 매번 다른 임시 키로 서명돼서, 새 APK를 설치하려면 기존 앱을 지워야 합니다.
```
keytool -genkeypair -v -keystore lotto.keystore -alias lotto -keyalg RSA -keysize 2048 -validity 10000
base64 -w0 lotto.keystore        # macOS: base64 -i lotto.keystore
```
저장소 **Settings → Secrets and variables → Actions**에 4개를 등록합니다:
`KEYSTORE_BASE64`(위 출력값), `KEYSTORE_PASSWORD`, `KEY_ALIAS`(lotto), `KEY_PASSWORD`.
`lotto.keystore` 파일은 **절대 저장소에 올리지 말고** 따로 백업하세요(잃어버리면 같은 앱으로 업데이트할 수 없습니다).

## 3. 폰에 설치
1. 폰 크롬에서 Releases 페이지를 열고 `lotto645.apk`를 받습니다.
2. 열기 → "출처를 알 수 없는 앱" 허용 안내가 나오면 **이 출처 허용**(크롬에 대해서만) → 설치.
3. Play 프로텍트가 "확인되지 않은 앱"이라고 경고하면 **그래도 설치**를 누릅니다. (스토어 앱이 아니라서 나오는 정상 경고입니다.)

Android 7.0(API 24) 이상 / 인터넷 권한만 사용하며 개인정보를 수집하지 않습니다.

## 4. 회차 자동 업데이트
- 앱을 열 때, 인터넷이 다시 연결될 때, 앱으로 돌아올 때 새 회차를 자동으로 확인합니다.
- 토요일 21:15(KST) 이전에는 12시간, 이후에는 15분 간격으로만 확인합니다.
- 받은 회차는 회차 연속성·날짜(토요일·7일 간격)·번호 범위/중복을 검증한 뒤에만 반영하고, 하나라도 이상하면 전부 버리고 기존 데이터를 유지합니다.
- 오프라인이면 내장·저장된 데이터로 그대로 동작합니다. **통계 탭의 🔄 버튼**으로 직접 확인할 수도 있습니다.
- 데이터 출처: https://github.com/smok95/lotto (개인이 운영하는 공개 미러). 정확한 결과는 동행복권에서 확인하세요.
  이 미러가 중단되면 자동 업데이트도 멈춥니다(앱은 기존 데이터로 계속 동작).

## 5. 내장 데이터 갱신 (선택, 해마다 한 번 정도)
```
python3 build_data.py            # 10년치 재생성 → www/app.js, data/lotto_10y.json
```
이후 GitHub에 올리고 Actions를 다시 실행하면 새 APK에 반영됩니다. (앱은 자동 업데이트로 어차피 최신 회차를 받아오므로 급하지 않습니다.)

## 알려진 한계
- 아이폰(iOS)용 설치 파일은 포함되지 않습니다. 폰 브라우저에서 웹으로 접속해 "홈 화면에 추가"하는 방식은 가능합니다.
- GitHub Actions 워크플로는 작성자 환경에서 안드로이드 빌드까지 실행해 보지 못했습니다(`cap add`/아이콘 생성/동기화 단계까지만 검증). 첫 실행에서 실패하면 Actions 로그의 빨간 단계를 알려 주세요.
