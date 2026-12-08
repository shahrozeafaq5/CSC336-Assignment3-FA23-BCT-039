pipeline {
    agent any
    options {
        skipDefaultCheckout(true)
        disableConcurrentBuilds()
        timestamps()
    }
    triggers { githubPush() }
    environment { COMPOSE_PROJECT_NAME = 'csc336-tasks' }
    parameters {
        string(name: 'NOTIFY_EMAIL', defaultValue: 'shahrozeafaq5@gmail.com',
               description: 'Email notification recipient')
    }
    stages {
        stage('Code Linting') {
            steps {
                deleteDir()
                checkout scm
                sh '''
                    mkdir -p reports
                    # Transfer the source through stdin rather than mounting a Jenkins path.
                    tar -cf reports/lint-source.tar app tests
                    rc=0
                    docker run --rm -i python:3.12-slim-bookworm sh -c 'mkdir -p /src && tar -xf - -C /src && cd /src && pip install --disable-pip-version-check ruff==0.11.11 && ruff check app tests --no-cache --select E,F --ignore E501' < reports/lint-source.tar > reports/lint.txt 2>&1 || rc=$?
                    rm -f reports/lint-source.tar
                    cat reports/lint.txt
                    exit "$rc"
                '''
            }
        }
        stage('Code Build') {
            steps {
                sh 'docker build --target build -t campus-task-build:latest .'
            }
        }
        stage('Containerized Deployment') {
            steps {
                withCredentials([string(credentialsId: 'task-db-password', variable: 'DB_PASSWORD')]) {
                    sh '''
                        docker compose build web
                        docker compose up -d --wait --wait-timeout 120 db web
                        docker compose ps
                        docker compose exec -T web python -c "import urllib.request; print(urllib.request.urlopen('http://127.0.0.1:8000/health').read().decode())"
                        docker run --rm --network host campus-task-tracker:latest python -c "import urllib.request; print(urllib.request.urlopen('http://127.0.0.1:8081/health').read().decode())"
                    '''
                }
            }
        }
        stage('Containerized Selenium Testing') {
            steps {
                withCredentials([string(credentialsId: 'task-db-password', variable: 'DB_PASSWORD')]) {
                    sh '''
                        export HOST_UID=$(id -u)
                        export HOST_GID=$(id -g)
                        mkdir -p reports
                        docker compose build selenium
                        TEST_CONTAINER="csc336-selenium-${BUILD_NUMBER}"
                        rc=0
                        # Keep the exited container until its reports have been copied.
                        docker compose run --name "$TEST_CONTAINER" --no-deps selenium || rc=$?
                        copy_rc=0
                        if docker container inspect "$TEST_CONTAINER" >/dev/null 2>&1; then
                            docker cp "$TEST_CONTAINER:/tmp/reports/." reports/ || copy_rc=$?
                            docker rm -f "$TEST_CONTAINER"
                        else
                            copy_rc=1
                        fi
                        ls -la reports
                        if [ "$rc" -ne 0 ]; then exit "$rc"; fi
                        if [ "$copy_rc" -ne 0 ]; then exit "$copy_rc"; fi
                        test -s reports/report.xml
                    '''
                }
            }
        }
    }
    post {
        always {
            script {
                if (!fileExists('reports/report.xml')) {
                    sh 'mkdir -p reports'
                    writeFile file: 'reports/report.xml', text: '''<?xml version="1.0"?>
<testsuites><testsuite name="pipeline" tests="1" errors="1" failures="0" skipped="0" time="0">
<testcase classname="pipeline" name="selenium_not_completed" time="0">
<error message="Selenium did not produce a report">Check Jenkins console; tests did not complete.</error>
</testcase></testsuite></testsuites>'''
                    currentBuild.result = 'FAILURE'
                }
                catchError(buildResult: 'FAILURE', stageResult: 'FAILURE') {
                    junit 'reports/report.xml'
                }
                catchError(buildResult: 'FAILURE', stageResult: 'FAILURE') {
                    archiveArtifacts artifacts: 'reports/**/*', fingerprint: true
                }
                def recipient = params.NOTIFY_EMAIL?.trim()
                if (!recipient) {
                    error 'Configure NOTIFY_EMAIL before running this pipeline.'
                }
                emailext to: recipient,
                    subject: "CSC336 Build #${env.BUILD_NUMBER}: ${currentBuild.currentResult}",
                    body: "Build: ${env.BUILD_NUMBER}\nStatus: ${currentBuild.currentResult}\nURL: ${env.BUILD_URL}",
                    attachmentsPattern: 'reports/report.xml'
            }
        }
    }
}
