#!/bin/bash

# Fantasy Football Bot Docker Runner
# This script sets up and runs the bot in Docker with proper data persistence

set -e

echo "🤖 Fantasy Football Bot Docker Setup"
echo "=================================="

# Create data directory if it doesn't exist
if [ ! -d "data" ]; then
    echo "📁 Creating data directory..."
    mkdir -p data
fi

# Check if config.yaml exists
if [ ! -f "config.yaml" ]; then
    echo "❌ Error: config.yaml not found!"
    echo "Please make sure your config.yaml file is in the current directory."
    echo "It should contain your Discord bot token and Yahoo API credentials."
    exit 1
fi

echo "✅ Found config.yaml"

# Check if we're building for the first time
if [ "$1" = "build" ] || [ ! "$(docker images -q fantasy-football-bot 2> /dev/null)" ]; then
    echo "🔨 Building Docker image..."
    docker build -t fantasy-football-bot .
    echo "✅ Docker image built successfully"
fi

# Stop existing container if running
if [ "$(docker ps -q -f name=fantasy-football-bot)" ]; then
    echo "🛑 Stopping existing container..."
    docker stop fantasy-football-bot
fi

# Remove existing container if it exists
if [ "$(docker ps -aq -f name=fantasy-football-bot)" ]; then
    echo "🗑️  Removing existing container..."
    docker rm fantasy-football-bot
fi

# Run the container
echo "🚀 Starting Fantasy Football Bot container..."
docker run -d \
    --name fantasy-football-bot \
    --restart unless-stopped \
    -v "$(pwd)/data:/app/data" \
    -v "$(pwd)/config.yaml:/app/config.yaml:ro" \
    -e TZ="America/Los_Angeles" \
    fantasy-football-bot

echo "✅ Container started successfully!"
echo ""
echo "📊 Container Status:"
docker ps --filter name=fantasy-football-bot --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"

echo ""
echo "📋 Useful commands:"
echo "  View logs:           docker logs -f fantasy-football-bot"
echo "  Stop bot:            docker stop fantasy-football-bot"
echo "  Start bot:           docker start fantasy-football-bot"
echo "  Remove container:    docker rm fantasy-football-bot"
echo "  Rebuild:             ./run-docker.sh build"
echo ""
echo "📁 Data is persisted in: $(pwd)/data"
echo "🔧 Config file: $(pwd)/config.yaml"
