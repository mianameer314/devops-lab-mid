# Containerised CI for the Assignment Submission Portal (Jenkins & Docker)

**Course:** DevOps for Cloud Computing (CSC418) — Lab Final Examination  
**Student:** Mian Ameer Muhammad (`FA23-BAI-021`)  
**Repository:** `https://github.com/mianameer314/devops-lab-mid`  

---

## 1. Overview
This project containerises the Assignment Submission Portal with persistent file storage (`DATA_DIR`), environment-configured port (`PORT`), and an automated **Jenkins + Docker** CI/CD pipeline triggered by GitHub Webhooks.

- **Application:** Flask portal (`app.py`) storing submissions in `$DATA_DIR/submissions.json` and listening on `0.0.0.0:$PORT`.
- **Tests:** `tests/test_portal.py` uses isolated `tempfile.mkdtemp` storage per test so real portal data is never modified.
- **Containerisation:** `Dockerfile`, `.dockerignore`, and `compose.yaml` with named volume `fa23-bai-021-portal-data` and Docker `healthcheck`.
- **CI/CD:** `Jenkinsfile` runs `Docker Check` -> `Build` -> `Test with Docker` -> `Test with Compose` -> `Push to Docker Hub` (Bonus) -> `Deploy` -> `Health Check` (Bonus), publishing JUnit XML results.

---

## 2. Method A: Run with Dockerfile (`docker build` / `docker run`)

```bash
# Build image
docker build -t mianameer314/devops-portal:manual .

# Start portal with named volume and published port
docker run -d --name portal-manual -p 5000:5000 -v fa23-bai-021-portal-data:/data mianameer314/devops-portal:manual

# Run automated tests inside container (uses isolated temp storage)
docker run --rm mianameer314/devops-portal:manual python -m pytest tests/test_portal.py -v

# Prove persistence across container replacement
docker rm -f portal-manual
docker run -d --name portal-manual -p 5000:5000 -v fa23-bai-021-portal-data:/data mianameer314/devops-portal:manual
```

---

## 3. Method B: Run with Docker Compose (`compose.yaml`)

```bash
# Build and start portal with named volume
docker compose up -d portal

# Run automated tests inside the Compose test service
docker compose run --rm test

# Prove persistence across Compose down/up
docker compose down
docker compose up -d portal
```

> **Note:** `docker compose down` stops and removes containers/networks while **keeping** the named volume (`fa23-bai-021-portal-data`). Running `docker compose down -v` would also delete named volumes and erase saved submissions.

---

## 4. Jenkins & GitHub Webhook Setup
1. Start Jenkins with Docker CLI + socket mounted (`LAB_TERMINAL/jenkins-setup/compose.yaml`).
2. Add Docker Hub credentials in Jenkins Credentials Store with ID **`dockerhub-creds`**.
3. Create a Pipeline job (`fa23-bai-021-final-pipeline`) -> **Pipeline script from SCM** -> Git (`https://github.com/mianameer314/devops-lab-mid.git`, branch `*/main`, script `Jenkinsfile`).
4. Enable **GitHub hook trigger for GITScm polling**.
5. Expose Jenkins port `8080` via tunnel (`npx localtunnel --port 8080`) and add `<tunnel-url>/github-webhook/` in GitHub **Settings -> Webhooks**.
