#!/bin/bash

# 🚀 Dataproc Upgrade Platform - Local Deployment Script
# This script sets up and deploys the platform in your local environment

set -e  # Exit on any error

echo "🚀 Dataproc Upgrade Platform - Local Deployment"
echo "=============================================="

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${GREEN}✅ $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠️  $1${NC}"
}

print_error() {
    echo -e "${RED}❌ $1${NC}"
}

# Check prerequisites
echo ""
echo "🔍 Checking prerequisites..."

# Check Docker
if ! command -v docker &> /dev/null; then
    print_error "Docker is not installed. Please install Docker first."
    exit 1
fi
print_status "Docker is installed"

# Check Docker Compose
if ! command -v docker-compose &> /dev/null; then
    print_error "Docker Compose is not installed. Please install Docker Compose first."
    exit 1
fi
print_status "Docker Compose is installed"

# Check if Docker is running
if ! docker info &> /dev/null; then
    print_error "Docker is not running. Please start Docker first."
    exit 1
fi
print_status "Docker is running"

# Check available resources
AVAILABLE_MEMORY=$(docker system df | grep "Total" | awk '{print $4}' || echo "Unknown")
print_status "Docker resources available: $AVAILABLE_MEMORY"

echo ""
echo "📂 Setting up environment..."

# Create .env file if it doesn't exist
if [ ! -f "backend/.env" ]; then
    print_warning ".env file not found. Creating from template..."
    cp backend/.env.example backend/.env
    print_status "Created backend/.env from template"
else
    print_status "backend/.env already exists"
fi

# Check if node_modules exists (for frontend)
if [ ! -d "node_modules" ]; then
    print_warning "node_modules not found. Will be created during Docker build."
fi

echo ""
echo "🛠️  Building and starting services..."

# Stop any existing services
print_status "Stopping any existing services..."
docker-compose down &> /dev/null || true

# Clean up orphaned containers
print_status "Cleaning up orphaned containers..."
docker-compose down --remove-orphans &> /dev/null || true

# Build services
print_status "Building Docker images..."
if docker-compose build; then
    print_status "Docker images built successfully"
else
    print_error "Failed to build Docker images"
    exit 1
fi

# Start services
print_status "Starting services..."
if docker-compose up -d; then
    print_status "Services started successfully"
else
    print_error "Failed to start services"
    exit 1
fi

echo ""
echo "⏳ Waiting for services to be ready..."

# Wait for database to be ready
print_status "Waiting for database to be ready..."
for i in {1..30}; do
    if docker-compose exec -T postgres pg_isready -U dataproc_user &> /dev/null; then
        print_status "Database is ready"
        break
    fi
    if [ $i -eq 30 ]; then
        print_error "Database failed to start within 30 seconds"
        exit 1
    fi
    sleep 1
done

# Wait for API to be ready
print_status "Waiting for API to be ready..."
for i in {1..30}; do
    if curl -s http://localhost:8000/health/ &> /dev/null; then
        print_status "API is ready"
        break
    fi
    if [ $i -eq 30 ]; then
        print_error "API failed to start within 30 seconds"
        exit 1
    fi
    sleep 1
done

echo ""
echo "🗄️  Setting up database..."

# Run migrations
print_status "Running database migrations..."
if docker-compose exec -T api-gateway alembic upgrade head; then
    print_status "Database migrations completed"
else
    print_error "Database migrations failed"
    exit 1
fi

# Initialize sample data
print_status "Initializing sample data..."
docker-compose exec -T api-gateway python -c "
import asyncio
import sys
import os
sys.path.append('/app')

async def init_sample_data():
    try:
        from app.core.database import async_session
        from app.models.user import User
        from app.models.role import Role
        from app.core.security import get_password_hash
        
        async with async_session() as session:
            # Check if admin user exists
            admin_user = await session.get(User, 1)
            if not admin_user:
                # Create admin role
                admin_role = Role(name='admin', description='Administrator role')
                session.add(admin_role)
                await session.flush()
                
                # Create admin user
                admin_user = User(
                    email='admin@example.com',
                    username='admin',
                    hashed_password=get_password_hash('admin123'),
                    is_active=True,
                    role_id=admin_role.id
                )
                session.add(admin_user)
                await session.commit()
                print('✅ Admin user created: admin@example.com / admin123')
            else:
                print('✅ Admin user already exists')
                
    except Exception as e:
        print(f'⚠️  Sample data initialization skipped: {e}')

asyncio.run(init_sample_data())
" 2>/dev/null || print_warning "Sample data initialization skipped (tables may not exist yet)"

echo ""
echo "🔧 Checking service status..."

# Check all services
docker-compose ps

echo ""
echo "🎉 Deployment completed successfully!"
echo ""
echo "📍 Access URLs:"
echo "   Frontend:        http://localhost:80"
echo "   API Documentation: http://localhost:8000/docs"
echo "   GraphQL Playground: http://localhost:8000/graphql"
echo "   Database Admin:  http://localhost:5050"
echo ""
echo "🔑 Default Credentials:"
echo "   Application:     admin@example.com / admin123"
echo "   Database Admin:  admin@dataproc.com / admin"
echo ""
echo "📋 Useful Commands:"
echo "   View logs:       docker-compose logs -f"
echo "   Stop services:   docker-compose down"
echo "   Restart:         docker-compose restart"
echo ""
echo "🔍 Troubleshooting:"
echo "   If issues occur, check: ./DEPLOYMENT.md"
echo "   View service logs: make logs"
echo "   Reset everything: make clean && ./deploy.sh"
echo ""

# Final health check
print_status "Performing final health check..."
if curl -s http://localhost:80 &> /dev/null; then
    print_status "Frontend is responding"
else
    print_warning "Frontend may still be starting up"
fi

if curl -s http://localhost:8000/health/ &> /dev/null; then
    print_status "Backend is responding"
else
    print_warning "Backend may still be starting up"
fi

echo ""
echo "🚀 Ready for use! Open http://localhost:80 in your browser."
echo ""
