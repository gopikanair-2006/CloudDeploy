pipeline {
    agent any

    parameters {
        choice(name: 'DEPLOY_TYPE', choices: ['private', 'public', 'hybrid'], description: 'Where to deploy')
        choice(name: 'HYPERVISOR', choices: ['VirtualBox', 'Hyper-V'], description: 'Private cloud hypervisor')
        string(name: 'EC2_IP', defaultValue: '', description: 'EC2 public IP (needed for public and hybrid)')
        string(name: 'APP_REPO_URL', defaultValue: '', description: 'https Git URL of the app to deploy (empty = built-in CloudDeploy demo app)')
        string(name: 'APP_PORT', defaultValue: '5000', description: 'Port the app listens on')
        booleanParam(name: 'FIREWALL_ON', defaultValue: true, description: 'Apply the firewall rules (off = firewall disabled)')
        string(name: 'FIREWALL_PORTS', defaultValue: '', description: 'Extra ports to open, comma separated (22 and the app port are always opened)')
    }

    stages {
        stage('Get Code') {
            steps {
                sh '''
                    rm -rf ./* &&
                    cp -r /home/ubuntu/CloudDeploy/. .

                    sed -i 's/[[:space:]]*$//' \
                        apply_firewall.sh \
                        custom_firewall.sh \
                        firewall-private.txt \
                        firewall-public.txt
                '''
            }
        }

        stage('Validate') {
            steps {
                script {
                    if (['public', 'hybrid'].contains(params.DEPLOY_TYPE) && !params.EC2_IP?.trim()) {
                        error('Enter the EC2 public IP for public or hybrid deployment.')
                    }
                    if (!(params.APP_PORT ==~ /[0-9]{1,5}/) || params.APP_PORT.toInteger() < 1 || params.APP_PORT.toInteger() > 65535) {
                        error('The application port must be a number from 1 to 65535.')
                    }
                    if (['22', '8080'].contains(params.APP_PORT)) {
                        error('Ports 22 (SSH) and 8080 (Jenkins) are reserved. Use another port.')
                    }
                    if (params.APP_REPO_URL?.trim() && !(params.APP_REPO_URL ==~ /https:\/\/[A-Za-z0-9._\-]+(:[0-9]+)?\/[A-Za-z0-9._\-\/~%]+/)) {
                        error('Enter a valid https repository URL, e.g. https://github.com/user/repo')
                    }
                    if (params.FIREWALL_PORTS?.trim() && !(params.FIREWALL_PORTS ==~ /[0-9]{1,5}(,[0-9]{1,5})*/)) {
                        error('Extra firewall ports must be numbers separated by commas, e.g. 3000,9000.')
                    }
                }
            }
        }

        stage('Prepare App') {
            steps {
                script {
                    env.BUILD_DIR = params.APP_REPO_URL?.trim() ? 'app_src' : '.'
                }
                sh '''
                    set -e
                    if [ -n "$APP_REPO_URL" ]; then
                        echo "Cloning $APP_REPO_URL"
                        GIT_TERMINAL_PROMPT=0 git clone --depth 1 -- "$APP_REPO_URL" app_src
                        rm -rf app_src/.git
                        if [ ! -f app_src/Dockerfile ]; then
                            echo "ERROR: no Dockerfile found in the main folder of the repository"
                            exit 1
                        fi
                    else
                        echo "No repository URL given - deploying the built-in CloudDeploy app"
                    fi
                '''
            }
        }

        stage('Select Hypervisor') {
            when { expression { ['private', 'hybrid'].contains(params.DEPLOY_TYPE) } }
            steps {
                script {
                    echo "Private cloud hypervisor selected: ${params.HYPERVISOR}"
                    if (params.HYPERVISOR == 'Hyper-V') {
                        echo 'NOTE: Hyper-V is not set up on this machine; deploying to the VirtualBox VM instead.'
                    }
                }
            }
        }

        stage('Build Image') {
            when { expression { ['private', 'hybrid'].contains(params.DEPLOY_TYPE) } }
            steps {
                sh 'docker build -t clouddeploy:${BUILD_NUMBER} "$BUILD_DIR"'
            }
        }

        stage('Firewall Private') {
            when { expression { ['private', 'hybrid'].contains(params.DEPLOY_TYPE) } }
            steps {
                sh '''
                    if [ "$FIREWALL_ON" = "true" ]; then
                        bash custom_firewall.sh
                        bash apply_firewall.sh firewall-private.txt
                    else
                        bash apply_firewall.sh off
                    fi
                '''
            }
        }

        stage('Deploy Private') {
            when { expression { ['private', 'hybrid'].contains(params.DEPLOY_TYPE) } }
            steps {
                sh '''
                    docker rm -f clouddeploy-private || true
                    docker run -d \
                        --restart unless-stopped \
                        --name clouddeploy-private \
                        --network host \
                        clouddeploy:${BUILD_NUMBER}
                    docker images clouddeploy --format '{{.Tag}}' | grep -v "^${BUILD_NUMBER}$" | xargs -r -I{} docker rmi clouddeploy:{} || true
                '''
            }
        }

        stage('Verify Private') {
            when { expression { ['private', 'hybrid'].contains(params.DEPLOY_TYPE) } }
            steps {
                sh '''
                    for i in $(seq 1 20); do
                        code=$(curl -s -o /dev/null --max-time 5 -w '%{http_code}' "http://localhost:$APP_PORT/" || true)
                        if [ -n "$code" ] && [ "$code" != "000" ]; then
                            echo "Private app is up (HTTP $code)"
                            exit 0
                        fi
                        sleep 2
                    done
                    echo "ERROR: the app did not answer on port $APP_PORT. Last log lines:"
                    docker logs --tail 40 clouddeploy-private
                    exit 1
                '''
            }
        }

        stage('Deploy Public EC2') {
            when { expression { ['public', 'hybrid'].contains(params.DEPLOY_TYPE) } }
            steps {
                withCredentials([
                    sshUserPrivateKey(
                        credentialsId: 'ec2-key',
                        keyFileVariable: 'KEY',
                        usernameVariable: 'SSH_USER'
                    )
                ]) {
                    sh '''
                        tar czf /tmp/app.tar.gz --exclude=.git .

                        scp -i "$KEY" \
                            -o StrictHostKeyChecking=no \
                            /tmp/app.tar.gz "$SSH_USER@$EC2_IP:~/"

                        ssh -i "$KEY" \
                            -o StrictHostKeyChecking=no \
                            "$SSH_USER@$EC2_IP" "
                                rm -rf ~/app &&
                                mkdir ~/app &&
                                tar xzf ~/app.tar.gz -C ~/app &&
                                cd ~/app &&
                                if [ '$FIREWALL_ON' = 'true' ]; then
                                    FIREWALL_PORTS='$FIREWALL_PORTS' APP_PORT='$APP_PORT' bash custom_firewall.sh &&
                                    sudo bash apply_firewall.sh firewall-public.txt;
                                else
                                    sudo bash apply_firewall.sh off;
                                fi &&
                                sudo docker build -t clouddeploy:${BUILD_NUMBER} $BUILD_DIR &&
                                (sudo docker rm -f clouddeploy-public || true) &&
                                sudo docker run -d \
                                    --restart unless-stopped \
                                    --name clouddeploy-public \
                                    --network host \
                                    clouddeploy:${BUILD_NUMBER}
                            "
                    '''
                }
            }
        }

        stage('Verify Public') {
            when { expression { ['public', 'hybrid'].contains(params.DEPLOY_TYPE) } }
            steps {
                sh '''
                    for i in $(seq 1 20); do
                        code=$(curl -s -o /dev/null --max-time 5 -w '%{http_code}' "http://$EC2_IP:$APP_PORT/" || true)
                        if [ -n "$code" ] && [ "$code" != "000" ]; then
                            echo "Public app is up (HTTP $code)"
                            exit 0
                        fi
                        sleep 2
                    done
                    echo "ERROR: no answer from http://$EC2_IP:$APP_PORT"
                    echo "Check that the AWS security group allows port $APP_PORT and that the app listens on that port."
                    exit 1
                '''
            }
        }
    }

    post {
        success {
            echo "Deployment finished: ${params.DEPLOY_TYPE}"
        }
        failure {
            echo 'Deployment failed - check the console output above.'
        }
    }
}
