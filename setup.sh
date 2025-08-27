#!/bin/bash

echo "AWS Computer Vision Controller - Linux/macOS Setup"
echo "================================================="

# Check if running on macOS or Linux
if [[ "$OSTYPE" == "darwin"* ]]; then
    echo "Detected macOS"
    # Check if Homebrew is installed
    if ! command -v brew &> /dev/null; then
        echo "Homebrew not found. Please install Homebrew first:"
        echo "  /bin/bash -c \"\$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)\""
        exit 1
    fi
    
    # Install dependencies on macOS
    echo "Installing system dependencies with Homebrew..."
    brew install cmake pkg-config
    
elif [[ "$OSTYPE" == "linux-gnu"* ]]; then
    echo "Detected Linux"
    # Check if running as root
    if [[ $EUID -eq 0 ]]; then
        echo "Please run this script as a regular user, not root"
        exit 1
    fi
    
    # Install dependencies on Linux
    echo "Installing system dependencies with apt..."
    sudo apt-get update
    sudo apt-get install -y build-essential cmake pkg-config
    
else
    echo "Unsupported operating system: $OSTYPE"
    exit 1
fi

# Install Python dependencies
echo "Installing Python dependencies..."
pip3 install -r requirements.txt

# Install dlib (needed for face recognition)
echo "Installing dlib (this may take a few minutes)..."
pip3 install dlib

# Install face-recognition library
echo "Installing face-recognition library..."
pip3 install face-recognition

echo ""
echo "Setup complete!"
echo ""
echo "To run the application, execute:"
echo "  python3 app.py"
echo ""