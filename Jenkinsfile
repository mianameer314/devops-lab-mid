pipeline {
    agent any

    environment {
        IMAGE_REPO = 'mianameer314/devops-portal'
    }

    stages {
        stage('Docker Check') {
            steps {
                sh '''
                    mkdir -p reports
                    rm -f reports/junit-*.xml
                    docker version
                    docker compose version
                '''
            }
        }

        stage('Build') {
            steps {
                script {
                    def shortSha = sh(script: 'git rev-parse --short HEAD', returnStdout: true).trim()
                    env.SHORT_SHA = shortSha
                    env.IMAGE_TAG = shortSha
                }
                sh '''
                    docker build -t "${IMAGE_REPO}:${IMAGE_TAG}" -t "${IMAGE_REPO}:build-${BUILD_NUMBER}" .
                '''
            }
        }

        stage('Test with Docker') {
            steps {
                sh '''
                    docker run --rm \
                        -v "${WORKSPACE}/reports:/reports" \
                        "${IMAGE_REPO}:${IMAGE_TAG}" \
                        python -m pytest tests/test_portal.py -v --junitxml=/reports/junit-docker.xml
                '''
            }
        }

        stage('Test with Compose') {
            steps {
                sh '''
                    IMAGE_TAG="${IMAGE_TAG}" docker compose run --rm test
                '''
            }
        }

        stage('Push to Docker Hub') {
            steps {
                withCredentials([usernamePassword(
                    credentialsId: 'dockerhub-creds',
                    usernameVariable: 'DOCKER_USER',
                    passwordVariable: 'DOCKER_PASS'
                )]) {
                    sh '''
                        echo "$DOCKER_PASS" | docker login -u "$DOCKER_USER" --password-stdin
                        docker push "${IMAGE_REPO}:${IMAGE_TAG}"
                        docker logout
                    '''
                }
            }
        }

        stage('Deploy') {
            steps {
                sh '''
                    IMAGE_TAG="${IMAGE_TAG}" docker compose up -d portal
                '''
            }
        }

        stage('Health Check') {
            steps {
                sh '''
                    echo "Waiting for portal container healthcheck and HTTP /health..."
                    for i in $(seq 1 15); do
                        HEALTH=$(docker inspect --format='{{.State.Health.Status}}' fa23-bai-021-portal 2>/dev/null || echo "starting")
                        echo "Attempt $i: container health = $HEALTH"
                        if [ "$HEALTH" = "healthy" ]; then
                            docker exec fa23-bai-021-portal python -c "import urllib.request; print(urllib.request.urlopen('http://127.0.0.1:5000/health', timeout=3).read().decode())"
                            exit 0
                        fi
                        sleep 2
                    done
                    echo "ERROR: Portal failed to become healthy within 30 seconds!"
                    exit 1
                '''
            }
        }
    }

    post {
        always {
            junit allowEmptyResults: true, testResults: 'reports/junit-*.xml'
            sh 'docker compose rm -f test || true'
            echo "Pipeline finished with status: ${currentBuild.currentResult}"
        }
    }
}
