# Dataproc Upgrade Platform

A comprehensive, production-ready platform for automating Google Cloud Dataproc cluster upgrades with intelligent analysis, automated testing, and seamless deployment through pull request workflows.

## 🚀 Features

### Core Capabilities
- **Automated Discovery**: Discover Dataproc clusters via BigQuery integration with scheduled sync
- **Intelligent Analysis**: AI-powered compatibility analysis and upgrade recommendations
- **Pipeline Orchestration**: Automated end-to-end upgrade pipelines (analysis → transformation → validation → PR creation)
- **Role-Based Access Control**: Granular permissions for admin, operator, and viewer roles
- **Pull Request Automation**: Automatic PR creation with Terraform configurations and deployment scripts
- **Real-time Monitoring**: Live pipeline tracking with comprehensive logging and notifications

### Production Features
- **Multi-Provider Git Integration**: GitHub, GitLab, and Bitbucket support
- **Comprehensive Validation**: Configuration compatibility and breaking change detection
- **Audit Trail**: Complete audit logging for compliance and tracking
- **Scalable Architecture**: Microservices with Redis caching and async processing
- **Security First**: JWT authentication, role-based permissions, and secure credential management

## 🏗️ Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Frontend      │    │     Backend     │    │   BigQuery      │
│   (Next.js)     │◄──►│   (FastAPI)     │◄──►│   Integration   │
│                 │    │                 │    │                 │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         │              ┌─────────────────┐              │
         │              │   PostgreSQL    │              │
         └──────────────┤     Database    │──────────────┘
                        │                 │
                        └─────────────────┘
                                 │
                        ┌─────────────────┐
                        │      Redis      │
                        │   (Caching)     │
                        └─────────────────┘
```

## 🛠️ Technology Stack

### Frontend
- **Next.js 14** - React framework with App Router
- **TypeScript** - Type-safe development
- **Tailwind CSS** - Utility-first styling
- **shadcn/ui** - Modern component library
- **React Hook Form** - Form handling
- **Zustand** - State management

### Backend
- **FastAPI** - High-performance Python API framework
- **SQLAlchemy** - Database ORM with async support
- **PostgreSQL** - Primary database
- **Redis** - Caching and session storage
- **Celery** - Background task processing
- **Strawberry GraphQL** - GraphQL API layer

### Infrastructure
- **Docker** - Containerization
- **Docker Compose** - Development orchestration
- **NGINX** - Reverse proxy and load balancing
- **BigQuery** - Data warehouse integration
- **Git Providers** - GitHub/GitLab/Bitbucket integration

## 🚦 Quick Start

### Prerequisites
- **Node.js 18+** and **pnpm**
- **Python 3.9+** and **pip**
- **Docker** and **Docker Compose** (recommended)
- **PostgreSQL** and **Redis** (or use Docker)

### Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd dataproc-upgrade-platform
   ```

2. **Run the setup script**
   ```bash
   ./setup.sh
   ```
   
   This will:
   - Install all dependencies
   - Set up environment files
   - Start PostgreSQL and Redis
   - Load seed data
   - Create development scripts

3. **Start the development environment**
   ```bash
   ./dev-full.sh
   ```

4. **Access the application**
   - Frontend: http://localhost:3000
   - Backend API: http://localhost:8000
   - API Documentation: http://localhost:8000/docs

### Default Credentials
- **Admin**: `admin` / `admin123!`
- **Operator**: `operator` / `operator123!`
- **Viewer**: `viewer` / `viewer123!`

> ⚠️ **Security**: Change default passwords immediately in production!

## 📖 Usage Guide

### 1. Discovery and Analysis
- Navigate to **Discovery** to view available Dataproc clusters
- Filter by priority, project, or version
- Select clusters for upgrade analysis
- Review compatibility reports and recommendations

### 2. Automated Pipelines
- Start automated upgrade pipelines from the Discovery page
- Monitor progress in the **Pipelines** dashboard
- View detailed logs and status updates
- Receive notifications on completion

### 3. Manual Job Management
- Create individual upgrade jobs from the **Jobs** page
- Configure custom parameters and schedules
- Track execution status and results
- Review validation reports

### 4. Administration
- Access **Admin Dashboard** for system configuration
- Configure BigQuery sync and scheduling
- Manage job priorities and system settings
- Monitor pipeline statistics and performance

## 🔧 Configuration

### Environment Variables

#### Frontend (`.env.local`)
```env
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_APP_NAME=Dataproc Upgrade Platform
NEXT_PUBLIC_ENVIRONMENT=development
```

#### Backend (`backend/.env`)
```env
# Database
DATABASE_URL=postgresql://user:pass@localhost:5432/dataproc_platform

# BigQuery Integration
BIGQUERY_PROJECT_ID=your-gcp-project
BIGQUERY_DATASET_ID=dataproc_clusters
BIGQUERY_CREDENTIALS_PATH=./credentials/bigquery-key.json

# Git Provider
GIT_PROVIDER=github
GIT_TOKEN=your-git-token
GIT_REPOSITORY=company/dataproc-configs

# Security
JWT_SECRET=your-super-secret-key
```

### BigQuery Setup
1. Create a BigQuery dataset with cluster inventory
2. Set up service account credentials
3. Configure the dataset schema:
   ```sql
   CREATE TABLE `project.dataset.cluster_inventory` (
     cluster_id STRING,
     cluster_name STRING,
     project_id STRING,
     region STRING,
     dataproc_version STRING,
     status STRING,
     created_at TIMESTAMP
   );
   ```

### Git Provider Setup
1. Create a personal access token with repo permissions
2. Set up a repository for Terraform configurations
3. Configure webhook endpoints for automated notifications

## 🔐 Security & Permissions

### Role-Based Access Control
- **Admin**: Full system access and configuration
- **Operator**: Job management and execution
- **Viewer**: Read-only access to dashboards
- **Auditor**: Audit logs and compliance reports

### Permission System
```typescript
// Example permission checks
'admin.pipelines.manage'    // Manage upgrade pipelines
'jobs.create'              // Create upgrade jobs
'discovery.refresh'        // Refresh cluster data
'analytics.export'         // Export analytics data
```

### Security Features
- JWT-based authentication with refresh tokens
- Role-based route protection
- Audit logging for all actions
- Secure credential storage
- Rate limiting and CORS protection

## 📊 Monitoring & Analytics

### Pipeline Monitoring
- Real-time pipeline status and progress
- Detailed execution logs and error tracking
- Performance metrics and success rates
- Automated alerting and notifications

### Analytics Dashboard
- Cluster upgrade trends and patterns
- Cost impact analysis and savings
- Team productivity metrics
- Compliance and audit reports

## 🔄 API Reference

### Authentication
```bash
# Login
POST /auth/login
{
  "username": "admin",
  "password": "admin123!"
}

# Get current user
GET /auth/me
Authorization: Bearer <token>
```

### Discovery
```bash
# Get upgrade candidates
GET /discovery/candidates?priority=high&limit=50

# Create jobs from clusters
POST /discovery/create-jobs
{
  "cluster_ids": ["cluster-1", "cluster-2"],
  "job_type": "analysis"
}
```

### Pipelines
```bash
# Start pipeline
POST /pipelines/start
{
  "cluster_ids": ["cluster-1"],
  "pipeline_type": "full",
  "auto_proceed": true
}

# Get pipeline status
GET /pipelines/{pipeline_id}/status
```

## 🧪 Testing

### Frontend Testing
```bash
pnpm test              # Run unit tests
pnpm test:e2e          # Run end-to-end tests
pnpm test:coverage     # Generate coverage report
```

### Backend Testing
```bash
cd backend
source venv/bin/activate
pytest                 # Run all tests
pytest --cov          # Generate coverage report
```

## 📦 Deployment

### Production Deployment
1. **Environment Setup**
   ```bash
   # Production environment variables
   ENVIRONMENT=production
   DEBUG=false
   JWT_SECRET=<secure-random-key>
   DATABASE_URL=<production-db-url>
   ```

2. **Docker Deployment**
   ```bash
   docker-compose -f docker-compose.prod.yml up -d
   ```

3. **Database Migration**
   ```bash
   # Run migrations
   alembic upgrade head
   
   # Load production seed data
   psql -f database/seed_users_roles.sql
   ```

### Kubernetes Deployment
- Helm charts available in `/k8s` directory
- Supports horizontal pod autoscaling
- Includes monitoring and logging configurations

## 🤝 Contributing

### Development Workflow
1. Fork the repository
2. Create a feature branch
3. Make your changes with tests
4. Run the test suite
5. Submit a pull request

### Code Standards
- **TypeScript**: Strict mode enabled
- **Python**: PEP 8 compliance with Black formatting
- **Testing**: Minimum 80% code coverage
- **Documentation**: Comprehensive inline documentation

## 📝 License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.

## 🆘 Support

### Documentation
- [User Manual](docs/user-manual.md)
- [API Documentation](http://localhost:8000/docs)
- [Architecture Guide](docs/architecture.md)
- [Deployment Guide](docs/deployment.md)

### Getting Help
- Create an issue for bugs or feature requests
- Check existing issues for known problems
- Review the troubleshooting guide in `/docs`

### Troubleshooting
Common issues and solutions:

1. **Database Connection Issues**
   ```bash
   # Check PostgreSQL status
   docker-compose ps postgres
   
   # Reset database
   docker-compose down postgres
   docker-compose up -d postgres
   ```

2. **Frontend Build Issues**
   ```bash
   # Clear Next.js cache
   rm -rf .next
   pnpm build
   ```

3. **Backend API Issues**
   ```bash
   # Check backend logs
   docker-compose logs backend
   
   # Restart backend
   docker-compose restart backend
   ```

---

**Built with ❤️ for efficient Dataproc cluster management**
