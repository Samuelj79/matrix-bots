#!/bin/bash
set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

print_status() { echo -e "${GREEN}[✓]${NC} $1"; }
print_warning() { echo -e "${YELLOW}[!]${NC} $1"; }
print_error() { echo -e "${RED}[✗]${NC} $1"; }

usage() {
    echo "Usage: $0 <bot-name> [install|uninstall|status]"
    echo ""
    echo "Bot names: jean, terry"
    echo "Actions: install (default), uninstall, status"
    echo ""
    echo "Examples:"
    echo "  $0 jean           # Install Jean bot as daemon"
    echo "  $0 terry install  # Install Terry bot as daemon"
    echo "  $0 jean uninstall # Remove Jean bot daemon"
    echo "  $0 terry status   # Check Terry bot status"
    exit 1
}

if [ "$EUID" -ne 0 ]; then
    print_error "Please run as root (sudo $0 $@)"
    exit 1
fi

BOT_NAME="${1:-}"
ACTION="${2:-install}"

if [ -z "$BOT_NAME" ]; then
    usage
fi

case "$BOT_NAME" in
    jean)
        SERVICE_NAME="jean-bot"
        BOT_PATH="/root/jean-matrix-bot-complete"
        ;;
    terry)
        SERVICE_NAME="terry-bot"
        BOT_PATH="/root/terry_bot_github"
        ;;
    *)
        print_error "Unknown bot: $BOT_NAME"
        usage
        ;;
esac

SERVICE_FILE="/etc/systemd/system/${SERVICE_NAME}.service"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

install_daemon() {
    echo ""
    echo "Installing $BOT_NAME bot as systemd daemon..."
    echo ""

    # Check if bot directory exists
    if [ ! -d "$BOT_PATH" ]; then
        print_error "Bot directory not found: $BOT_PATH"
        exit 1
    fi

    # Check if venv exists
    if [ ! -d "$BOT_PATH/venv" ]; then
        print_warning "Virtual environment not found. Running setup..."
        cd "$BOT_PATH"
        if [ -f "setup.sh" ]; then
            ./setup.sh
        else
            python3 -m venv venv
            source venv/bin/activate
            pip install -r requirements.txt
        fi
    fi

    # Create data and logs directories
    mkdir -p "$BOT_PATH/data" "$BOT_PATH/logs"
    print_status "Created data and logs directories"

    # Copy service file
    if [ -f "$SCRIPT_DIR/systemd/${SERVICE_NAME}.service" ]; then
        cp "$SCRIPT_DIR/systemd/${SERVICE_NAME}.service" "$SERVICE_FILE"
    else
        # Generate service file if not found
        cat > "$SERVICE_FILE" << EOF
[Unit]
Description=${BOT_NAME^} Matrix Bot - AI Chat Bot
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=root
Group=root
WorkingDirectory=$BOT_PATH
Environment=PATH=$BOT_PATH/venv/bin:/usr/local/bin:/usr/bin:/bin
ExecStart=$BOT_PATH/venv/bin/python -m ${BOT_NAME}.core.bot
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
EOF
    fi
    print_status "Service file installed: $SERVICE_FILE"

    # Reload systemd
    systemctl daemon-reload
    print_status "Systemd reloaded"

    # Enable service
    systemctl enable "$SERVICE_NAME"
    print_status "Service enabled (starts on boot)"

    # Start service
    systemctl start "$SERVICE_NAME"
    print_status "Service started"

    echo ""
    print_status "Installation complete!"
    echo ""
    echo "Useful commands:"
    echo "  sudo systemctl status $SERVICE_NAME   # Check status"
    echo "  sudo systemctl stop $SERVICE_NAME     # Stop bot"
    echo "  sudo systemctl restart $SERVICE_NAME  # Restart bot"
    echo "  sudo journalctl -u $SERVICE_NAME -f   # View logs"
    echo ""
}

uninstall_daemon() {
    echo ""
    echo "Uninstalling $BOT_NAME bot daemon..."
    echo ""

    if [ -f "$SERVICE_FILE" ]; then
        systemctl stop "$SERVICE_NAME" 2>/dev/null || true
        systemctl disable "$SERVICE_NAME" 2>/dev/null || true
        rm -f "$SERVICE_FILE"
        systemctl daemon-reload
        print_status "Service removed"
    else
        print_warning "Service file not found: $SERVICE_FILE"
    fi

    echo ""
    print_status "Uninstall complete!"
    echo ""
}

status_daemon() {
    echo ""
    echo "Status of $BOT_NAME bot..."
    echo ""
    
    if [ -f "$SERVICE_FILE" ]; then
        systemctl status "$SERVICE_NAME" --no-pager || true
    else
        print_error "Service not installed"
        exit 1
    fi
}

case "$ACTION" in
    install)
        install_daemon
        ;;
    uninstall)
        uninstall_daemon
        ;;
    status)
        status_daemon
        ;;
    *)
        print_error "Unknown action: $ACTION"
        usage
        ;;
esac
