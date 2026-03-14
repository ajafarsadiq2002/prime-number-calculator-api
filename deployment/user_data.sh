#!/bin/bash
# =============================================================
# EC2 Instance Startup Script - Prime Number Calculator API
# VCC Assignment 3 - Jafar Sadiq A (M25AI2113)
#
# This script is executed automatically when a new EC2 instance
# is launched by the auto-scaling module. It installs all
# required dependencies and starts the FastAPI application.
# =============================================================

set -e

echo "[USER_DATA] ================================================"
echo "[USER_DATA] Prime Number Calculator - EC2 Bootstrap Script"
echo "[USER_DATA] Starting instance configuration..."
echo "[USER_DATA] ================================================"

# Update system packages
echo "[USER_DATA] Updating system packages..."
sudo apt-get update -y
sudo apt-get upgrade -y

# Install Python 3 and essential tools
echo "[USER_DATA] Installing Python 3, pip, and git..."
sudo apt-get install -y python3 python3-pip python3-venv git curl

# Clone the project repository
echo "[USER_DATA] Cloning the Prime Number Calculator repository..."
git clone https://github.com/ajafarsadiq2002/prime-number-calculator-api.git /home/ubuntu/prime_calculator

# Navigate to the project directory
cd /home/ubuntu/prime_calculator

# Install Python dependencies
echo "[USER_DATA] Installing Python dependencies from requirements.txt..."
pip3 install -r requirements.txt

# Set ownership to ubuntu user
sudo chown -R ubuntu:ubuntu /home/ubuntu/prime_calculator

# Start the FastAPI application using Uvicorn
echo "[USER_DATA] Starting FastAPI application on port 8000..."
nohup uvicorn app.main:app --host 0.0.0.0 --port 8000 > /home/ubuntu/prime_calculator/server.log 2>&1 &

# Verify the server is running
sleep 5
if curl -s http://localhost:8000/ > /dev/null; then
    echo "[USER_DATA] FastAPI server is running successfully on port 8000."
else
    echo "[USER_DATA] WARNING: Server may not have started correctly. Check server.log."
fi

echo "[USER_DATA] ================================================"
echo "[USER_DATA] EC2 instance bootstrap complete."
echo "[USER_DATA] API available at: http://$(curl -s http://169.254.169.254/latest/meta-data/public-ipv4):8000"
echo "[USER_DATA] ================================================"
