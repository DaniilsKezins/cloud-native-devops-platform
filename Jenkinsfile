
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
        stage('Push Docker Image to GHCR') {
            steps {
                withCredentials([usernamePassword(
                    credentialsId: 'ghcr-credentials',
                    usernameVariable: 'GHCR_USER',
                    passwordVariable: 'GHCR_TOKEN'
                )]) {
                    sh '''
                        set +x
                        set -eu

                        export DOCKER_CONFIG=$(mktemp -d)
                        trap 'docker logout ghcr.io >/dev/null 2>&1 || true; rm -rf "$DOCKER_CONFIG"' EXIT

                        IMAGE="ghcr.io/daniilskezins/cloud-native-devops-platform"
                        BUILD_IMAGE="cloud-native-devops-platform:${BUILD_NUMBER}"
                        COMMIT_SHA=$(git rev-parse --short=12 HEAD)

                        echo "$GHCR_TOKEN" | docker login ghcr.io \
                            -u "$GHCR_USER" \
                            --password-stdin

                        docker tag "$BUILD_IMAGE" "$IMAGE:${BUILD_NUMBER}"
                        docker tag "$BUILD_IMAGE" "$IMAGE:$COMMIT_SHA"
                        docker tag "$BUILD_IMAGE" "$IMAGE:latest"

                        docker push "$IMAGE:${BUILD_NUMBER}"
                        docker push "$IMAGE:$COMMIT_SHA"
                        docker push "$IMAGE:latest"
                    '''
                }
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
