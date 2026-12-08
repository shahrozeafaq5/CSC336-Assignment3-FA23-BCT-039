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
        string(
            name: 'NOTIFY_EMAIL',
            defaultValue: 'shahrozeafaq5@gmail.com',
            description: 'Email notification recipient'
        )
    }
    stages {
        stage('Code Linting') {
            steps {
                deleteDir()
                checkout scm

                sh '''
                    mkdir -p reports

                    JENKINS_HOST_HOME=$(docker inspect jenkins --format '{{range .Mounts}}{{if eq .Destination "/var/jenkins_home"}}{{.Source}}{{end}}{{end}}')

                    test -n "$JENKINS_HOST_HOME"

                    HOST_WORKSPACE="$JENKINS_HOST_HOME/${WORKSPACE#/var/jenkins_home/}"

                    rc=0

                    docker run --rm \
                        -v "$HOST_WORKSPACE:/src:ro" \
                        -w /src \
                        python:3.12-slim-bookworm \
                        sh -c 'pip install ruff==0.11.11 && ruff check app tests --no-cache --select E,F --ignore E501' \
                        > reports/lint.txt 2>&1 || rc=$?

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
stage('Containerized Selenium Testing') {
    steps {
        withCredentials([string(
            credentialsId: 'task-db-password',
            variable: 'DB_PASSWORD'
        )]) {
            sh '''
                export HOST_UID=$(id -u)
                export HOST_GID=$(id -g)

                JENKINS_HOST_HOME=$(docker inspect jenkins --format '{{range .Mounts}}{{if eq .Destination "/var/jenkins_home"}}{{.Source}}{{end}}{{end}}')

                test -n "$JENKINS_HOST_HOME"

                export REPORTS_HOST_PATH="$JENKINS_HOST_HOME/${WORKSPACE#/var/jenkins_home/}/reports"

                mkdir -p reports

                docker compose build selenium
                docker compose run --rm --no-deps selenium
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
