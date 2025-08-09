#!/bin/bash

# Dataproc Upgrade Platform Setup Script
# This script sets up the complete development environment

set -e

echo "🚀 Setting up Dataproc Upgrade Platform..."

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check if running on macOS or Linux
if [[ "$OSTYPE" == "darwin"* ]]; then
    PLATFORM="macos"
elif [[ "$OSTYPE" == "linux-gnu"* ]]; then
    PLATFORM="linux"
else
    print_error "Unsupported platform: $OSTYPE"
    exit 1
fi

print_status "Detected platform: $PLATFORM"

# Check for required tools
check_tool() {
    if command -v $1 &> /dev/null; then
        print_success "$1 is installed"
        return 0
    else
        print_warning "$1 is not installed"
        return 1
    fi
}

print_status "Checking for required tools..."

# Check for Node.js
if ! check_tool "node"; then
    print_error "Node.js is required. Please install Node.js 18+ from https://nodejs.org/"
    exit 1
fi

# Check for Python
if ! check_tool "python3"; then
    print_error "Python 3.9+ is required. Please install Python from https://python.org/"
    exit 1
fi

# Check for pnpm
if ! check_tool "pnpm"; then
    print_warning "pnpm not found. Installing pnpm..."
    npm install -g pnpm
    print_success "pnpm installed"
fi

# Check for Docker
if ! check_tool "docker"; then
    print_warning "Docker not found. Docker is recommended for database and Redis."
    print_status "You can install Docker from https://docker.com/"
fi

# Check for PostgreSQL
if ! check_tool "psql"; then
    print_warning "PostgreSQL not found. You can use Docker or install locally."
fi

print_status "Setting up frontend dependencies..."
cd "$(dirname "$0")"

# Install frontend dependencies
if [ -f "package.json" ]; then
    print_status "Installing frontend dependencies with pnpm..."
    pnpm install
    print_success "Frontend dependencies installed"
else
    print_error "package.json not found. Are you in the project root?"
    exit 1
fi

# Setup backend
print_status "Setting up backend environment..."
cd backend

# Create Python virtual environment
if [ ! -d "venv" ]; then
    print_status "Creating Python virtual environment..."
    python3 -m venv venv
    print_success "Virtual environment created"
fi

# Activate virtual environment and install dependencies
print_status "Installing Python dependencies..."
source venv/bin/activate

if [ -f "requirements.txt" ]; then
    pip install --upgrade pip
    pip install -r requirements.txt
    print_success "Python dependencies installed"
else
    print_error "requirements.txt not found in backend directory"
    exit 1
fi

cd ..

# Setup environment files
print_status "Setting up environment files..."

# Frontend environment
if [ ! -f ".env.local" ]; then
    print_status "Creating frontend environment file..."
    cat > .env.local << EOF
# Frontend Environment Configuration
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_APP_NAME=Dataproc Upgrade Platform
NEXT_PUBLIC_APP_VERSION=1.0.0
NEXT_PUBLIC_ENVIRONMENT=development
EOF
    print_success "Frontend .env.local created"
else
    print_warning ".env.local already exists"
fi

# Backend environment
if [ ! -f "backend/.env" ]; then
    print_status "Creating backend environment file..."
    cat > backend/.env << EOF
# Backend Environment Configuration
ENVIRONMENT=development
DEBUG=true

# Database Configuration
DATABASE_URL=postgresql://dataproc_user:dataproc_pass@localhost:5432/dataproc_platform
DATABASE_USER=dataproc_user
DATABASE_PASSWORD=dataproc_pass
DATABASE_NAME=dataproc_platform
DATABASE_HOST=localhost
DATABASE_PORT=5432

# Redis Configuration
REDIS_URL=redis://localhost:6379/0
REDIS_HOST=localhost
REDIS_PORT=6379

# JWT Configuration
JWT_SECRET=your-super-secret-jwt-key-change-in-production
JWT_ALGORITHM=HS256
JWT_EXPIRE_MINUTES=30

# BigQuery Configuration (optional)
BIGQUERY_PROJECT_ID=your-gcp-project-id
BIGQUERY_DATASET_ID=dataproc_clusters
BIGQUERY_TABLE_ID=cluster_inventory
BIGQUERY_CREDENTIALS_PATH=./credentials/bigquery-key.json

# Git Provider Configuration (optional)
GIT_PROVIDER=github
GIT_TOKEN=your-git-token
GIT_REPOSITORY=company/dataproc-configs
GIT_BASE_URL=https://api.github.com

# Email Configuration (optional)
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your-email@gmail.com
SMTP_PASSWORD=your-app-password
SMTP_FROM=your-email@gmail.com

# Slack Webhook (optional)
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/YOUR/WEBHOOK/URL
EOF
    print_success "Backend .env created"
else
    print_warning "backend/.env already exists"
fi

# Setup Docker Compose for development
print_status "Setting up development services..."

if command -v docker &> /dev/null && command -v docker-compose &> /dev/null; then
    print_status "Starting PostgreSQL and Redis with Docker Compose..."
    
    # Start only database and Redis for development
    docker-compose up -d postgres redis
    
    # Wait for PostgreSQL to be ready
    print_status "Waiting for PostgreSQL to be ready..."
    until docker-compose exec -T postgres pg_isready -U dataproc_user -d dataproc_platform; do
        sleep 2
    done
    
    print_success "PostgreSQL and Redis are running"
    
    # Run database setup
    print_status "Setting up database schema..."
    cd backend
    source venv/bin/activate
    
    # Run database migrations/setup (you'd need to implement this)
    python -c "
import asyncio
from app.core.database import engine, Base
async def setup_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print('Database tables created')
asyncio.run(setup_db())
" || print_warning "Database setup may need manual intervention"
    
    # Load seed data
    if [ -f "../database/seed_dataproc_data.sql" ]; then
        print_status "Loading seed data..."
        docker-compose exec -T postgres psql -U dataproc_user -d dataproc_platform -f - < ../database/seed_dataproc_data.sql
        print_success "Dataproc seed data loaded"
    fi
    
    if [ -f "../database/seed_users_roles.sql" ]; then
        print_status "Loading user and role seed data..."
        docker-compose exec -T postgres psql -U dataproc_user -d dataproc_platform -f - < ../database/seed_users_roles.sql
        print_success "User and role seed data loaded"
    fi
    
    cd ..
    
else
    print_warning "Docker not available. You'll need to set up PostgreSQL and Redis manually."
    print_status "PostgreSQL connection: postgresql://dataproc_user:dataproc_pass@localhost:5432/dataproc_platform"
    print_status "Redis connection: redis://localhost:6379/0"
fi

# Create development scripts
print_status "Creating development scripts..."

# Frontend dev script
cat > dev-frontend.sh << EOF
#!/bin/bash
echo "🚀 Starting frontend development server..."
pnpm dev
EOF
chmod +x dev-frontend.sh

# Backend dev script
cat > dev-backend.sh << EOF
#!/bin/bash
echo "🚀 Starting backend development server..."
cd backend
source venv/bin/activate
python main.py
EOF
chmod +x dev-backend.sh

# Full dev script
cat > dev-full.sh << EOF
#!/bin/bash
echo "🚀 Starting full development environment..."

# Start services if Docker is available
if command -v docker-compose &> /dev/null; then
    echo "Starting PostgreSQL and Redis..."
    docker-compose up -d postgres redis
fi

# Start backend in background
echo "Starting backend..."
cd backend
source venv/bin/activate
python main.py &
BACKEND_PID=\$!
cd ..

# Start frontend
echo "Starting frontend..."
pnpm dev &
FRONTEND_PID=\$!

# Handle cleanup
cleanup() {
    echo "Shutting down servers..."
    kill \$BACKEND_PID \$FRONTEND_PID 2>/dev/null
    exit
}

trap cleanup SIGINT SIGTERM

echo "✅ Development servers started!"
echo "Frontend: http://localhost:3000"
echo "Backend: http://localhost:8000"
echo "API Docs: http://localhost:8000/docs"
echo ""
echo "Press Ctrl+C to stop all servers"

wait
EOF
chmod +x dev-full.sh

print_success "Development scripts created"

# Create VS Code configuration
if [ ! -d ".vscode" ]; then
    print_status "Creating VS Code configuration..."
    mkdir -p .vscode
    
    # VS Code settings
    cat > .vscode/settings.json << EOF
{
    "python.defaultInterpreterPath": "./backend/venv/bin/python",
    "python.linting.enabled": true,
    "python.linting.pylintEnabled": true,
    "python.formatting.provider": "black",
    "typescript.preferences.importModuleSpecifier": "relative",
    "editor.formatOnSave": true,
    "editor.codeActionsOnSave": {
        "source.organizeImports": true
    },
    "files.exclude": {
        "**/node_modules": true,
        "**/venv": true,
        "**/__pycache__": true,
        "**/.next": true
    }
}
EOF

    # VS Code tasks
    cat > .vscode/tasks.json << EOF
{
    "version": "2.0.0",
    "tasks": [
        {
            "label": "Start Frontend Dev Server",
            "type": "shell",
            "command": "pnpm",
            "args": ["dev"],
            "group": "build",
            "presentation": {
                "echo": true,
                "reveal": "always",
                "focus": false,
                "panel": "new"
            },
            "isBackground": true
        },
        {
            "label": "Start Backend Dev Server",
            "type": "shell",
            "command": "./dev-backend.sh",
            "group": "build",
            "presentation": {
                "echo": true,
                "reveal": "always",
                "focus": false,
                "panel": "new"
            },
            "isBackground": true
        },
        {
            "label": "Start Full Dev Environment",
            "type": "shell",
            "command": "./dev-full.sh",
            "group": "build",
            "presentation": {
                "echo": true,
                "reveal": "always",
                "focus": false,
                "panel": "new"
            },
            "isBackground": true
        }
    ]
}
EOF

    # VS Code launch configuration
    cat > .vscode/launch.json << EOF
{
    "version": "0.2.0",
    "configurations": [
        {
            "name": "Debug Backend",
            "type": "python",
            "request": "launch",
            "program": "\${workspaceFolder}/backend/main.py",
            "console": "integratedTerminal",
            "cwd": "\${workspaceFolder}/backend",
            "env": {
                "PYTHONPATH": "\${workspaceFolder}/backend"
            }
        }
    ]
}
EOF

    print_success "VS Code configuration created"
fi

print_success "🎉 Setup complete!"
echo
print_status "=== Quick Start ==="
echo "1. Start development environment:"
echo "   ./dev-full.sh"
echo
echo "2. Or start services separately:"
echo "   Frontend: ./dev-frontend.sh"
echo "   Backend:  ./dev-backend.sh"
echo
echo "3. Access the application:"
echo "   Frontend: http://localhost:3000"
echo "   Backend:  http://localhost:8000"
echo "   API Docs: http://localhost:8000/docs"
echo
print_status "=== Default Credentials ==="
echo "Admin:    admin / admin123!"
echo "Operator: operator / operator123!"
echo "Viewer:   viewer / viewer123!"
echo
print_warning "Remember to change default passwords in production!"
echo
print_status "=== Next Steps ==="
echo "1. Configure your BigQuery and Git credentials in backend/.env"
echo "2. Review the documentation in docs/"
echo "3. Start building your Dataproc upgrade workflows!"
echo
print_success "Happy coding! 🚀"
