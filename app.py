import os
import re
import requests
from flask import Flask, render_template, request, jsonify, redirect

app = Flask(__name__)

JENKINS_URL = os.environ.get("JENKINS_URL", "http://127.0.0.1:8081")
JENKINS_USER = os.environ.get("JENKINS_USER", "")
JENKINS_TOKEN = os.environ.get("JENKINS_TOKEN", "")
JOB = "CloudDeploy-Pipeline"

IP_RE = re.compile(r"^(\d{1,3}\.){3}\d{1,3}$")
PORTS_RE = re.compile(r"^\d{1,5}(,\d{1,5})*$")
# https only, no spaces, quotes, ';', '&', '|' or '@' -> safe to hand to git clone
REPO_RE = re.compile(r"^https://[A-Za-z0-9._\-]+(:\d+)?/[A-Za-z0-9._\-/~%]+$")
RESERVED_PORTS = (22, 8080)  # SSH and Jenkins


def jenkins_auth():
    return (JENKINS_USER, JENKINS_TOKEN)


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/deploy")
def deploy_page():
    # the old second page is merged into the main dashboard
    return redirect("/")


@app.route("/health")
def health():
    return jsonify({"status": "ok"})


@app.route("/configure", methods=["POST"])
def configure():
    data = request.get_json()

    environment = data.get("environment")
    cicd = data.get("cicd")
    docker = data.get("docker")
    port = data.get("port")
    firewall = data.get("firewall")

    if environment not in ["PUBLIC", "PRIVATE"]:
        return jsonify({"message": "Invalid environment selected"}), 400

    try:
        port = int(port)
        if port < 1 or port > 65535:
            raise ValueError
    except (TypeError, ValueError):
        return jsonify({"message": "Invalid port number"}), 400

    return jsonify({
        "message": "Configuration received successfully!",
        "environment": environment,
        "cicd": cicd,
        "docker": docker,
        "port": port,
        "firewall": firewall
    })


@app.route("/api/deploy", methods=["POST"])
def api_deploy():
    if not JENKINS_USER or not JENKINS_TOKEN:
        return jsonify({"message": "Jenkins login is not set on this server. "
                                   "Set JENKINS_USER and JENKINS_TOKEN and restart the dashboard."}), 500

    data = request.get_json(silent=True) or {}
    deploy_type = data.get("deploy_type")
    hypervisor = data.get("hypervisor") or "VirtualBox"
    ec2_ip = (data.get("ec2_ip") or "").strip()
    repo_url = (data.get("repo_url") or "").strip()
    app_port = str(data.get("app_port") or "5000").strip()
    firewall_on = bool(data.get("firewall_on", True))
    ports = (data.get("firewall_ports") or "").replace(" ", "")

    if deploy_type not in ("private", "public", "hybrid"):
        return jsonify({"message": "Choose Public, Private or Hybrid first"}), 400
    if hypervisor not in ("VirtualBox", "Hyper-V"):
        return jsonify({"message": "Invalid hypervisor"}), 400
    if deploy_type in ("public", "hybrid") and not IP_RE.match(ec2_ip):
        return jsonify({"message": "Enter the EC2 public IP address"}), 400
    if repo_url and not REPO_RE.match(repo_url):
        return jsonify({"message": "Enter a valid https repository URL, "
                                   "for example https://github.com/user/repo"}), 400
    if not app_port.isdigit() or not 1 <= int(app_port) <= 65535:
        return jsonify({"message": "Application port must be a number from 1 to 65535"}), 400
    if int(app_port) in RESERVED_PORTS:
        return jsonify({"message": "Ports 22 (SSH) and 8080 (Jenkins) are reserved. Use another port"}), 400
    if ports and (not PORTS_RE.match(ports) or any(not 1 <= int(p) <= 65535 for p in ports.split(","))):
        return jsonify({"message": "Extra ports must be numbers from 1 to 65535 separated by commas"}), 400

    try:
        r = requests.post(
            f"{JENKINS_URL}/job/{JOB}/buildWithParameters",
            auth=jenkins_auth(),
            data={
                "DEPLOY_TYPE": deploy_type,
                "HYPERVISOR": hypervisor,
                "EC2_IP": ec2_ip,
                "APP_REPO_URL": repo_url,
                "APP_PORT": app_port,
                "FIREWALL_ON": "true" if firewall_on else "false",
                "FIREWALL_PORTS": ports,
            },
            timeout=15,
        )
    except requests.RequestException as e:
        return jsonify({"message": f"Cannot reach Jenkins: {e}"}), 502
    if r.status_code != 201:
        return jsonify({"message": f"Jenkins refused the request (HTTP {r.status_code})"}), 502

    queue_id = r.headers["Location"].rstrip("/").split("/")[-1]
    return jsonify({"message": "Build queued", "queue_id": queue_id})


@app.route("/api/status/<int:queue_id>")
def api_status(queue_id):
    try:
        q = requests.get(f"{JENKINS_URL}/queue/item/{queue_id}/api/json",
                         auth=jenkins_auth(), timeout=15)
        if q.status_code != 200:
            return jsonify({"state": "error", "message": f"Queue lookup failed (HTTP {q.status_code})"}), 502
        q = q.json()
        if q.get("cancelled"):
            return jsonify({"state": "finished", "result": "CANCELLED", "build": "-", "log": ""})
        exe = q.get("executable")
        if not exe:
            return jsonify({"state": "queued", "log": "Waiting in the Jenkins queue..."})

        number = exe["number"]
        b = requests.get(f"{JENKINS_URL}/job/{JOB}/{number}/api/json?tree=building,result",
                         auth=jenkins_auth(), timeout=15).json()
        log = requests.get(f"{JENKINS_URL}/job/{JOB}/{number}/consoleText",
                           auth=jenkins_auth(), timeout=15).text[-3000:]
        if b.get("building"):
            return jsonify({"state": "running", "build": number, "log": log})
        return jsonify({"state": "finished", "build": number, "result": b.get("result"), "log": log})
    except requests.RequestException as e:
        return jsonify({"state": "error", "message": str(e)}), 502


if __name__ == "__main__":
    app.run(host=os.environ.get("HOST", "0.0.0.0"), port=5000, debug=False)
