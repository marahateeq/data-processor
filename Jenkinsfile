// Jenkinsfile for Data Processor Service
// This pipeline builds and packages the Python systemd service

pipeline {
    agent any

    environment {
        APP_NAME = 'data-processor'
        GIT_URL = 'https://github.com/marahateeq/data-processor.git'
        BRANCH_NAME = "${env.BRANCH_NAME ?: 'main'}"
        NOTIFICATION_EMAIL = 'yuseffathi@gmail.com,marahateeq@gmail.com'
        BUILD_ARTIFACTS_PATH = '/opt/build-artifacts'
    }

    stages {
        stage('Init') {
            steps {
                script {
                    echo "========================================"
                    echo "Building Data Processor Service"
                    echo "========================================"
                    echo "APP_NAME: ${env.APP_NAME}"
                    echo "BRANCH_NAME: ${env.BRANCH_NAME}"

                    // Determine version
                    if (env.BRANCH_NAME?.startsWith('refs/tags/') || env.BRANCH_NAME ==~ /^\d+\.\d+\.\d+.*$/) {
                        env.VERSION = env.BRANCH_NAME.replace('refs/tags/', '').trim()
                        echo "Version (Tag): ${env.VERSION}"
                    } else {
                        def shortCommitId = sh(script: "git rev-parse --short HEAD", returnStdout: true).trim()
                        env.VERSION = "${shortCommitId}"
                        echo "Version (Commit): ${env.VERSION}"
                    }
                }
            }
        }

        stage('Setup Python Environment') {
            steps {
                script {
                    echo "Setting up Python environment"
                    sh """
                        # Create virtual environment
                        python3 -m venv venv

                        # Activate and install dependencies
                        . venv/bin/activate
                        pip install --upgrade pip
                        pip install -r requirements.txt

                        echo "Python environment ready"
                    """
                }
            }
        }

        stage('Run Tests') {
            steps {
                script {
                    echo "Running validation tests"
                    sh """
                        . venv/bin/activate

                        # Validate Python syntax
                        python3 -m py_compile processor.py

                        # Validate config file
                        python3 -c "import yaml; yaml.safe_load(open('config.yaml'))"

                        echo "Validation passed"
                    """
                }
            }
        }

        stage('Package Service') {
            steps {
                script {
                    echo "Packaging service files"
                    sh """
                        # Create package directory
                        mkdir -p package/data-processor

                        # Copy service files
                        cp processor.py package/data-processor/
                        cp config.yaml package/data-processor/
                        cp requirements.txt package/data-processor/

                        # Copy virtual environment
                        cp -r venv package/data-processor/

                        # Create installation script
                        cat > package/data-processor/install.sh << 'EOF'
#!/bin/bash
# Installation script for Data Processor Service

set -e

echo "Installing Data Processor Service..."

# Create service directory
sudo mkdir -p /opt/services/data-processor
sudo cp -r * /opt/services/data-processor/

# Create data directories
sudo mkdir -p /var/data/processor/{input,output,archive}

# Set permissions
sudo chown -R serviceuser:serviceuser /opt/services/data-processor
sudo chown -R serviceuser:serviceuser /var/data/processor

# Make processor executable
sudo chmod +x /opt/services/data-processor/processor.py

echo "Installation complete!"
echo "Now deploy the systemd service file and start the service"
EOF
                        chmod +x package/data-processor/install.sh

                        # Create tarball
                        tar -czf data-processor-${env.VERSION}.tar.gz -C package data-processor

                        echo "Package created: data-processor-${env.VERSION}.tar.gz"
                    """
                }
            }
        }

        stage('Publish Artifacts') {
            when {
                expression {
                    env.BRANCH_NAME?.startsWith('refs/tags/') || env.BRANCH_NAME ==~ /^\d+\.\d+\.\d+.*$/
                }
            }
            steps {
                script {
                    echo "Publishing build artifacts"
                    sh """
                        # Create artifacts directory
                        mkdir -p ${env.BUILD_ARTIFACTS_PATH}/data-processor

                        # Copy package
                        cp data-processor-${env.VERSION}.tar.gz ${env.BUILD_ARTIFACTS_PATH}/data-processor/

                        # Create version file
                        echo "${env.VERSION}" > ${env.BUILD_ARTIFACTS_PATH}/data-processor/VERSION

                        echo "Artifacts published to ${env.BUILD_ARTIFACTS_PATH}/data-processor/"
                    """

                    // Archive in Jenkins
                    archiveArtifacts artifacts: "data-processor-${env.VERSION}.tar.gz", fingerprint: true
                }
            }
        }
    }

    post {
        success {
            echo "✅ Data Processor build completed successfully"
            emailext(
                subject: "✅ Build Success: ${env.APP_NAME} ${env.VERSION}",
                body: """
                <h2>Build Completed Successfully</h2>
                <ul>
                    <li><b>Service:</b> ${env.APP_NAME}</li>
                    <li><b>Version:</b> ${env.VERSION}</li>
                    <li><b>Branch:</b> ${env.BRANCH_NAME}</li>
                    <li><b>Build:</b> ${env.BUILD_URL}</li>
                </ul>
                """,
                mimeType: 'text/html',
                to: "${env.NOTIFICATION_EMAIL}"
            )
        }
        failure {
            echo "❌ Data Processor build failed"
            emailext(
                subject: "❌ Build Failed: ${env.APP_NAME}",
                body: """
                <h2>Build Failed</h2>
                <ul>
                    <li><b>Service:</b> ${env.APP_NAME}</li>
                    <li><b>Branch:</b> ${env.BRANCH_NAME}</li>
                    <li><b>Build:</b> ${env.BUILD_URL}</li>
                </ul>
                <p>Please check the console output for details.</p>
                """,
                mimeType: 'text/html',
                to: "${env.NOTIFICATION_EMAIL}",
                attachLog: true
            )
        }
        always {
            cleanWs()
        }
    }
}
