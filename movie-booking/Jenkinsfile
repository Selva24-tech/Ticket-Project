
pipeline {
    agent any

    environment {
        APP_NAME = 'booking-app'
        DOCKER_IMAGE = 'booking-app:latest'
    }

    stages {
        stage('Checkout') {
            steps {
                echo 'Checking out source code...'
                checkout scm
            }
        }

        stage('Build Docker Image') {
            steps {
                echo 'Building Docker image...'
                sh 'docker build -t ${DOCKER_IMAGE} .'
            }
        }

        stage('Stop Existing Container') {
            steps {
                sh '''
                    docker compose down || true
                '''
            }
        }

        stage('Deploy Application') {
            steps {
                echo 'Deploying application...'
                sh '''
                    docker compose up -d --build
                '''
            }
        }

        stage('Verify Deployment') {
            steps {
                sh '''
                    sleep 10
                    docker compose ps
                    docker ps
                '''
            }
        }
    }

    post {
        success {
            echo 'Application deployed successfully!'
        }

        failure {
            echo 'Deployment failed. Please check Jenkins logs.'
        }

        always {
            echo 'Pipeline execution completed.'
        }
    }
}
