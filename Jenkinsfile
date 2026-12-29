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
                    docker rm -f "test-docker-${BUILD_NUMBER}" 2>/dev/null || true
                    set +e
                    docker run --name "test-docker-${BUILD_NUMBER}" \
                        "${IMAGE_REPO}:${IMAGE_TAG}" \
                        python -m pytest tests/test_portal.py -v --junitxml=/tmp/junit-docker.xml
                    TEST_EC=$?
                    set -e
                    docker cp "test-docker-${BUILD_NUMBER}:/tmp/junit-docker.xml" reports/junit-docker.xml || true
                    docker rm -f "test-docker-${BUILD_NUMBER}" 2>/dev/null || true
                    exit $TEST_EC
                '''
            }
        }

        stage('Test with Compose') {
            steps {
                sh '''
                    docker rm -f "test-compose-${BUILD_NUMBER}" 2>/dev/null || true
                    set +e
                    IMAGE_TAG="${IMAGE_TAG}" docker compose run --name "test-compose-${BUILD_NUMBER}" \
                        test python -m pytest tests/test_portal.py -v --junitxml=/tmp/junit-compose.xml
                    COMPOSE_EC=$?
                    set -e
                    docker cp "test-compose-${BUILD_NUMBER}:/tmp/junit-compose.xml" reports/junit-compose.xml || true
                    docker rm -f "test-compose-${BUILD_NUMBER}" 2>/dev/null || true
                    exit $COMPOSE_EC
                '''
            }
        }

        stage('Push to Docker Hub') {
            steps {
                withCredentials([usernamePassword(
                    credentialsId: 'jenkins-ci',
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
            sh '''
                docker rm -f "test-docker-${BUILD_NUMBER}" 2>/dev/null || true
                docker rm -f "test-compose-${BUILD_NUMBER}" 2>/dev/null || true
                docker compose rm -f test 2>/dev/null || true
            '''
            echo "Pipeline finished with status: ${currentBuild.currentResult}"
        }
    }
}
