# Frontend Review Agent 🤖

프론트엔드 서비스를 자동으로 테스트하고, 이슈를 발견하면 Claude Code와 협력하여 개선하는 자동화 시스템입니다.

## 🎯 목적

- 프론트엔드 서비스의 자동 테스트 및 리뷰
- 발견된 이슈를 Claude Code에 전달
- Claude Code의 수정 작업 완료를 감지하여 재테스트
- 지속적인 품질 개선 사이클 구축

## 🏗️ 시스템 구조

```
┌─────────────────────┐
│   Frontend Service  │  http://192.168.1.3:5173/
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│  Review Agent       │  frontend_reviewer.py
│  (Playwright 기반)   │
└──────────┬──────────┘
           │ 테스트 결과
           ▼
     .review 파일      ◄──── Claude Code가 읽음
           │
           │ 이슈 수정
           ▼
     .continue 파일    ◄──── Claude Code가 작성
           │
           ▼
┌─────────────────────┐
│  Monitor Script     │  monitor_and_review.py
│  (1분 간격 감시)     │
└─────────────────────┘
```

## 📁 파일 구조

```
/home/harvis/review/
├── frontend_reviewer.py      # 메인 리뷰 스크립트
├── monitor_and_review.py     # 모니터링 스크립트
├── control.sh                # 제어 스크립트
├── frontend-monitor.service  # systemd 서비스 파일
└── README.md                 # 이 문서

/home/harvis/zed/
├── .review                   # 최신 리뷰 결과 (Claude Code가 읽음)
├── .continue                 # 개선 완료 알림 (Claude Code가 작성)
├── improvement_log.txt       # 개선 작업 히스토리
└── review_YYYYMMDD_*.md      # 리뷰 히스토리
```

## 🚀 사용 방법

### 1. 모니터링 시작

```bash
cd /home/harvis/review
./control.sh start
```

### 2. 상태 확인

```bash
./control.sh status
```

### 3. 로그 확인

```bash
./control.sh logs
```

### 4. 즉시 리뷰 실행

```bash
./control.sh review
```

### 5. 최신 리뷰 내용 확인

```bash
./control.sh show-review
```

### 6. 개선 완료 알림 (재테스트 트리거)

```bash
./control.sh continue "버튼 클릭 이슈 수정 완료"
```

### 7. 모니터링 중지

```bash
./control.sh stop
```

## 🔄 워크플로우

### 자동 리뷰 사이클

```mermaid
graph TD
    A[모니터링 시작] --> B{서비스 실행 중?}
    B -->|Yes| C[리뷰 실행]
    B -->|No| D[대기]
    D --> B
    C --> E[.review 파일 생성]
    E --> F[Claude Code가 읽고 이슈 수정]
    F --> G[.continue 파일 생성]
    G --> H{1분 내 감지}
    H --> C
```

### 1단계: 자동 리뷰

모니터가 서비스를 테스트하고 결과를 `/home/harvis/zed/.review` 파일에 저장합니다.

**리뷰 내용:**
- UI 요소 테스트 (버튼, 링크, 입력 필드)
- 접근성 검사
- 반응형 디자인 확인
- 콘솔 에러 수집

### 2단계: Claude Code 작업

Zed에서 실행 중인 Claude Code가 `.review` 파일을 읽고 이슈를 수정합니다.

### 3단계: 개선 완료 알림

Claude Code가 수정을 완료하면 `.continue` 파일을 생성합니다:

```bash
echo "버튼 클릭 이슈 수정 완료" > /home/harvis/zed/.continue
```

또는 제어 스크립트 사용:

```bash
cd /home/harvis/review
./control.sh continue "버튼 클릭 이슈 수정 완료"
```

### 4단계: 자동 재테스트

모니터가 1분 내에 `.continue` 파일을 감지하고 자동으로 재테스트를 수행합니다.

## 📋 리뷰 항목

### UI 요소 테스트
- ✅ 모든 버튼 클릭 가능 여부
- ✅ 링크 유효성
- ✅ 입력 필드 동작
- ✅ 네비게이션 메뉴

### 접근성 검사
- ✅ 이미지 alt 텍스트
- ✅ 폼 레이블
- ✅ 키보드 네비게이션

### 반응형 디자인
- ✅ 모바일 (375x667)
- ✅ 태블릿 (768x1024)
- ✅ 데스크톱 (1920x1080)

### 성능 및 오류
- ✅ 페이지 로드 시간
- ✅ 콘솔 에러
- ✅ 네트워크 요청

## 🔧 고급 설정

### systemd 서비스로 설치

부팅 시 자동 시작하려면:

```bash
./control.sh install-service
sudo systemctl start frontend-monitor
sudo systemctl status frontend-monitor
```

### 모니터링 간격 변경

`monitor_and_review.py` 파일의 `check_interval` 값 수정:

```python
check_interval=60  # 초 단위 (기본값: 60초 = 1분)
```

### 리뷰 주기 변경

`monitor_and_review.py`의 주기적 리뷰 간격 수정:

```python
if elapsed > 600:  # 초 단위 (기본값: 600초 = 10분)
```

## 📊 출력 예시

### 리뷰 파일 예시 (.review)

```markdown
# 프론트엔드 서비스 리뷰 리포트

**생성 시간**: 2025-11-15 16:26:30
**테스트 URL**: http://192.168.1.3:5173/
**상태**: 🟢 정상

## 📊 요약

- **테스트 항목**: 25개
- **발견된 이슈**: 0개
- **개선 제안**: 2개

## 💡 개선 제안

### ACCESSIBILITY
- **내용**: 입력 필드 ID 'email'에 연결된 label 누락
- **권장사항**: 접근성 향상을 위해 label 요소 추가 권장
```

### 개선 로그 예시 (improvement_log.txt)

```
[2025-11-15 16:30:00] 버튼 클릭 이슈 수정 완료
[2025-11-15 16:45:00] 접근성 개선: label 요소 추가
[2025-11-15 17:00:00] 반응형 디자인 최적화
```

## 🐛 문제 해결

### 모니터가 시작되지 않을 때

```bash
# PID 파일 확인 및 제거
rm -f /home/harvis/review/monitor.pid

# 다시 시작
./control.sh start
```

### Playwright 설치 확인

```bash
playwright install chromium
```

### 권한 문제

```bash
chmod +x /home/harvis/review/control.sh
chmod +x /home/harvis/review/frontend_reviewer.py
chmod +x /home/harvis/review/monitor_and_review.py
```

## 📝 로그 파일

- **모니터 로그**: `/home/harvis/review/monitor.log`
- **개선 로그**: `/home/harvis/zed/improvement_log.txt`
- **systemd 로그**: `sudo journalctl -u frontend-monitor -f`

## 🔍 디버깅

### 즉시 리뷰 실행 및 결과 확인

```bash
# 리뷰 실행
./control.sh review

# 결과 확인
./control.sh show-review
```

### 모니터 로그 실시간 확인

```bash
./control.sh logs
```

## 🎓 Claude Code 통합 가이드

Claude Code에서 다음과 같이 `.review` 파일을 확인하고 작업할 수 있습니다:

### 1. 리뷰 파일 읽기

```bash
cat /home/harvis/zed/.review
```

### 2. 이슈 수정

리뷰 파일에 명시된 이슈를 수정합니다.

### 3. 완료 알림

```bash
echo "이슈 수정 완료: [작업 내용]" > /home/harvis/zed/.continue
```

### 4. 재테스트 대기

모니터가 1분 내에 자동으로 재테스트를 수행합니다.

## 📈 향후 개선 사항

- [ ] 성능 메트릭 추적 (Core Web Vitals)
- [ ] 스크린샷 비교 (시각적 회귀 테스트)
- [ ] 다중 서비스 지원
- [ ] Slack/Discord 알림 통합
- [ ] 테스트 커버리지 리포트
- [ ] API 엔드포인트 테스트

## 📞 문의

문제가 발생하거나 개선 제안이 있으면 이슈를 등록해주세요.

---

**마지막 업데이트**: 2025-11-15
**버전**: 1.0.0
