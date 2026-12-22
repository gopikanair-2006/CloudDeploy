import base64
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request

from flask import Flask, render_template, request, jsonify

app = Flask(__name__)

JENKINS = os.environ.get("JENKINS_URL", "http://127.0.0.1:8081")
JOB = "CloudDeploy-Pipeline"
REPO_RE = re.compile(r"https://github\.com/[A-Za-z0-9._-]+/[A-Za-z0-9._-]+?(\.git)?/?")
IP_RE = re.compile(r"\d{1,3}(\.\d{1,3}){3}")


def jenkins_request(path, data=None):
    user = os.environ.get("JENKINS_USER")
    token = os.environ.get("JENKINS_TOKEN")
    if not user or not token:
        raise RuntimeError("Jenkins login is not set. Set JENKINS_USER and JENKINS_TOKEN, then restart.")
    auth = base64.b64encode(f"{user}:{token}".encode()).decode()
    req = urllib.request.Request(JENKINS + path, data=data,
                                 headers={"Authorization": "Basic " + auth})
    return urllib.request.urlopen(req, timeout=10)


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/health")
def health():
    return jsonify({"status": "ok"})


@app.route("/api/deploy", methods=["POST"])
def deploy():
    d = request.get_json(silent=True) or {}
    env = d.get("environment")
    if env not in ("PUBLIC", "PRIVATE", "HYBRID"):
        return jsonify({"message": "Select Public, Private or Hybrid."}), 400

    repo = (d.get("repo_url") or "").strip()
    if not REPO_RE.fullmatch(repo):
        return jsonify({"message": "Enter a public GitHub repo URL, like https://github.com/user/repo"}), 400

    try:
        port = int(d.get("port"))
        if not 1 <= port <= 65535:
            raise ValueError
    except (TypeError, ValueError):
        return jsonify({"message": "Invalid port number"}), 400

    ec2_ip = (d.get("ec2_ip") or "").strip()
    if env != "PRIVATE" and not IP_RE.fullmatch(ec2_ip):
        return jsonify({"message": "Enter the EC2 public IP."}), 400

    hypervisor = d.get("hypervisor")
    if hypervisor not in ("VirtualBox", "Hyper-V"):
        hypervisor = "VirtualBox"

    body = urllib.parse.urlencode({
        "DEPLOY_TYPE": env.lower(),
        "HYPERVISOR": hypervisor,
        "REPO_URL": repo,
        "APP_PORT": str(port),
        "EC2_IP": ec2_ip if env != "PRIVATE" else "",
    }).encode()

    try:
        jenkins_request(f"/job/{JOB}/buildWithParameters", body)
    except urllib.error.HTTPError as e:
        return jsonify({"message": f"Jenkins refused the request (HTTP {e.code})."}), 502
    except RuntimeError as e:
        return jsonify({"message": str(e)}), 500
    except OSError:
        return jsonify({"message": "Cannot reach Jenkins. Is the VM running?"}), 502
    return jsonify({"message": "Build queued in Jenkins."})


@app.route("/api/status")
def status():
    try:
        r = jenkins_request(f"/job/{JOB}/lastBuild/api/json?tree=number,building,result")
        build = json.loads(r.read())
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return jsonify({"number": 0, "building": False, "result": None})
        return jsonify({"message": f"Jenkins error (HTTP {e.code})"}), 502
    except (RuntimeError, OSError) as e:
        return jsonify({"message": str(e)}), 502
    build["console_url"] = f"{JENKINS}/job/{JOB}/{build['number']}/console"
    return jsonify(build)


if __name__ == "__main__":
    app.run(host=os.environ.get("HOST", "0.0.0.0"), port=5000, debug=False)