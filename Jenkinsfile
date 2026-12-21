pipeline {
    agent any

    parameters {
        choice(name: 'DEPLOY_TYPE', choices: ['private', 'public', 'hybrid'], description: 'Where to deploy')
        choice(name: 'HYPERVISOR', choices: ['VirtualBox', 'Hyper-V'], description: 'Private cloud hypervisor')
        string(name: 'EC2_IP', defaultValue: '', description: 'EC2 public IP (needed for public and hybrid)')
    }

    stages {
        stage('Get Code') {
            steps {
                sh '''
                    rm -rf ./* && cp -r /home/ubuntu/CloudDeploy/. .
                    sed -i 's/[[:space:]]*$//' apply_firewall.sh firewall-private.txt firewall-public.txt
                '''
            }
        }

        stage('Validate') {
            steps {
                script {
                    if (['public', 'hybrid'].contains(params.DEPLOY_TYPE) && !params.EC2_IP?.trim()) {
                        error('Enter the EC2 public IP for public or hybrid deployment.')
                    }
                }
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
                sh 'docker build -t clouddeploy:${BUILD_NUMBER} .'
            }
        }

        stage('Firewall Private') {
            when { expression { ['private', 'hybrid'].contains(params.DEPLOY_TYPE) } }
            steps {
                sh 'bash apply_firewall.sh firewall-private.txt'
            }
        }

        stage('Deploy Private') {
            when { expression { ['private', 'hybrid'].contains(params.DEPLOY_TYPE) } }
            steps {
                sh '''
                    docker rm -f clouddeploy-private || true
                    docker run -d --name clouddeploy-private --network host clouddeploy:${BUILD_NUMBER}
                '''
            }
        }

        stage('Deploy Public EC2') {
            when { expression { ['public', 'hybrid'].contains(params.DEPLOY_TYPE) } }
            steps {
                withCredentials([sshUserPrivateKey(credentialsId: 'ec2-key', keyFileVariable: 'KEY', usernameVariable: 'SSH_USER')]) {
                    sh '''
                        tar czf /tmp/app.tar.gz --exclude=.git .
                        scp -i "$KEY" -o StrictHostKeyChecking=no /tmp/app.tar.gz "$SSH_USER@$EC2_IP:~/"
                        ssh -i "$KEY" -o StrictHostKeyChecking=no "$SSH_USER@$EC2_IP" "
                            rm -rf ~/app &&
                            mkdir ~/app &&
                            tar xzf ~/app.tar.gz -C ~/app &&
                            cd ~/app &&
                            bash apply_firewall.sh firewall-public.txt &&
                            sudo docker build -t clouddeploy:${BUILD_NUMBER} . &&
                            (sudo docker rm -f clouddeploy-public || true) &&
                            sudo docker run -d --name clouddeploy-public --network host clouddeploy:${BUILD_NUMBER}
                        "
                    '''
                }
            }
        }

        stage('Verify') {
            steps {
                script {
                    if (['private', 'hybrid'].contains(params.DEPLOY_TYPE)) {
                        sh 'sleep 3 && curl -f http://localhost:5000/'
                    }
                    if (['public', 'hybrid'].contains(params.DEPLOY_TYPE)) {
                        sh 'sleep 5 && curl -f http://$EC2_IP:5000/'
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