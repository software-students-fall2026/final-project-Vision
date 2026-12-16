[![ML Client CI/CD](https://github.com/software-students-fall2026/final-project-Vision/actions/workflows/ml-client.yml/badge.svg?branch=main)](https://github.com/software-students-fall2026/final-project-Vision/actions/workflows/ml-client.yml)
[![Web App CI/CD](https://github.com/software-students-fall2026/final-project-Vision/actions/workflows/web-app.yml/badge.svg?branch=main)](https://github.com/software-students-fall2026/final-project-Vision/actions/workflows/web-app.yml)

# Vision

## Description

Vision is a web application that detects whether images are AI-generated or human-created. Users can create accounts, upload images, view classification results and confidence scores, and edit or delete their uploaded images. The application uses a machine learning subsystem powered by a pretrained Hugging Face image-classification model.

## Teammates

- [Yihyun Nam](https://github.com/iindes)
- [Amitav Narayan](https://github.com/AmitavNarayan)
- [Robert Fang](https://github.com/rfang1224)
- [Sean Alliman](https://github.com/SeanA12)

## Docker Images

- **Web App:** [DockerHub](https://hub.docker.com/r/rf2789/vision-web-app)
- **ML Client:** [DockerHub – vision-ml-client](https://hub.docker.com/r/seana12/vision-ml-client)

## Setup and Running

## Live Deployment

Vision is hosted on a DigitalOcean Ubuntu Droplet using Docker Compose.

**Deployed Application:** http://192.241.177.147

The deployment consists of three containerized subsystems:
- Web Application
- ML Client
- MongoDB

## CI/CD Pipeline

Both custom subsystems have independent GitHub Actions workflows.

Each workflow:
- Builds its Docker image.
- Runs automated unit tests.
- Enforces a minimum of 80% code coverage.
- Publishes the Docker image to Docker Hub on pushes to main.
- Automatically deploys the updated container to DigitalOcean.

Deployment uses SSH authentication and GitHub Actions secrets. MongoDB and the ML client remain accessible only within theserver's internal Docker network.

The live deployment is intended for temporary demonstration. Use disposable test credentials and non-sensitive images because HTTPS is not configured.

### Prerequisites

- Git
- Docker
- Docker Compose

### 1. Clone the Repository

```bash
git clone https://github.com/software-students-fall2026/final-project-Vision.git
cd final-project-Vision
```

### 2. Configure Environment Variables

An env.example file with dummy values is included in the root of the repo

The web app must use the following environment variables

| Variable | Description |
|---|---|
| `MONGO_URI` | A connection string used to connect to the MongoDB database |
| `MONGO_DBNAME` | Name of the MongoDB database used to store application data and GridFS files |
| `SECRET_KEY` | A secret key used by Flask for user authentication |
| `ML_CLIENT_URL` | The base URL of the ML classification service used to analyze images |

Docker Compose configures these automatically. 

For local development outside Docker, create `web-app/.env`:

```env
MONGO_URI=mongodb://localhost:27017
MONGO_DBNAME=vision
SECRET_KEY=change-me
ML_CLIENT_URL=http://localhost:5002
```

Before deploying to production, replace `change-me` with a secure secret key.

### 3. Build and Run

From the repository root:

```bash
docker compose up --build
```

This starts three services:

- **MongoDB:** Database and image storage with GridFS.
- **ML Client:** Image classification service with confidence.
- **Web App:** Flask application for the Web App.

MongoDB data is persisted using the `mongo_data` Docker volume.

### 4. Initialize the Database

Run:

```bash
docker compose exec web-app python seed.py
```

Demo credentials:

- **Username:** `demo`
- **Password:** `demo1234`

### 5. Access the Application

Open:

http://localhost:5000

## Subsystems

### Web App

The Flask web application provides user registration, authentication, image uploads, image storage through GridFS, classification results, and image management.

**Dependencies:** Flask, Flask-Login, PyMongo, python-dotenv, requests, pytest, pytest-cov, mongomock.

**Port:** `5000`

### ML Client

The ML subsystem classifies images as AI-generated or human-created using the pretrained [Ateeqq/ai-vs-human-image-detector](https://huggingface.co/Ateeqq/ai-vs-human-image-detector) model.

The model is loaded using Hugging Face Transformers and initialized when the first classification request is received.

**Dependencies:** Transformers, PyTorch (CPU), Pillow, Flask, pytest, pytest-cov.

**Port:** `5002`

## Running Tests

Web App:

```bash
docker compose exec web-app pytest
```

ML Client:

```bash
docker compose run --rm ml-client python -m pytest tests/ --cov=classifier --cov=app --cov-report=term-missing
```
