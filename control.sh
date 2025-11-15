#!/bin/bash
# Frontend Monitor 제어 스크립트

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
SERVICE_NAME="frontend-monitor"
SERVICE_FILE="$SCRIPT_DIR/frontend-monitor.service"

case "$1" in
    start)
        echo "🚀 모니터링 시작..."
        python3 "$SCRIPT_DIR/monitor_and_review.py" &
        echo $! > "$SCRIPT_DIR/monitor.pid"
        echo "✅ 모니터링 시작됨 (PID: $(cat $SCRIPT_DIR/monitor.pid))"
        echo "📋 로그 확인: tail -f $SCRIPT_DIR/monitor.log"
        ;;

    stop)
        if [ -f "$SCRIPT_DIR/monitor.pid" ]; then
            PID=$(cat "$SCRIPT_DIR/monitor.pid")
            echo "⏹️  모니터링 중지 (PID: $PID)..."
            kill $PID 2>/dev/null
            rm "$SCRIPT_DIR/monitor.pid"
            echo "✅ 중지됨"
        else
            echo "ℹ️  실행 중인 모니터가 없습니다"
        fi
        ;;

    status)
        if [ -f "$SCRIPT_DIR/monitor.pid" ]; then
            PID=$(cat "$SCRIPT_DIR/monitor.pid")
            if ps -p $PID > /dev/null 2>&1; then
                echo "🟢 모니터링 실행 중 (PID: $PID)"
            else
                echo "🔴 모니터링 중지됨 (PID 파일 존재하나 프로세스 없음)"
                rm "$SCRIPT_DIR/monitor.pid"
            fi
        else
            echo "🔴 모니터링 중지됨"
        fi
        ;;

    logs)
        if [ -f "$SCRIPT_DIR/monitor.log" ]; then
            tail -f "$SCRIPT_DIR/monitor.log"
        else
            echo "ℹ️  로그 파일이 없습니다"
        fi
        ;;

    review)
        echo "🔍 즉시 리뷰 실행..."
        cd "$SCRIPT_DIR"
        python3 frontend_reviewer.py
        ;;

    continue)
        shift
        MESSAGE="$*"
        if [ -z "$MESSAGE" ]; then
            MESSAGE="개선 작업 완료"
        fi
        echo "🔄 개선 작업 완료 알림 생성..."
        echo "$MESSAGE" > /home/harvis/zed/.continue
        echo "✅ 알림 생성됨. 모니터가 1분 내에 자동으로 재테스트를 수행합니다."
        echo "📝 메시지: $MESSAGE"
        ;;

    show-review)
        if [ -f /home/harvis/zed/.review ]; then
            cat /home/harvis/zed/.review
        else
            echo "ℹ️  리뷰 파일이 없습니다"
        fi
        ;;

    install-service)
        echo "📦 systemd 서비스 설치..."
        sudo cp "$SERVICE_FILE" /etc/systemd/system/
        sudo systemctl daemon-reload
        sudo systemctl enable $SERVICE_NAME
        echo "✅ 서비스 설치 완료"
        echo "   시작: sudo systemctl start $SERVICE_NAME"
        echo "   상태: sudo systemctl status $SERVICE_NAME"
        echo "   로그: sudo journalctl -u $SERVICE_NAME -f"
        ;;

    *)
        echo "Frontend Monitor 제어 스크립트"
        echo ""
        echo "사용법: $0 {start|stop|status|logs|review|continue|show-review|install-service}"
        echo ""
        echo "명령어:"
        echo "  start                      - 모니터링 시작 (백그라운드)"
        echo "  stop                       - 모니터링 중지"
        echo "  status                     - 모니터링 상태 확인"
        echo "  logs                       - 로그 실시간 확인"
        echo "  review                     - 즉시 리뷰 실행"
        echo "  continue [메시지]          - 개선 완료 알림 (재테스트 트리거)"
        echo "  show-review                - 최신 리뷰 내용 확인"
        echo "  install-service            - systemd 서비스로 설치"
        echo ""
        echo "워크플로우:"
        echo "  1. 모니터가 서비스를 테스트하고 .review 파일에 결과 저장"
        echo "  2. Claude Code가 .review 파일을 읽고 이슈 수정"
        echo "  3. 수정 완료 후 './control.sh continue 수정내용' 실행"
        echo "  4. 모니터가 1분 내에 .continue 파일을 감지하고 재테스트"
        exit 1
        ;;
esac

exit 0
