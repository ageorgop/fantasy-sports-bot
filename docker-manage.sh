#!/bin/bash

# Fantasy Football Bot Docker Management Script
# Provides easy commands for managing the containerized bot

CONTAINER_NAME="fantasy-football-bot"
IMAGE_NAME="fantasy-football-bot"

show_help() {
    echo "🤖 Fantasy Football Bot Docker Management"
    echo "========================================"
    echo ""
    echo "Usage: $0 [COMMAND]"
    echo ""
    echo "Commands:"
    echo "  start        Start the bot container"
    echo "  stop         Stop the bot container"
    echo "  restart      Restart the bot container"
    echo "  logs         Show bot logs (real-time)"
    echo "  status       Show container status"
    echo "  shell        Open shell in running container"
    echo "  build        Rebuild the Docker image"
    echo "  clean        Remove container and image"
    echo "  backup       Backup database and logs"
    echo "  restore      Restore from backup"
    echo "  update       Pull latest code and rebuild"
    echo ""
    echo "Examples:"
    echo "  $0 logs           # View real-time logs"
    echo "  $0 restart        # Restart the bot"
    echo "  $0 backup         # Backup your data"
}

start_bot() {
    echo "🚀 Starting Fantasy Football Bot..."
    
    if [ "$(docker ps -q -f name=$CONTAINER_NAME)" ]; then
        echo "✅ Container is already running"
        return
    fi
    
    if [ "$(docker ps -aq -f name=$CONTAINER_NAME)" ]; then
        docker start $CONTAINER_NAME
    else
        echo "❌ Container doesn't exist. Run './run-docker.sh' first"
        exit 1
    fi
    
    echo "✅ Bot started successfully"
}

stop_bot() {
    echo "🛑 Stopping Fantasy Football Bot..."
    
    if [ "$(docker ps -q -f name=$CONTAINER_NAME)" ]; then
        docker stop $CONTAINER_NAME
        echo "✅ Bot stopped successfully"
    else
        echo "ℹ️  Container is not running"
    fi
}

restart_bot() {
    echo "🔄 Restarting Fantasy Football Bot..."
    stop_bot
    sleep 2
    start_bot
}

show_logs() {
    echo "📋 Showing bot logs (Ctrl+C to exit)..."
    docker logs -f $CONTAINER_NAME
}

show_status() {
    echo "📊 Container Status:"
    if [ "$(docker ps -aq -f name=$CONTAINER_NAME)" ]; then
        docker ps --filter name=$CONTAINER_NAME --format "table {{.Names}}\t{{.Status}}\t{{.CreatedAt}}"
        echo ""
        echo "💾 Data directory: $(pwd)/data"
        echo "🔧 Config file: $(pwd)/config.yaml"
        
        if [ -f "data/fantasy_bot.db" ]; then
            echo "🗄️  Database size: $(du -h data/fantasy_bot.db | cut -f1)"
        fi
        
        if [ -f "data/fantasy_bot.log" ]; then
            echo "📋 Log file size: $(du -h data/fantasy_bot.log | cut -f1)"
        fi
    else
        echo "❌ Container does not exist"
    fi
}

open_shell() {
    echo "🐚 Opening shell in container..."
    if [ "$(docker ps -q -f name=$CONTAINER_NAME)" ]; then
        docker exec -it $CONTAINER_NAME /bin/bash
    else
        echo "❌ Container is not running"
        exit 1
    fi
}

build_image() {
    echo "🔨 Building Docker image..."
    docker build -t $IMAGE_NAME .
    echo "✅ Image built successfully"
}

clean_all() {
    echo "🗑️  Cleaning up Docker resources..."
    
    read -p "This will remove the container and image. Continue? (y/N): " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        echo "❌ Cancelled"
        exit 1
    fi
    
    # Stop and remove container
    if [ "$(docker ps -q -f name=$CONTAINER_NAME)" ]; then
        docker stop $CONTAINER_NAME
    fi
    
    if [ "$(docker ps -aq -f name=$CONTAINER_NAME)" ]; then
        docker rm $CONTAINER_NAME
    fi
    
    # Remove image
    if [ "$(docker images -q $IMAGE_NAME)" ]; then
        docker rmi $IMAGE_NAME
    fi
    
    echo "✅ Cleanup completed"
    echo "ℹ️  Data directory preserved: $(pwd)/data"
}

backup_data() {
    echo "💾 Creating backup..."
    
    timestamp=$(date +"%Y%m%d_%H%M%S")
    backup_dir="backups"
    backup_file="fantasy_bot_backup_$timestamp.tar.gz"
    
    mkdir -p $backup_dir
    
    # Create backup of data directory and config
    tar -czf "$backup_dir/$backup_file" data config.yaml 2>/dev/null || true
    
    echo "✅ Backup created: $backup_dir/$backup_file"
    echo "📁 Backup size: $(du -h "$backup_dir/$backup_file" | cut -f1)"
}

restore_data() {
    echo "🔄 Restoring from backup..."
    
    if [ ! -d "backups" ]; then
        echo "❌ No backups directory found"
        exit 1
    fi
    
    echo "Available backups:"
    ls -la backups/*.tar.gz 2>/dev/null || { echo "❌ No backup files found"; exit 1; }
    
    read -p "Enter backup filename (from backups/): " backup_file
    
    if [ ! -f "backups/$backup_file" ]; then
        echo "❌ Backup file not found"
        exit 1
    fi
    
    read -p "This will overwrite current data. Continue? (y/N): " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        echo "❌ Cancelled"
        exit 1
    fi
    
    # Stop bot before restore
    stop_bot
    
    # Extract backup
    tar -xzf "backups/$backup_file"
    
    echo "✅ Restore completed"
    echo "🚀 Restart the bot to use restored data"
}

update_bot() {
    echo "🔄 Updating Fantasy Football Bot..."
    
    # Stop the bot
    stop_bot
    
    # Rebuild image
    build_image
    
    # Remove old container
    if [ "$(docker ps -aq -f name=$CONTAINER_NAME)" ]; then
        docker rm $CONTAINER_NAME
    fi
    
    # Start with new image
    ./run-docker.sh
    
    echo "✅ Update completed"
}

# Main script logic
case "$1" in
    "start")
        start_bot
        ;;
    "stop")
        stop_bot
        ;;
    "restart")
        restart_bot
        ;;
    "logs")
        show_logs
        ;;
    "status")
        show_status
        ;;
    "shell")
        open_shell
        ;;
    "build")
        build_image
        ;;
    "clean")
        clean_all
        ;;
    "backup")
        backup_data
        ;;
    "restore")
        restore_data
        ;;
    "update")
        update_bot
        ;;
    "help"|"--help"|"-h"|"")
        show_help
        ;;
    *)
        echo "❌ Unknown command: $1"
        echo "Run '$0 help' for usage information"
        exit 1
        ;;
esac
