#!/bin/bash

# Exit immediately if a command exits with a non-zero status
set -e

echo "Creating working directories..."
mkdir -p "$HOME/.gemini/antigravity/scratch/podcast_downloader"
mkdir -p "$HOME/podcasts"

echo "Installing Python dependencies..."
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" &> /dev/null && pwd )"
if [ -f "$SCRIPT_DIR/requirements.txt" ]; then
    pip install -r "$SCRIPT_DIR/requirements.txt" --break-system-packages
else
    echo "Error: requirements.txt not found!"
    exit 1
fi

echo "Setup completed successfully."
echo ""
echo "To start the Podcast Downloader Web UI, run the following command:"
echo "  python3 app.py"
echo "Then open your web browser at:"
echo "  http://localhost:5000"
