#!/usr/bin/env python3
"""
주기적 모니터링 및 리뷰 스크립트
- 서비스 상태 확인
- 자동 리뷰 실행
- Claude Code와 통신
"""

import asyncio
import time
import requests
from pathlib import Path
from datetime import datetime
import subprocess
import sys


class ServiceMonitor:
    def __init__(self, service_url: str, review_dir: str, check_interval: int = 60):
        self.service_url = service_url
        self.review_dir = Path(review_dir)
        self.check_interval = check_interval  # 1분 간격으로 변경
        self.last_review_time = None
        self.service_was_down = True
        self.continue_file = self.review_dir / ".continue"
        self.review_file = self.review_dir / ".review"

    def is_service_running(self) -> bool:
        """서비스 실행 여부 확인"""
        try:
            response = requests.get(self.service_url, timeout=5)
            return response.status_code == 200
        except:
            return False

    def check_continue_file(self) -> tuple[bool, str]:
        """
        .continue 파일 확인
        Returns: (파일 존재 여부, 파일 내용)
        """
        if self.continue_file.exists():
            try:
                content = self.continue_file.read_text(encoding='utf-8').strip()
                return True, content
            except Exception as e:
                print(f"⚠️  .continue 파일 읽기 오류: {e}")
                return False, ""
        return False, ""

    def should_run_review(self) -> bool:
        """리뷰를 실행해야 하는지 확인"""
        # .continue 파일이 있으면 재테스트
        has_continue, content = self.check_continue_file()
        if has_continue:
            print(f"🔄 개선 작업 완료 알림 발견: {content}")
            # .continue 파일 삭제
            self.continue_file.unlink()
            # 작업 내용을 로그에 기록
            self.log_improvement(content)
            return True

        # 서비스가 방금 시작되었으면 리뷰 실행
        if self.service_was_down:
            return True

        # 일정 시간 경과 후 주기적 리뷰 (예: 10분)
        if self.last_review_time:
            elapsed = time.time() - self.last_review_time
            if elapsed > 600:  # 10분
                return True

        return False

    def log_improvement(self, content: str):
        """개선 작업 로그 기록"""
        log_file = self.review_dir / "improvement_log.txt"
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_entry = f"[{timestamp}] {content}\n"

        try:
            with open(log_file, 'a', encoding='utf-8') as f:
                f.write(log_entry)
            print(f"📝 개선 로그 기록: {content}")
        except Exception as e:
            print(f"⚠️  로그 기록 실패: {e}")

    async def run_review(self):
        """리뷰 스크립트 실행"""
        print(f"🔍 리뷰 시작: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

        try:
            # frontend_reviewer.py 실행
            result = subprocess.run(
                [sys.executable, "frontend_reviewer.py"],
                cwd="/home/harvis/review",
                capture_output=True,
                text=True,
                timeout=60
            )

            if result.returncode == 0:
                print("✅ 리뷰 완료")
                self.last_review_time = time.time()

                # 리뷰 결과 확인
                if self.review_file.exists():
                    content = self.review_file.read_text(encoding='utf-8')

                    # 이슈가 있는지 확인
                    if "🚨 치명적 이슈" in content:
                        print("⚠️  치명적 이슈 발견!")
                    elif "⚠️  발견된 이슈" in content:
                        print("ℹ️  일반 이슈 발견")
                    else:
                        print("🟢 이슈 없음")

                    # .review 파일이 이미 Claude Code가 읽을 형식으로 되어 있음

            else:
                print(f"❌ 리뷰 실패: {result.stderr}")

        except subprocess.TimeoutExpired:
            print("⏱️  리뷰 타임아웃")
        except Exception as e:
            print(f"❌ 리뷰 오류: {e}")


    async def monitor_loop(self):
        """메인 모니터링 루프"""
        print(f"🚀 모니터링 시작")
        print(f"   - 서비스 URL: {self.service_url}")
        print(f"   - 리뷰 디렉토리: {self.review_dir}")
        print(f"   - 체크 간격: {self.check_interval}초 (1분)")
        print(f"   - .continue 파일 감시 중...")
        print()

        while True:
            try:
                # 서비스 상태 확인
                is_running = self.is_service_running()

                if is_running:
                    if self.service_was_down:
                        print(f"🟢 서비스 시작 감지: {datetime.now().strftime('%H:%M:%S')}")
                        self.service_was_down = False

                    # 리뷰 실행 여부 확인
                    if self.should_run_review():
                        await self.run_review()

                else:
                    if not self.service_was_down:
                        print(f"🔴 서비스 중단 감지: {datetime.now().strftime('%H:%M:%S')}")
                        self.service_was_down = True

                # 대기
                await asyncio.sleep(self.check_interval)

            except KeyboardInterrupt:
                print("\n⏹️  모니터링 중지")
                break
            except Exception as e:
                print(f"❌ 모니터링 오류: {e}")
                await asyncio.sleep(self.check_interval)


async def main():
    monitor = ServiceMonitor(
        service_url="http://192.168.1.3:5173/",
        review_dir="/home/harvis/zed",
        check_interval=60  # 1분(60초)마다 체크
    )

    await monitor.monitor_loop()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n프로그램 종료")
