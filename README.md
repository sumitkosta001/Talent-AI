# Talent-AI – AI-Powered Resume Screening & Recruitment Platform

Talent-AI is a full-stack recruitment platform designed to simplify resume processing, candidate management, and hiring workflows.

It provides separate experiences for candidates and recruiters, allowing candidates to upload resumes, manage profiles, explore job opportunities, and track applications, while recruiters can manage job postings, review applicants, and monitor recruitment progress.

The platform combines a **Next.js frontend**, **FastAPI backend**, **PostgreSQL database**, and document-processing and machine-learning components.

**Live Application:** https://talent-ai-theta-six.vercel.app


---

## Table of Contents

- [Features](#features)
- [Application Architecture](#application-architecture)
- [Repository Structure](#repository-structure)
- [Technology Stack](#technology-stack)
- [Resume Processing Workflow](#resume-processing-workflow)
- [Authentication and Security](#authentication-and-security)
- [Database and File Storage](#database-and-file-storage)
- [Deployment Architecture](#deployment-architecture)
- [Getting Started](#getting-started)
- [Environment Configuration](#environment-configuration)
- [Running the Application](#running-the-application)
- [Testing](#testing)
- [Future Enhancements](#future-enhancements)
- [Contributing](#contributing)
- [License](#license)
- [Authors](#authors)

---

## Features

### Candidate Portal

- User registration and authentication.
- Email verification workflow.
- Candidate profile management.
- Resume upload and management.
- PDF and DOCX resume processing.
- Resume processing status tracking.
- Job exploration and applications.
- Application status tracking.
- Application history.
- Offer acceptance and rejection workflows.
- Resume version history and restoration.

### Recruiter Portal

- Recruiter registration and authentication.
- Recruiter dashboard.
- Job posting management.
- Applicant management.
- Candidate profile and resume viewing.
- Application status management.
- Candidate shortlisting and recruitment workflows.
- Offer management.
- Recruitment-related notifications.

### Resume Processing

- PDF and DOCX document extraction.
- OCR-based text extraction for scanned documents.
- Text cleaning and normalization.
- Resume section identification.
- Extraction of sections such as:
  - Experience
  - Skills
  - Education
  - Projects
- Background document-processing workflow.
- Processing status management:
  - `UPLOADED`
  - `PROCESSING`
  - `PROCESSED`
  - `FAILED`
- Processing retry and error handling.
- Resume history and version management.

### Machine Learning and NLP

The project includes machine-learning and natural-language-processing components intended to support intelligent resume analysis and candidate matching.

Technologies and components include:

- Text preprocessing.
- NLP-based resume analysis.
- spaCy.
- Sentence Transformers.
- FAISS.
- Semantic text representations.
- Resume-job matching components.

Advanced matching and ranking capabilities are under development and should be distinguished from the currently available document-processing workflow.

### Authentication and Security

- JWT-based authentication.
- Role-based access control (RBAC).
- Candidate and recruiter access separation.
- Email verification.
- Protected API endpoints.
- Environment-based configuration.
- CORS configuration.
- Secure handling of uploaded documents.

---

## Application Architecture

Talent-AI follows a modular full-stack architecture with a separate frontend and backend.

```text
                    USER
                      |
                      v
              Next.js Frontend
                  (Vercel)
                      |
                      | REST API
                      v
               FastAPI Backend
                 (Render)
                      |
          +-----------+-----------+
          |           |           |
          v           v           v
      PostgreSQL   File Storage  Backend
        (Neon)     (Cloudflare   Modules
                      R2)
          |
          v
     Application Data
```

### Main Architectural Components

**1. Frontend**

The Next.js application provides the user interface for candidates and recruiters. It communicates with the backend through REST APIs.

**2. API Gateway / Backend**

The FastAPI application handles incoming requests, authentication, authorization, business logic, document processing, and database operations.

**3. Database**

PostgreSQL stores application data, user information, candidate profiles, job information, and application records.

**4. Object Storage**

Cloudflare R2 provides cloud-based object storage for uploaded resume documents through the MinIO-compatible SDK.

**5. Machine Learning Components**

Python-based NLP and document-processing components support resume extraction and the development of intelligent matching workflows.

---

## Repository Structure

```text

Talent-AI/
│
├── apps/
│   ├── frontend/
│   │   └── Next.js application
│   │
│   └── api-gateway/
│       └── FastAPI backend application
│
├── .github/
│   └── GitHub configuration and workflows
│
├── docker-compose.yml 
├── docker-compose.minio.yml
├── .env.example
├── .gitignore
├── LICENSE
└── README.md

``` 

---

## Technology Stack

### Frontend

| Technology | Purpose |
|---|---|
| Next.js 15 | Frontend framework |
| React 19 | UI development |
| TypeScript | Type safety |
| Tailwind CSS | Styling |
| shadcn/ui | UI components |
| React Hook Form | Form management |
| Zod | Schema validation |
| Axios | HTTP communication |

### Backend

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| FastAPI | REST API development |
| SQLAlchemy | Database ORM |
| Pydantic | Data validation and configuration |
| Alembic | Database schema migrations |
| JWT | Authentication |
| Uvicorn | ASGI application server |

### Database and Storage

| Technology | Purpose |
|---|---|
| PostgreSQL | Relational database |
| Neon | Managed PostgreSQL hosting |
| Cloudflare R2 | Cloud object storage |
| MinIO SDK | S3-compatible object storage client |

### AI and Document Processing

| Technology | Purpose |
|---|---|
| Python | Processing pipelines |
| Tesseract OCR | Scanned document text extraction |
| spaCy | NLP processing |
| Sentence Transformers | Text embeddings |
| FAISS | Vector similarity search |
| Pandas | Data processing |
| NumPy | Numerical operations |

### DevOps and Deployment

| Technology | Purpose |
|---|---|
| Docker | Containerization |
| Docker Compose | Local infrastructure orchestration |
| Git | Version control |
| GitHub | Source code hosting |
| Vercel | Frontend deployment |
| Render | Backend deployment |
| Neon | Managed database hosting |
| Cloudflare R2 | Resume object storage |

Docker Compose is provided for local supporting infrastructure. The currently deployed frontend and backend use Vercel and Render respectively.

---

## Resume Processing Workflow

Resume processing is one of the core components of Talent-AI.

The workflow converts uploaded documents into structured text that can be used by subsequent application and analysis components.

```text
             Resume Upload
                   |
                   v
             File Validation
                   |
                   v
          PDF / DOCX Extraction
                   |
                   v
             OCR Processing
                   |
                   v
           Text Preprocessing
                   |
                   v
          Resume Section Detection
                   |
          +--------+--------+
          |        |        |
          v        v        v
       Skills  Experience Education
          |        |        |
          +--------+--------+
                   |
                   v
          Structured Resume Data
                   |
                   v
          Database / Application
```

### Processing Status Lifecycle

```text
UPLOADED
    |
    v
PROCESSING
    |
    +-----------> PROCESSED
    |
    +-----------> FAILED
                      |
                      v
                    RETRY
```

The processing workflow maintains status information so that users and the application can track document-processing progress.

---

## Authentication and Authorization

Talent-AI uses JWT-based authentication and role-based access control.

```text
             User
               |
               v
         Registration /
             Login
               |
               v
       Credential Validation
               |
               v
        JWT Token Creation
               |
               v
       Authenticated Request
               |
               v
        Token Validation
               |
               v
        Role Authorization
               |
          +----+----+
          |         |
          v         v
       Candidate  Recruiter
       Dashboard  Dashboard
```

Protected backend endpoints validate authentication and authorization before allowing access to restricted resources.

---

## Database and File Storage

### PostgreSQL

PostgreSQL is used as the primary relational database.

It manages application information such as:

- User accounts.
- Candidate profiles.
- Recruiter information.
- Job postings.
- Applications.
- Recruitment workflow records.
- Resume metadata.
- Notifications and related application data.

SQLAlchemy provides database interaction, while Alembic manages version-controlled schema migrations.

### Resume Storage

Uploaded resume documents are stored using an object-storage integration.

The application uses the MinIO-compatible Python SDK to communicate with Cloudflare R2.

The storage layer supports operations such as:

- Uploading files.
- Retrieving stored files.
- Deleting files.
- Checking object existence.
- Generating presigned URLs.

---

## Deployment Architecture

Talent-AI is deployed using managed cloud services.

| Component | Platform | Responsibility |
|---|---|---|
| Frontend | Vercel | Next.js application |
| Backend | Render | FastAPI application |
| Database | Neon | PostgreSQL |
| File storage | Cloudflare R2 | Resume documents |
| Source control | GitHub | Version control |

### Production Request Flow

```text
Browser
   |
   v
Vercel
(Next.js Frontend)
   |
   | HTTPS API Requests
   v
Render
(FastAPI Backend)
   |
   +-------------------+
   |                   |
   v                   v
Neon PostgreSQL    Cloudflare R2
```

The frontend communicates with the backend through the configured API URL.

The backend connects independently to PostgreSQL and object storage using server-side environment variables.

---

## Getting Started

### Prerequisites

Install the following tools before running the application:

- Git
- Node.js and npm
- Python 3.11+
- PostgreSQL or Docker Desktop
- Tesseract OCR
- Docker Desktop (for local infrastructure)

### 1. Clone the Repository

```bash
git clone https://github.com/sumitkosta001/Talent-AI.git

cd Talent-AI
```

### 2. Start Local Infrastructure

The root Docker Compose configuration provides supporting services such as PostgreSQL, Redis, RabbitMQ, and MinIO.

Create a local environment file using `.env.example`, update the development credentials, and start the infrastructure:

```bash
docker compose up -d
```

Check running containers:

```bash
docker compose ps
```

To stop the containers:

```bash
docker compose down
```

The Compose infrastructure is intended for local development. It is not the same as the currently deployed production environment.

### 3. Configure the Backend

Navigate to the backend directory:

```bash
cd apps/api-gateway
```

Create and activate a Python virtual environment:

**Windows PowerShell**

```powershell
python -m venv .venv

.\.venv\Scripts\Activate.ps1
```

**Linux / macOS**

```bash
python3 -m venv .venv

source .venv/bin/activate
```

Install the backend dependencies:

```bash
pip install -r requirements.txt
```

Configure the backend environment variables before starting the application.

### 4. Run Database Migrations

From the backend directory, with the correct database configuration:

```bash
python -m alembic upgrade head
```

This applies the database schema migrations.

### 5. Start the Backend

```bash
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Backend API:

```text
http://localhost:8000
```

Interactive API documentation:

```text
http://localhost:8000/docs
```

### 6. Start the Frontend

Open another terminal and navigate to the repository root:

```bash
cd apps/frontend
```

Install frontend dependencies:

```bash
npm install
```

Configure the frontend environment variable:

```env
NEXT_PUBLIC_API_URL=http://localhost:8000
```

Start the development server:

```bash
npm run dev
```

Frontend:

```text
http://localhost:3000
```

---

## Environment Configuration

The application uses environment-based configuration to keep deployment-specific values outside the source code.

Typical configuration includes:

### Backend

- `DATABASE_URL`
- `SECRET_KEY`
- `JWT_SECRET`
- `ALLOWED_HOSTS`
- `MINIO_ENDPOINT`
- `MINIO_ACCESS_KEY`
- `MINIO_SECRET_KEY`
- `MINIO_BUCKET`
- `MINIO_SECURE`
- `MINIO_REGION`

### Frontend

- `NEXT_PUBLIC_API_URL`

Use appropriate development and production values.

**Important security guidelines:**

- Never commit `.env` files or production credentials.
- Never expose database passwords or storage credentials in frontend environment variables.
- Use strong, unique production secrets.
- Configure environment variables through the deployment platform.
- Rotate credentials immediately if they are exposed.

---

## Testing

The project includes automated tests for backend functionality and document-processing workflows.

### Backend Tests

From the backend directory:

```bash
python -m pytest
```

### Frontend Type Checking

From the frontend directory:

```bash
npx tsc --noEmit
```

### Frontend Production Build

```bash
npm run build
```

Run these checks after making changes to verify that the application remains functional.

---

## Future Enhancements

The following capabilities are planned for further development:

- Advanced semantic resume-job matching.
- FAISS-based candidate similarity search.
- Improved ATS scoring and ranking.
- Advanced candidate recommendation.
- Enhanced recruitment analytics.
- Interview scheduling.
- Calendar integration.
- Advanced notification workflows.
- Additional resume intelligence features.

These enhancements will be introduced progressively as the relevant components are implemented and integrated.

---

## Contributing

Contributions, suggestions, and bug reports are welcome.

1. Fork the repository.
2. Create a feature branch.

```bash
git checkout -b feature/your-feature
```

3. Commit your changes.

```bash
git commit -m "Add your feature"
```

4. Push your branch.

```bash
git push origin feature/your-feature
```

5. Open a Pull Request.

---

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.

---

## Authors

**Sumit Kosta**

GitHub: https://github.com/sumitkosta001

**Rutuparna Pradhan**

GitHub: https://github.com/rutu-parna

---

If you find this project useful, consider giving the repository a star!

**Repository:** https://github.com/sumitkosta001/Talent-AI

**Live Application:** https://talent-ai-theta-six.vercel.app