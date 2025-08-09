# 🚀 Local Deployment Guide

## **System Requirements**

- Docker & Docker Compose
- macOS/Linux/Windows with WSL2
- 8GB+ RAM recommended
- 10GB+ free disk space

## **Quick Start (5 Minutes)**

### **1. Clone & Navigate**
```bash
cd /Users/pkrishna/Documents/projects/data-proc-upgrades-v0
```

### **2. Environment Setup**
```bash
# Check if .env exists and update API keys (optional for basic functionality)
cp backend/.env.example backend/.env  # If .env doesn't exist
```

### **3. Start Services**
```bash
# Option A: Using Make (recommended)
make up

# Option B: Using Docker Compose directly
docker-compose up -d
```

### **4. Initialize Database**
```bash
# Wait for services to start (30 seconds), then:
make migrate
```

### **5. Access Platform**
- **Frontend**: http://localhost:80
- **API Documentation**: http://localhost:8000/docs
- **GraphQL Playground**: http://localhost:8000/graphql
- **Database Admin**: http://localhost:5050 (admin@dataproc.com / admin)

## **Detailed Setup**

### **Step 1: Pre-deployment Checks**

```bash
# Verify Docker is running
docker --version
docker-compose --version

# Check available resources
docker system df
```

### **Step 2: Configuration**

#### **Backend Configuration (`backend/.env`)**
```bash
# Essential settings (defaults work for local development)
DATABASE_URL=postgresql://dataproc_user:dataproc_pass@postgres:5432/dataproc_db
REDIS_URL=redis://redis:6379/0
JWT_SECRET=your-super-secret-jwt-key-change-in-production

# Optional: Real LLM API keys for AI features
OPENAI_API_KEY=sk-your-openai-key
ANTHROPIC_API_KEY=sk-ant-your-anthropic-key
GOOGLE_API_KEY=AIza-your-google-key
GROQ_API_KEY=gsk_your-groq-key
```

#### **Frontend Configuration**
The frontend is pre-configured for local development. No changes needed.

### **Step 3: Build & Deploy**

```bash
# Clean start (if you had issues before)
make clean

# Build all services
make build

# Start all services
make up

# Check logs
make logs
```

### **Step 4: Database Setup**

```bash
# Run migrations (creates all tables)
docker-compose exec api-gateway alembic upgrade head

# Optional: Seed with sample data
docker-compose exec api-gateway python -c "
import asyncio
from app.core.database import init_db
asyncio.run(init_db())
"

# Optional: Setup LLM configuration (if you have API keys)
docker-compose exec api-gateway python setup_llm_config.py
```

### **Step 5: Verification**

```bash
# Check all services are running
docker-compose ps

# Test backend health
curl http://localhost:8000/health/

# Test frontend
curl http://localhost:80

# Test database connection
docker-compose exec postgres psql -U dataproc_user -d dataproc_db -c "SELECT version();"
```

## **Service URLs**

| Service | URL | Purpose |
|---------|-----|---------|
| **Frontend** | http://localhost:80 | Main application UI |
| **API Gateway** | http://localhost:8000 | Backend API |
| **API Docs** | http://localhost:8000/docs | Interactive API documentation |
| **GraphQL** | http://localhost:8000/graphql | GraphQL playground |
| **PgAdmin** | http://localhost:5050 | Database administration |
| **Postgres** | localhost:5432 | Database (direct access) |
| **Redis** | localhost:6379 | Cache (direct access) |

## **Default Credentials**

| Service | Username | Password |
|---------|----------|----------|
| **Application** | admin@example.com | admin123 |
| **PgAdmin** | admin@dataproc.com | admin |
| **Database** | dataproc_user | dataproc_pass |

## **Development Mode**

```bash
# Start in development mode (with hot reload)
make dev

# View real-time logs
make logs

# Run backend tests
make test-backend

# Run frontend tests
make test-frontend
```

## **Troubleshooting**

### **Common Issues**

#### **Port Conflicts**
```bash
# Check what's using port 80/8000
lsof -i :80
lsof -i :8000

# Stop conflicting services or change ports in docker-compose.yml
```

#### **Database Connection Issues**
```bash
# Reset database
docker-compose down
docker volume rm dataproc-upgrade-platform_postgres_data
make up
make migrate
```

#### **Frontend Not Loading**
```bash
# Check frontend logs
docker-compose logs frontend

# Rebuild frontend
docker-compose build frontend
docker-compose up -d frontend
```

#### **Backend API Errors**
```bash
# Check backend logs
docker-compose logs api-gateway

# Restart backend
docker-compose restart api-gateway
```

### **Performance Issues**

```bash
# Check resource usage
docker stats

# If low on memory, stop other Docker containers
docker container prune

# Free up disk space
docker system prune -a
```

### **Network Issues**

```bash
# Reset Docker networks
docker-compose down
docker network prune
make up
```

## **Advanced Configuration**

### **Custom Database Settings**
```bash
# Edit docker-compose.yml to modify:
environment:
  - POSTGRES_DB=your_db_name
  - POSTGRES_USER=your_username
  - POSTGRES_PASSWORD=your_password
```

### **SSL/HTTPS Setup**
```bash
# Generate self-signed certificates
mkdir -p nginx/ssl
openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout nginx/ssl/server.key \
  -out nginx/ssl/server.crt

# Update nginx.conf for HTTPS
```

### **Production-like Setup**
```bash
# Use production compose file
make prod

# Or manually:
docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d
```

## **Data Persistence**

- **Database data**: Stored in `postgres_data` Docker volume
- **Redis data**: Stored in `redis_data` Docker volume
- **Application logs**: Available via `docker-compose logs`

To backup data:
```bash
# Backup database
docker-compose exec postgres pg_dump -U dataproc_user dataproc_db > backup.sql

# Restore database
docker-compose exec -T postgres psql -U dataproc_user dataproc_db < backup.sql
```

## **Stopping Services**

```bash
# Stop all services
make down

# Stop and remove all data
make clean

# Stop specific service
docker-compose stop frontend
```

## **Next Steps**

Once deployed locally:

1. **Access the Dashboard**: http://localhost:80
2. **Login**: Use admin@example.com / admin123
3. **Explore Features**:
   - Job Discovery & Management
   - Code Transformation (if LLM keys configured)
   - Validation & Testing
   - Approval Workflows
4. **Configure LLM APIs**: Add real API keys for full AI functionality
5. **Import Sample Data**: Use the discovery feature to add jobs

## **Support**

If you encounter issues:

1. Check the logs: `make logs`
2. Verify all services are running: `docker-compose ps`
3. Check resource usage: `docker stats`
4. Review this guide's troubleshooting section
5. Reset everything: `make clean && make up`

**The platform is now ready for local development and testing!** 🎉
