pipeline {
    agent any

    parameters {
        choice(name: 'DEPLOY_TYPE', choices: ['private', 'public', 'hybrid'], description: 'Where to deploy')
        choice(name: 'HYPERVISOR', choices: ['VirtualBox', 'Hyper-V'], description: 'Private cloud hypervisor')
        string(name: 'REPO_URL', defaultValue: 'https://github.com/gopikanair-2006/CloudDeploy.git', description: 'Public GitHub repo (needs a Dockerfile)')
        string(name: 'APP_PORT', defaultValue: '5000', description: 'Port the app listens on')
        string(name: 'EC2_IP', defaultValue: '', description: 'EC2 public IP (public and hybrid)')
    }

    stages {
        stage('Validate') {
            steps {
                script {
                    if (!(params.REPO_URL ==~ 'https://github\\.com/[A-Za-z0-9._-]+/[A-Za-z0-9._-]+?(\\.git)?/?')) {
                        error('Enter a public GitHub repo URL like https://github.com/user/repo')
                    }
                    if (!(params.APP_PORT ==~ '[0-9]{1,5}') || Integer.parseInt(params.APP_PORT) < 1 || Integer.parseInt(params.APP_PORT) > 65535) {
                        error('APP_PORT must be a number from 1 to 65535.')
                    }
                    if (['public', 'hybrid'].contains(params.DEPLOY_TYPE) && !(params.EC2_IP ==~ '[0-9]{1,3}(\\.[0-9]{1,3}){3}')) {
                        error('Enter the EC2 public IP for public or hybrid deployment.')
                    }
                }
            }
        }

        stage('Get Code') {
            steps {
                sh '''
                    rm -rf platform app fw-private.txt fw-public.txt
                    git clone --depth 1 https://github.com/gopikanair-2006/CloudDeploy.git platform
                    git clone --depth 1 "$REPO_URL" app
                    test -f app/Dockerfile || { echo "ERROR: the repo has no Dockerfile in its root"; exit 1; }
                    sed -i 's/[[:space:]]*$//' platform/apply_firewall.sh platform/firewall-private.txt platform/firewall-public.txt
                    cp platform/firewall-private.txt fw-private.txt && printf '\\n%s\\n' "$APP_PORT" >> fw-private.txt
                    cp platform/firewall-public.txt fw-public.txt && printf '\\n%s\\n' "$APP_PORT" >> fw-public.txt
                '''
            }
        }

        stage('Select Hypervisor') {
            when { expression { ['private', 'hybrid'].contains(params.DEPLOY_TYPE) } }
            steps {
                echo "Private cloud hypervisor selected: ${params.HYPERVISOR}"
            }
        }

        stage('Build Image') {
            when { expression { ['private', 'hybrid'].contains(params.DEPLOY_TYPE) } }
            steps {
                sh 'docker build -t userapp:${BUILD_NUMBER} app'
            }
        }

        stage('Firewall Private') {
            when { expression { ['private', 'hybrid'].contains(params.DEPLOY_TYPE) } }
            steps {
                sh 'bash platform/apply_firewall.sh fw-private.txt'
            }
        }

        stage('Deploy Private') {
            when { expression { ['private', 'hybrid'].contains(params.DEPLOY_TYPE) } }
            steps {
                sh '''
                    docker rm -f clouddeploy-private app-private || true
                    docker run -d --name app-private --network host userapp:${BUILD_NUMBER}
                '''
            }
        }

        stage('Deploy Public EC2') {
            when { expression { ['public', 'hybrid'].contains(params.DEPLOY_TYPE) } }
            steps {
                withCredentials([sshUserPrivateKey(credentialsId: 'ec2-key', keyFileVariable: 'KEY', usernameVariable: 'SSH_USER')]) {
                    sh '''
                        tar czf /tmp/app.tar.gz --exclude=.git -C app .
                        scp -i "$KEY" -o StrictHostKeyChecking=no /tmp/app.tar.gz platform/apply_firewall.sh fw-public.txt "$SSH_USER@$EC2_IP:~/"
                        ssh -i "$KEY" -o StrictHostKeyChecking=no "$SSH_USER@$EC2_IP" "
                            rm -rf ~/app &&
                            mkdir ~/app &&
                            tar xzf ~/app.tar.gz -C ~/app &&
                            bash ~/apply_firewall.sh ~/fw-public.txt &&
                            sudo docker build -t userapp:${BUILD_NUMBER} ~/app &&
                            (sudo docker rm -f clouddeploy-public app-public || true) &&
                            sudo docker run -d --name app-public --network host userapp:${BUILD_NUMBER}
                        "
                    '''
                }
            }
        }

        stage('Verify') {
            steps {
                script {
                    if (['private', 'hybrid'].contains(params.DEPLOY_TYPE)) {
                        sh 'curl -f -s -o /dev/null --connect-timeout 5 --retry 8 --retry-delay 2 --retry-connrefused http://localhost:$APP_PORT/'
                        echo 'Private cloud app is responding.'
                    }
                    if (['public', 'hybrid'].contains(params.DEPLOY_TYPE)) {
                        sh 'curl -f -s -o /dev/null --connect-timeout 5 --retry 8 --retry-delay 2 --retry-connrefused http://$EC2_IP:$APP_PORT/'
                        echo "Public cloud app is responding at http://${params.EC2_IP}:${params.APP_PORT}/"
                    }
                }
            }
        }
    }

    post {
        success { echo "Deployment finished: ${params.DEPLOY_TYPE}" }
        failure { echo 'Deployment failed - check the console output above' }
    }
}