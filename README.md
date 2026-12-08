# Campus Task Tracker — CSC336 Assignment 3

The app stores tasks in PostgreSQL (separate Docker container). Jenkins pulls the GitHub repository, lints Python, builds dependencies and the app, deploys web and database containers, runs Selenium in a separate container, publishes JUnit XML, archives results, and emails status and report on every completed build.

## EC2 setup (Ubuntu 24.04 x86_64)
1. Create an EC2 instance (t3.medium or similar; 20 GB storage). Restrict SSH and app port 8081 to your IP. Use Systems Manager or SSH to log in. Install Java 21 and Jenkins from the official LTS repository: https://www.jenkins.io/doc/book/installing/linux/ . Install Docker Engine and Compose plugin: https://docs.docker.com/engine/install/ubuntu/ .
2. Run `sudo usermod -aG docker jenkins && sudo systemctl restart jenkins`. Verify `sudo -u jenkins docker version` and `sudo -u jenkins docker compose version`. Docker group membership is root-equivalent; use only a dedicated lab host.
3. Access Jenkins securely via HTTPS reverse proxy (recommended) or SSH tunnel for setup. For webhooks, Jenkins must be reachable by GitHub via a public HTTPS URL, ideally exposing the webhook path and restricting admin access. Configure Git, Pipeline, Docker Pipeline, GitHub, JUnit, Email Extension, Credentials Binding, and Timestamper plugins.
4. Create a GitHub repository, copy this directory, edit `NOTIFY_EMAIL` default in Jenkinsfile to your actual recipient, then commit and push. Do not commit passwords. In Jenkins create Secret text credential `task-db-password` with a strong password. Keep this password consistent across builds with the persistent database volume.
5. New Item > Pipeline > Pipeline script from SCM > Git > repository URL > branch `*/main` > script path `Jenkinsfile`. If private, use Jenkins-managed Git credentials. Run Build Now once to register the trigger; check the job parameter default and set the recipient.
6. GitHub repository Settings > Webhooks > Add webhook. Payload URL `https://YOUR-JENKINS-HOST/github-webhook/`, content type `application/json`, push events. Set a webhook secret if supported by your Jenkins integration; use HTTPS and the GitHub plugin's documented webhook security configuration. Verify recent deliveries and trigger a new commit.
7. Manage Jenkins > System > Extended E-mail Notification: configure your SMTP host, port, TLS/SSL, sender and credentials. For Gmail, use smtp.gmail.com:587 with STARTTLS and an app password if supported by your account. Test SMTP delivery and ensure Jenkins Location URL is correct.
8. Review all five stages (email is a post action), the Test Result tab and archived `reports/report.xml`, `reports/lint.txt`, and PNG screenshots. Open `http://EC2-PUBLIC-IP:8081` from the allowed IP. Test a controlled failing test, verify failure email includes XML, and revert the test.

## Manual Docker run
```bash
read -rsp 'Database password: ' DB_PASSWORD; echo
export DB_PASSWORD HOST_UID=$(id -u) HOST_GID=$(id -g)
export COMPOSE_PROJECT_NAME=csc336-tasks
mkdir -p reports
docker compose build web selenium
docker compose up -d --wait db web
curl -f http://127.0.0.1:8081/health
docker compose run --rm --no-deps selenium
```
Stop services without deleting database data: `docker compose down` (with environment set). Do not use `down -v` unless deliberately deleting the lab database.

## Local evidence
`evidence/` contains genuine Chromium screenshots and logs from `tests/local_browser_check.py` using Playwright, FastAPI TestClient and SQLite. It uses an in-process fetch bridge because browser network navigation was restricted. Reproduce in an environment with Chromium at `/usr/bin/chromium`, Python, FastAPI, httpx and Playwright installed (`pip install fastapi httpx playwright`). This local harness is NOT the required containerized Selenium or PostgreSQL run. `python -m compileall -q app tests` and YAML parsing passed locally; Docker/Jenkins/SMTP/GitHub webhook were not executed. The pipeline generates an explicit error XML if Selenium never creates its own report; it is not a passing test report.
## Webhook verification
GitHub webhook reachability was verified with a redelivered ping (HTTP 200). A documentation-only commit is being used to verify the push trigger; see the matching GitHub delivery and Jenkins build history for the run outcome.
