
from flask import Flask, render_template, request, jsonify

app = Flask(__name__)

@app.route("/")
def home():
    return render_template("index.html")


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


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)