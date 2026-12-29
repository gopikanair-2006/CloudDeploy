 CloudDeploy – Hybrid Cloud Deployment Automation Platform

 1. Project Overview

CloudDeploy is a web-based Hybrid Cloud Deployment Automation Platform that automates application deployment across private and public cloud environments.

It provides a centralized dashboard where users can submit a GitHub repository URL, select a deployment environment, configure application and firewall settings, and trigger deployment through a Jenkins CI/CD pipeline.

The platform uses Docker to containerize applications and Jenkins to automate the deployment process.

 2. Key Features

- Centralized Dashboard:** Simple web interface for managing deployments.
- Public Cloud Deployment:** Deploy applications to an AWS EC2 instance.
- Private Cloud Deployment:** Deploy applications to a VirtualBox Ubuntu virtual machine.
- Hybrid Deployment:** Deploy the same application to both private and public environments.
- GitHub Integration:** Accepts a public GitHub repository URL as application source code.
- Jenkins CI/CD Integration:** Automatically triggers Jenkins builds from the dashboard.
- Docker Containerization:** Builds and runs applications inside Docker containers.
- Firewall Configuration:** Enables or disables firewall rules and allows additional application ports.
- Deployment Status:** Displays Jenkins build progress, results, console logs and deployed application links.

 3. Technologies Used

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| Flask | Web application backend |
| HTML | Dashboard structure |
| CSS | Dashboard styling |
| JavaScript | Frontend interactions and status updates |
| Jenkins | CI/CD automation |
| Docker | Application containerization |
| Git and GitHub | Source code management |
| AWS EC2 | Public cloud deployment |
| VirtualBox and Ubuntu | Private cloud environment |
| UFW | Firewall configuration |

 4. System Architecture

The deployment workflow is:

1. User opens the CloudDeploy dashboard.
2. User enters a public GitHub application repository URL.
3. User selects Private, Public or Hybrid deployment.
4. User configures the application port and firewall options.
5. Flask sends the deployment parameters to Jenkins.
6. Jenkins retrieves the application source code from GitHub.
7. Jenkins builds a Docker image.
8. Jenkins deploys the Docker container to the selected environment.
9. The dashboard displays the build status
