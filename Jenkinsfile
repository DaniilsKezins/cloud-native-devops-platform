
pipeline {
    agent any

    options {
        timestamps()
    }

    stages {

        stage('Checkout') {
            steps {
                checkout scm
            }
        }

        stage('Install Dependencies') {
            steps {
                sh '''
                    python3 -m venv .venv
                    .venv/bin/python -m pip install --upgrade pip
                    .venv/bin/python -m pip install -r requirements.txt
                    .venv/bin/python -m pip install ruff
                '''
            }
        }

        stage('Lint') {
            steps {
                sh '''
                    .venv/bin/ruff check app tests
                '''
            }
        }

        stage('Tests') {
            steps {
                sh '''
                    .venv/bin/python -m pytest -v
                '''
            }
        }

        stage('Build Docker Image') {
            steps {
                sh '''
                    docker build \
                        --file docker/Dockerfile \
                        --tag cloud-native-devops-platform:${BUILD_NUMBER} \
                        --tag cloud-native-devops-platform:latest \
                        .
                '''
            }
        }

        stage('Trivy Security Scan') {
            steps {
                sh '''
                    trivy image \
                        --scanners vuln \
                        --severity CRITICAL \
                        --ignore-unfixed \
                        --exit-code 1 \
                        cloud-native-devops-platform:${BUILD_NUMBER}
                '''
            }
        }


    }

    post {
        always {
            echo 'CI pipeline finished.'
        }

        success {
            echo 'All checks passed!'
        }

        failure {
            echo 'Pipeline failed. Check the logs.'
        }
    }
}
