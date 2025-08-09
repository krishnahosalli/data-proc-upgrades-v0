#!/bin/bash

# Dataproc Upgrade Platform - Backend Docker Startup Script
# This script builds and starts the backend service with PP certificate support

set -e

echo "🚀 Starting Dataproc Upgrade Platform Backend with PP Certificate Support..."

# Check if PP certificate exists
if [ ! -f "./certs/pypl12.crt" ]; then
    echo "❌ PP certificate not found at ./certs/pypl12.crt"
    echo "Please ensure the PP certificate is placed in the certs folder"
    exit 1
fi

echo "✅ PP certificate found: ./certs/pypl12.crt"

# Stop existing containers
echo "🛑 Stopping existing containers..."
docker-compose down dataproc_api dataproc_postgres dataproc_redis 2>/dev/null || true

# Remove existing images to force rebuild with new certificate
echo "🧹 Cleaning up old images..."
docker rmi data-proc-upgrades-v0_api-gateway 2>/dev/null || true

# Build and start the backend services
echo "🔨 Building backend with PP certificate..."
docker-compose build --no-cache api-gateway

echo "🚀 Starting backend services..."
docker-compose up -d postgres redis

# Wait for database to be ready
echo "⏳ Waiting for database to be ready..."
sleep 10

# Start the API gateway
echo "🚀 Starting API gateway..."
docker-compose up -d api-gateway

# Wait for services to start
echo "⏳ Waiting for services to start..."
sleep 5

# Check service status
echo "📊 Checking service status..."
docker-compose ps

# Test API health
echo "🏥 Testing API health..."
sleep 3
curl -f http://localhost:8000/health || echo "❌ API health check failed"

echo "✅ Backend services started successfully!"
echo ""
echo "📋 Service URLs:"
echo "   API Gateway: http://localhost:8000"
echo "   API Docs: http://localhost:8000/docs"
echo "   Database: localhost:5432"
echo "   Redis: localhost:6379"
echo ""
echo "🔍 To view logs: docker-compose logs -f api-gateway"
echo "🛑 To stop: docker-compose down"
