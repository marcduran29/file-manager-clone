# 🚀 Google Drive Clone - Full Stack Technical Test

## ✅ Technologies Used

### Frontend
- **SvelteKit** - Modern web framework with SSR/SPA
- **TailwindCSS** - CSS framework for responsive styling
- **TypeScript** - Static typing for JavaScript
- **Vite** - Build tool and fast development

### Backend
- **FastAPI** - High-performance Python web framework
- **Pydantic** - Data validation and serialization
- **Python 3.x** - Primary programming language
- **JWT** - Authentication with JSON Web Tokens

### Database
- **MongoDB** - NoSQL database for metadata
- **Motor** - Asynchronous MongoDB driver for Python

### Storage
- **MinIO** - S3-compatible object storage
- **boto3** - AWS SDK client for Python

### Containers & Deployment
- **Docker** - Application containerization
- **Docker Compose** - Multi-container orchestration

## 📋 Steps to Deploy the Application

### 1. Prerequisites
```bash
# Install Docker and Docker Compose
# Windows: https://docs.docker.com/desktop/windows/
# Mac: https://docs.docker.com/desktop/mac/
# Linux: https://docs.docker.com/engine/install/

# Verify installation
docker --version
docker-compose --version
```

### 2. Clone the Repository
```bash
git clone <your-repository>
cd full_stack_test
```

### 3. Environment Variables Configuration
```bash
# The project already includes default configurations
# No additional configuration required for development
```

### 4. Deploy with Docker Compose
```bash
# Build and run all services
docker-compose up --build

# Run in background (optional)
docker-compose up -d --build
```

### 5. Access the Application
- **Frontend**: http://localhost:5173
- **Backend API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs
- **MinIO Console**: http://localhost:9001

### 6. Default Credentials
```
MinIO Console:
- Username: minioadmin
- Password: minioadmin123

MongoDB:
- Username: admin
- Password: password123

Application:
- Create new account or use any email/password
```

## 🔧 Local Development

### Frontend
```bash
cd frontend
npm install
npm run dev
```

### Backend
```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

### Additional Services
```bash
# MongoDB
docker run -d -p 27017:27017 --name mongodb mongo:7

# MinIO
docker run -d -p 9000:9000 -p 9001:9001 \
  -e MINIO_ROOT_USER=minioadmin \
  -e MINIO_ROOT_PASSWORD=minioadmin123 \
  minio/minio server /data --console-address ":9001"
```

## 📁 Project Structure
```
full_stack_test/
├── frontend/          # SvelteKit application
│   ├── src/
│   │   ├── lib/       # Components and utilities
│   │   └── routes/    # Application pages
│   ├── static/        # Static files
│   └── Dockerfile
├── backend/           # FastAPI application
│   ├── app/           # Application modules
│   ├── main.py        # Entry point
│   ├── requirements.txt
│   └── Dockerfile
├── data/              # MongoDB persistent data
├── docker-compose.yml # Multi-service configuration
└── README.md
```

## 🚀 Main Features

### File Management
- ✅ File upload with drag & drop
- ✅ File download
- ✅ File deletion
- ✅ Folder organization
- ✅ File and folder renaming

### Authentication
- ✅ User registration
- ✅ JWT login
- ✅ Route protection
- ✅ Persistent sessions

### User Interface
- ✅ Responsive design
- ✅ Professional theme
- ✅ Real-time notifications
- ✅ Administration panel

### Backend API
- ✅ REST API with FastAPI
- ✅ Automatic documentation (Swagger)
- ✅ Data validation
- ✅ Error handling

## 🛠️ Useful Commands

```bash
# Stop all services
docker-compose down

# View logs from specific service
docker-compose logs frontend
docker-compose logs backend

# Rebuild specific service
docker-compose up --build frontend

# Clean containers and volumes
docker-compose down -v
docker system prune
``