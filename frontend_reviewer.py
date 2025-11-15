#!/usr/bin/env python3
"""
프론트엔드 서비스 리뷰 에이전트
- 서비스의 모든 UI 요소를 테스트
- 문제점과 개선사항을 마크다운으로 기록
"""

import asyncio
import json
from datetime import datetime
from pathlib import Path
from playwright.async_api import async_playwright, Page, Browser
from typing import List, Dict, Any


class FrontendReviewer:
    def __init__(self, base_url: str, review_dir: str):
        self.base_url = base_url
        self.review_dir = Path(review_dir)
        self.review_dir.mkdir(parents=True, exist_ok=True)
        self.issues: List[Dict[str, Any]] = []
        self.improvements: List[Dict[str, Any]] = []
        self.test_results: List[Dict[str, Any]] = []

    async def test_page(self, page: Page):
        """페이지의 기본 기능 테스트"""
        print(f"🔍 테스트 시작: {self.base_url}")

        # 페이지 로드 확인
        try:
            response = await page.goto(self.base_url, wait_until="networkidle", timeout=10000)
            if response and response.status >= 400:
                self.issues.append({
                    "severity": "critical",
                    "category": "connectivity",
                    "message": f"페이지 로드 실패: HTTP {response.status}",
                    "location": self.base_url
                })
                return
            print("✅ 페이지 로드 성공")
        except Exception as e:
            self.issues.append({
                "severity": "critical",
                "category": "connectivity",
                "message": f"페이지 접속 실패: {str(e)}",
                "location": self.base_url
            })
            return

        # 페이지 제목 확인
        title = await page.title()
        print(f"📄 페이지 제목: {title}")

        # 스크린샷 저장
        screenshot_path = self.review_dir / f"screenshot_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        await page.screenshot(path=str(screenshot_path), full_page=True)
        print(f"📸 스크린샷 저장: {screenshot_path}")

        # 콘솔 에러 수집
        console_errors = []
        page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)

        # 모든 버튼 찾기
        buttons = await page.locator("button").all()
        print(f"🔘 발견된 버튼: {len(buttons)}개")

        for i, button in enumerate(buttons):
            try:
                text = await button.inner_text()
                is_visible = await button.is_visible()
                is_enabled = await button.is_enabled()

                print(f"  버튼 {i+1}: '{text}' (visible: {is_visible}, enabled: {is_enabled})")

                if is_visible and is_enabled:
                    # 버튼 클릭 테스트
                    try:
                        await button.click(timeout=3000)
                        await page.wait_for_timeout(1000)  # 반응 대기
                        self.test_results.append({
                            "type": "button_click",
                            "element": f"버튼 '{text}'",
                            "status": "success"
                        })
                    except Exception as e:
                        self.issues.append({
                            "severity": "warning",
                            "category": "interaction",
                            "message": f"버튼 클릭 실패: '{text}' - {str(e)}",
                            "location": "button interaction"
                        })
            except Exception as e:
                print(f"  ⚠️  버튼 {i+1} 검사 실패: {e}")

        # 모든 링크 찾기
        links = await page.locator("a").all()
        print(f"🔗 발견된 링크: {len(links)}개")

        for i, link in enumerate(links):
            try:
                text = await link.inner_text()
                href = await link.get_attribute("href")
                is_visible = await link.is_visible()

                print(f"  링크 {i+1}: '{text}' -> {href} (visible: {is_visible})")

                if href and not href.startswith(('http://', 'https://', 'mailto:', 'tel:')):
                    # 내부 링크는 유효성 확인
                    self.test_results.append({
                        "type": "link",
                        "element": f"링크 '{text}'",
                        "href": href,
                        "status": "found"
                    })
            except Exception as e:
                print(f"  ⚠️  링크 {i+1} 검사 실패: {e}")

        # 입력 필드 찾기
        inputs = await page.locator("input, textarea").all()
        print(f"📝 발견된 입력 필드: {len(inputs)}개")

        for i, input_field in enumerate(inputs):
            try:
                input_type = await input_field.get_attribute("type")
                placeholder = await input_field.get_attribute("placeholder")
                is_visible = await input_field.is_visible()

                print(f"  입력 필드 {i+1}: type={input_type}, placeholder='{placeholder}' (visible: {is_visible})")

                if is_visible:
                    # 입력 테스트
                    try:
                        await input_field.fill("test input")
                        await page.wait_for_timeout(500)
                        await input_field.clear()
                        self.test_results.append({
                            "type": "input_field",
                            "element": f"입력 필드 type={input_type}",
                            "status": "success"
                        })
                    except Exception as e:
                        self.issues.append({
                            "severity": "warning",
                            "category": "interaction",
                            "message": f"입력 필드 테스트 실패: type={input_type} - {str(e)}",
                            "location": "input interaction"
                        })
            except Exception as e:
                print(f"  ⚠️  입력 필드 {i+1} 검사 실패: {e}")

        # 네비게이션 메뉴 찾기
        nav_items = await page.locator("nav a, nav button").all()
        print(f"🧭 네비게이션 항목: {len(nav_items)}개")

        for i, nav_item in enumerate(nav_items):
            try:
                text = await nav_item.inner_text()
                print(f"  네비게이션 {i+1}: '{text}'")
            except Exception as e:
                print(f"  ⚠️  네비게이션 {i+1} 검사 실패: {e}")

        # 콘솔 에러 확인
        if console_errors:
            for error in console_errors:
                self.issues.append({
                    "severity": "error",
                    "category": "console",
                    "message": f"콘솔 에러: {error}",
                    "location": "browser console"
                })

        # 접근성 기본 검사
        await self.check_accessibility(page)

        # 반응형 디자인 테스트
        await self.test_responsive(page)

    async def check_accessibility(self, page: Page):
        """기본 접근성 검사"""
        print("\n♿ 접근성 검사 시작")

        # 이미지 alt 텍스트 확인
        images = await page.locator("img").all()
        for i, img in enumerate(images):
            alt = await img.get_attribute("alt")
            src = await img.get_attribute("src")
            if not alt:
                self.issues.append({
                    "severity": "warning",
                    "category": "accessibility",
                    "message": f"이미지에 alt 텍스트 누락: {src}",
                    "location": "image accessibility"
                })

        # 폼 레이블 확인
        inputs = await page.locator("input:not([type='hidden'])").all()
        for input_field in inputs:
            input_id = await input_field.get_attribute("id")
            if input_id:
                label = await page.locator(f"label[for='{input_id}']").count()
                if label == 0:
                    self.improvements.append({
                        "category": "accessibility",
                        "message": f"입력 필드 ID '{input_id}'에 연결된 label 누락",
                        "recommendation": "접근성 향상을 위해 label 요소 추가 권장"
                    })

    async def test_responsive(self, page: Page):
        """반응형 디자인 테스트"""
        print("\n📱 반응형 디자인 테스트")

        viewports = [
            {"name": "Mobile", "width": 375, "height": 667},
            {"name": "Tablet", "width": 768, "height": 1024},
            {"name": "Desktop", "width": 1920, "height": 1080}
        ]

        for viewport in viewports:
            print(f"  테스트 중: {viewport['name']} ({viewport['width']}x{viewport['height']})")
            await page.set_viewport_size({"width": viewport["width"], "height": viewport["height"]})
            await page.wait_for_timeout(500)

            # 스크린샷 저장
            screenshot_path = self.review_dir / f"screenshot_{viewport['name'].lower()}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
            await page.screenshot(path=str(screenshot_path))

            self.test_results.append({
                "type": "responsive_test",
                "viewport": viewport['name'],
                "status": "captured"
            })

    def generate_markdown_report(self) -> str:
        """마크다운 리포트 생성"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        report = f"""# 프론트엔드 서비스 리뷰 리포트

**생성 시간**: {timestamp}
**테스트 URL**: {self.base_url}
**상태**: {"🔴 문제 발견" if self.issues else "🟢 정상"}

---

## 📊 요약

- **테스트 항목**: {len(self.test_results)}개
- **발견된 이슈**: {len(self.issues)}개
- **개선 제안**: {len(self.improvements)}개

---

"""

        # 치명적 이슈
        critical_issues = [i for i in self.issues if i.get("severity") == "critical"]
        if critical_issues:
            report += "## 🚨 치명적 이슈\n\n"
            for issue in critical_issues:
                report += f"### {issue['category'].upper()}\n"
                report += f"- **문제**: {issue['message']}\n"
                report += f"- **위치**: {issue['location']}\n"
                report += f"- **조치 필요**: 즉시\n\n"

        # 일반 이슈
        normal_issues = [i for i in self.issues if i.get("severity") != "critical"]
        if normal_issues:
            report += "## ⚠️  발견된 이슈\n\n"
            for issue in normal_issues:
                report += f"### {issue.get('category', 'general').upper()}\n"
                report += f"- **심각도**: {issue.get('severity', 'unknown')}\n"
                report += f"- **문제**: {issue['message']}\n"
                report += f"- **위치**: {issue.get('location', 'unknown')}\n\n"

        # 개선 제안
        if self.improvements:
            report += "## 💡 개선 제안\n\n"
            for improvement in self.improvements:
                report += f"### {improvement['category'].upper()}\n"
                report += f"- **내용**: {improvement['message']}\n"
                report += f"- **권장사항**: {improvement.get('recommendation', 'N/A')}\n\n"

        # 테스트 결과
        if self.test_results:
            report += "## ✅ 테스트 결과\n\n"

            button_tests = [t for t in self.test_results if t['type'] == 'button_click']
            if button_tests:
                report += f"### 버튼 테스트 ({len(button_tests)}개)\n\n"
                for test in button_tests:
                    status_icon = "✅" if test['status'] == 'success' else "❌"
                    report += f"- {status_icon} {test['element']}\n"
                report += "\n"

            input_tests = [t for t in self.test_results if t['type'] == 'input_field']
            if input_tests:
                report += f"### 입력 필드 테스트 ({len(input_tests)}개)\n\n"
                for test in input_tests:
                    status_icon = "✅" if test['status'] == 'success' else "❌"
                    report += f"- {status_icon} {test['element']}\n"
                report += "\n"

            responsive_tests = [t for t in self.test_results if t['type'] == 'responsive_test']
            if responsive_tests:
                report += f"### 반응형 테스트 ({len(responsive_tests)}개)\n\n"
                for test in responsive_tests:
                    report += f"- ✅ {test['viewport']} 뷰포트\n"
                report += "\n"

        # 다음 액션
        report += "## 🎯 다음 액션\n\n"

        if critical_issues:
            report += "### 즉시 조치 필요\n\n"
            for issue in critical_issues:
                report += f"1. [ ] {issue['category']} 문제 해결: {issue['message']}\n"
            report += "\n"

        if normal_issues:
            report += "### 우선순위 중간\n\n"
            error_issues = [i for i in normal_issues if i.get("severity") == "error"]
            for issue in error_issues:
                report += f"1. [ ] {issue['category']} 문제 해결: {issue['message']}\n"
            report += "\n"

        if self.improvements:
            report += "### 개선 권장\n\n"
            for improvement in self.improvements:
                report += f"1. [ ] {improvement['category']}: {improvement['message']}\n"
            report += "\n"

        # 재테스트 요청
        report += "\n---\n\n"
        report += "## 🔄 개선 완료 후 알림\n\n"
        report += "위 이슈들을 수정한 후 `.continue` 파일에 완료 내용을 기록하세요.\n\n"
        report += "리뷰 에이전트가 1분마다 확인하여 자동으로 재테스트를 수행합니다.\n\n"
        report += "```bash\n"
        report += "echo '개선 작업 완료: [작업 내용]' > /home/harvis/zed/.continue\n"
        report += "```\n"

        return report

    async def run(self):
        """리뷰 프로세스 실행"""
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page()

            try:
                await self.test_page(page)

                # 리포트 생성 및 저장
                report = self.generate_markdown_report()

                # .review 파일로 저장 (Claude Code가 읽을 파일)
                review_file = self.review_dir / ".review"
                review_file.write_text(report, encoding='utf-8')
                print(f"\n📝 리뷰 파일 생성: {review_file}")

                # 히스토리 저장
                history_path = self.review_dir / f"review_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
                history_path.write_text(report, encoding='utf-8')

                # JSON 형식으로도 저장
                json_data = {
                    "timestamp": datetime.now().isoformat(),
                    "url": self.base_url,
                    "issues": self.issues,
                    "improvements": self.improvements,
                    "test_results": self.test_results
                }
                json_path = self.review_dir / f"review_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
                json_path.write_text(json.dumps(json_data, ensure_ascii=False, indent=2), encoding='utf-8')

                print(f"✅ 리뷰 완료!")
                print(f"   - 리뷰 파일: {review_file}")
                print(f"   - 히스토리: {history_path}")
                print(f"   - JSON: {json_path}")

            finally:
                await browser.close()


async def main():
    reviewer = FrontendReviewer(
        base_url="http://192.168.1.3:5173/",
        review_dir="/home/harvis/zed"
    )
    await reviewer.run()


if __name__ == "__main__":
    asyncio.run(main())
