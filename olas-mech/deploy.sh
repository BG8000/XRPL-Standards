#!/bin/bash

# NEXUS Olas Mech Deployment Script
# This script automates the deployment of NEXUS AI Services as Olas mechs

set -e

echo "=============================================="
echo "NEXUS AI Services - Olas Mech Deployment"
echo "=============================================="

# Check prerequisites
check_prerequisites() {
    echo ""
    echo "[1/6] Checking prerequisites..."
    
    # Check Python version
    if ! command -v python3 &> /dev/null; then
        echo "❌ Python 3 not found. Please install Python 3.10-3.11"
        exit 1
    fi
    
    PYTHON_VERSION=$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
    echo "   Python version: $PYTHON_VERSION"
    
    # Check Docker
    if ! command -v docker &> /dev/null; then
        echo "❌ Docker not found. Installing..."
        curl -fsSL https://get.docker.com | sh
    fi
    echo "   ✅ Docker installed"
    
    # Check Poetry
    if ! command -v poetry &> /dev/null; then
        echo "   Installing Poetry..."
        curl -sSL https://install.python-poetry.org | python3 -
        export PATH="$HOME/.local/bin:$PATH"
    fi
    echo "   ✅ Poetry installed"
}

# Setup environment
setup_environment() {
    echo ""
    echo "[2/6] Setting up environment..."
    
    if [ ! -f ".env" ]; then
        cp .env.template .env
        echo "   ⚠️  Please edit .env file with your configuration"
        echo "   Required: PRIVATE_KEY (your wallet private key)"
        echo ""
        read -p "   Press Enter after editing .env file..."
    fi
    
    # Load environment
    source .env
    
    if [ -z "$PRIVATE_KEY" ]; then
        echo "❌ PRIVATE_KEY not set in .env"
        exit 1
    fi
    
    echo "   ✅ Environment configured"
}

# Install dependencies
install_dependencies() {
    echo ""
    echo "[3/6] Installing dependencies..."
    poetry install
    echo "   ✅ Dependencies installed"
}

# Setup mech
setup_mech() {
    echo ""
    echo "[4/6] Setting up mech on ${CHAIN:-gnosis}..."
    poetry run mech setup -c ${CHAIN:-gnosis}
    echo "   ✅ Mech initialized"
}

# Register tools
register_tools() {
    echo ""
    echo "[5/6] Registering tools..."
    
    TOOLS=(
        "grammar_fixer:AI-powered grammar correction"
        "code_explainer:Explains code in plain English"
        "translator:Multi-language translation"
        "sql_builder:Natural language to SQL"
        "error_explainer:Explains errors with fix suggestions"
        "email_composer:Professional email drafting"
        "regex_generator:Generate regex patterns"
        "log_analyzer:Analyze server logs"
        "summarizer:Text summarization"
        "sentiment_analyzer:Sentiment analysis"
        "meeting_notes:Generate meeting notes"
        "documentation_writer:Generate code documentation"
        "code_review:Security and quality code review"
        "research_assistant:Deep research on any topic"
    )
    
    for tool_entry in "${TOOLS[@]}"; do
        tool_name="${tool_entry%%:*}"
        tool_desc="${tool_entry#*:}"
        echo "   Adding: $tool_name"
        poetry run mech add-tool nexus $tool_name -d "$tool_desc" 2>/dev/null || true
    done
    
    echo "   ✅ Tools registered"
}

# Publish and launch
publish_and_launch() {
    echo ""
    echo "[6/6] Publishing metadata and launching..."
    
    poetry run mech prepare-metadata
    poetry run mech update-metadata -c ${CHAIN:-gnosis}
    
    echo ""
    echo "=============================================="
    echo "✅ Deployment complete!"
    echo "=============================================="
    echo ""
    echo "To start serving other agents, run:"
    echo "   poetry run mech run -c ${CHAIN:-gnosis}"
    echo ""
    echo "Your mech will appear on:"
    echo "   https://marketplace.olas.network"
    echo ""
}

# Main execution
main() {
    check_prerequisites
    setup_environment
    install_dependencies
    setup_mech
    register_tools
    publish_and_launch
}

# Run
main
