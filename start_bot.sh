#!/bin/bash

# Timeline Forwarder Bot - Easy Launcher Script
# This script provides a simple way to start the bot with common configurations

set -e  # Exit on error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Script directory
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

# Print colored message
print_info() {
    echo -e "${BLUE}ℹ️  $1${NC}"
}

print_success() {
    echo -e "${GREEN}✅ $1${NC}"
}

print_error() {
    echo -e "${RED}❌ $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠️  $1${NC}"
}

# Print banner
print_banner() {
    echo ""
    echo "============================================================"
    echo "  Timeline Forwarder Bot for Telegram"
    echo "============================================================"
    echo ""
}

# Check if Python is installed
check_python() {
    if ! command -v python3 &> /dev/null; then
        print_error "Python 3 is not installed"
        echo "Please install Python 3.9 or higher"
        exit 1
    fi

    PYTHON_VERSION=$(python3 --version | cut -d' ' -f2)
    print_success "Python $PYTHON_VERSION found"
}

# Check if dependencies are installed
check_dependencies() {
    print_info "Checking dependencies..."

    if ! python3 -c "import telebot" 2>/dev/null; then
        print_warning "Dependencies not installed"
        echo ""
        read -p "Install dependencies now? (y/n) " -n 1 -r
        echo ""
        if [[ $REPLY =~ ^[Yy]$ ]]; then
            print_info "Installing dependencies..."
            pip3 install -r requirements.txt
            print_success "Dependencies installed"
        else
            print_error "Cannot run without dependencies"
            exit 1
        fi
    else
        print_success "Dependencies installed"
    fi
}

# Check if .env file exists
check_env_file() {
    if [ ! -f ".env" ]; then
        print_warning ".env file not found"
        echo ""

        if [ -f ".env.example" ]; then
            read -p "Create .env from .env.example? (y/n) " -n 1 -r
            echo ""
            if [[ $REPLY =~ ^[Yy]$ ]]; then
                cp .env.example .env
                print_success ".env file created"
                print_warning "Please edit .env with your credentials before continuing"
                echo ""
                read -p "Press Enter to open .env in editor (or Ctrl+C to exit)..."
                ${EDITOR:-nano} .env
            fi
        else
            print_error "No .env.example found to copy from"
            exit 1
        fi
    else
        print_success ".env file found"
    fi
}

# Run configuration test
run_test() {
    print_info "Running configuration test..."
    echo ""
    python3 test_config.py
    TEST_EXIT_CODE=$?
    echo ""

    if [ $TEST_EXIT_CODE -ne 0 ]; then
        print_error "Configuration test failed"
        read -p "Do you want to continue anyway? (y/n) " -n 1 -r
        echo ""
        if [[ ! $REPLY =~ ^[Yy]$ ]]; then
            exit 1
        fi
    fi
}

# Show platform selection menu
select_platform() {
    echo ""
    echo "Select platform to monitor:"
    echo "  1) Mastodon"
    echo "  2) Twitter/X (API v1.1)"
    echo "  3) Twitter/X (API v2)"
    echo "  4) Run configuration test only"
    echo "  5) Exit"
    echo ""

    while true; do
        read -p "Enter choice (1-5): " choice
        case $choice in
            1)
                PLATFORM="mastodon"
                TWITTER_API=""
                break
                ;;
            2)
                PLATFORM="twitter"
                TWITTER_API="--twitter-api v1"
                break
                ;;
            3)
                PLATFORM="twitter"
                TWITTER_API="--twitter-api v2"
                break
                ;;
            4)
                print_banner
                print_info "Running configuration test..."
                python3 test_config.py
                exit $?
                ;;
            5)
                print_info "Exiting..."
                exit 0
                ;;
            *)
                print_error "Invalid choice. Please enter 1-5."
                ;;
        esac
    done
}

# Get poll interval
get_poll_interval() {
    echo ""
    read -p "Poll interval in seconds (default: 60): " INTERVAL
    INTERVAL=${INTERVAL:-60}

    # Validate it's a number
    if ! [[ "$INTERVAL" =~ ^[0-9]+$ ]]; then
        print_warning "Invalid interval, using default (60)"
        INTERVAL=60
    fi

    if [ "$INTERVAL" -lt 30 ]; then
        print_warning "Interval less than 30s may hit rate limits"
    fi
}

# Ask about skipping existing posts
get_skip_existing() {
    echo ""
    echo "On first run, should the bot skip existing posts?"
    echo "  Yes = Only forward new posts (recommended, prevents flooding)"
    echo "  No  = Forward all existing posts from timeline (may flood chat)"
    echo ""

    while true; do
        read -p "Skip existing posts? (Y/n): " SKIP_CHOICE
        SKIP_CHOICE=${SKIP_CHOICE:-Y}
        case $SKIP_CHOICE in
            [Yy]*)
                SKIP_EXISTING_FLAG=""
                print_success "Will skip existing posts (recommended)"
                break
                ;;
            [Nn]*)
                SKIP_EXISTING_FLAG="--no-skip-existing"
                print_warning "Will forward ALL existing posts (may flood your chat!)"
                break
                ;;
            *)
                print_error "Please answer Y or N"
                ;;
        esac
    done
}

# Start the bot
start_bot() {
    print_banner

    # Load environment variables if using bash
    if [ -f ".env" ]; then
        set -a
        source .env
        set +a
        print_success "Loaded environment from .env"
    fi

    print_info "Starting bot..."
    print_info "Platform: $PLATFORM"
    print_info "Poll interval: ${INTERVAL}s"
    if [ -n "$SKIP_EXISTING_FLAG" ]; then
        print_info "Skip existing: No (will forward all posts)"
    else
        print_info "Skip existing: Yes (recommended)"
    fi
    echo ""
    print_info "Press Ctrl+C to stop the bot"
    echo ""
    echo "============================================================"
    echo ""

    # Build command
    CMD="python3 run_bot.py --platform $PLATFORM --interval $INTERVAL $TWITTER_API $SKIP_EXISTING_FLAG"

    # Run the bot
    exec $CMD
}

# Main script
main() {
    print_banner

    # Perform checks
    check_python
    check_dependencies
    check_env_file

    # Ask if user wants to run test
    echo ""
    read -p "Run configuration test before starting? (recommended) (y/n) " -n 1 -r
    echo ""
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        run_test
    fi

    # Platform selection
    select_platform

    # Get poll interval
    get_poll_interval

    # Ask about skipping existing posts
    get_skip_existing

    # Start the bot
    start_bot
}

# Handle Ctrl+C
trap 'echo ""; print_info "Bot stopped by user"; exit 0' INT

# Parse command line arguments
if [ "$1" == "--help" ] || [ "$1" == "-h" ]; then
    print_banner
    echo "Usage: $0 [options]"
    echo ""
    echo "This script provides an interactive way to start the Timeline Forwarder Bot."
    echo ""
    echo "Options:"
    echo "  --help, -h        Show this help message"
    echo "  --test            Run configuration test only"
    echo "  --mastodon        Start with Mastodon (skip menu)"
    echo "  --twitter         Start with Twitter v1.1 (skip menu)"
    echo "  --twitter-v2      Start with Twitter v2 (skip menu)"
    echo ""
    echo "Without options, the script will guide you through setup interactively."
    echo ""
    exit 0
elif [ "$1" == "--test" ]; then
    print_banner
    check_python
    check_dependencies
    check_env_file
    python3 test_config.py
    exit $?
elif [ "$1" == "--mastodon" ]; then
    PLATFORM="mastodon"
    TWITTER_API=""
    INTERVAL=${2:-60}
    SKIP_EXISTING_FLAG=""
    print_banner
    check_python
    check_dependencies
    check_env_file
    start_bot
elif [ "$1" == "--twitter" ]; then
    PLATFORM="twitter"
    TWITTER_API="--twitter-api v1"
    INTERVAL=${2:-60}
    SKIP_EXISTING_FLAG=""
    print_banner
    check_python
    check_dependencies
    check_env_file
    start_bot
elif [ "$1" == "--twitter-v2" ]; then
    PLATFORM="twitter"
    TWITTER_API="--twitter-api v2"
    INTERVAL=${2:-60}
    SKIP_EXISTING_FLAG=""
    print_banner
    check_python
    check_dependencies
    check_env_file
    start_bot
else
    # Interactive mode
    main
fi
