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
        string(name: 'shahrozeafaq5@gmail.com', defaultValue: '',
               description: 'Set your real recipient as the job default')
    }
    stages {
        stage('Code Linting') {
            steps {
                deleteDir()
                checkout scm
                sh 'mkdir -p reports'
                docker.image('python:3.12-slim-bookworm').inside {
                    sh '''
                        python -m venv /tmp/lint-env
                        /tmp/lint-env/bin/pip install ruff==0.11.11
                        rc=0
                        /tmp/lint-env/bin/ruff check app tests \\
                          --select E,F --ignore E501 > reports/lint.txt 2>&1 || rc=$?
                        cat reports/lint.txt
                        exit "$rc"
                    '''
                }
            }
        }
        stage('Code Build') {
            steps {
                sh 'docker build --target build -t campus-task-build:latest .'
            }
        }
        stage('Containerized Deployment') {
            steps {
                withCredentials([string(credentialsId: 'task-db-password',
                                         variable: 'DB_PASSWORD')]) {
                    sh '''
                        docker compose build web
                        docker compose up -d --wait --wait-timeout 120 db web
                        docker compose ps
                        docker run --rm --network host campus-task-tracker:latest python -c "import urllib.request; print(urllib.request.urlopen('http://127.0.0.1:8081/health').read().decode())"
                    '''
                }
            }
        }
        stage('Containerized Selenium Testing') {
            steps {
                withCredentials([string(credentialsId: 'task-db-password',
                                         variable: 'DB_PASSWORD')]) {
                    sh '''
                        export HOST_UID=$(id -u) HOST_GID=$(id -g)
                        docker compose build selenium
                        docker compose run --rm --no-deps selenium
                    '''
                }
            }
        }
    }
    post {
        always {
            script {
                // Early failures have no real Selenium XML. Record that explicitly.
                if (!fileExists('reports/report.xml')) {
                    sh 'mkdir -p reports'
                    writeFile file: 'reports/report.xml', text: '''<?xml version="1.0"?>
<testsuites><testsuite name="pipeline" tests="1" errors="1" failures="0" skipped="0" time="0">
<testcase classname="pipeline" name="selenium_not_completed" time="0">
<error message="Selenium did not produce a report">Check the Jenkins console; tests did not complete.</error>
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
