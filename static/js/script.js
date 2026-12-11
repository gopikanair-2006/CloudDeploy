
let selectedEnvironment = "";

function selectEnvironment(environment) {
    selectedEnvironment = environment;

    const display = document.getElementById("selectedEnvironment");

    if (environment === "PUBLIC") {
        display.innerText = "Selected: Public Cloud (AWS EC2)";
    } else {
        display.innerText = "Selected: Private Cloud (VirtualBox / Hyper-V)";
    }

    display.style.color = "#38bdf8";
}

async function deployApplication() {
    const status = document.getElementById("status");

    if (selectedEnvironment === "") {
        status.innerText = "Please select Public or Private Cloud first.";
        status.style.color = "#f87171";
        return;
    }

    const cicd = document.getElementById("cicdTool").value;
    const docker = document.getElementById("docker").value;
    const port = document.getElementById("port").value;
    const firewall = document.getElementById("firewall").checked;

    if (!port || Number(port) < 1 || Number(port) > 65535) {
        status.innerText = "Please enter a valid port number.";
        status.style.color = "#f87171";
        return;
    }

    status.innerText = "Sending configuration to Flask...";
    status.style.color = "#facc15";

    try {
        const response = await fetch("/configure", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                environment: selectedEnvironment,
                cicd: cicd,
                docker: docker,
                port: port,
                firewall: firewall
            })
        });

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.message);
        }

        status.innerText =
            result.message +
            " | Environment: " + result.environment +
            " | CI/CD: " + result.cicd +
            " | Docker: " + result.docker +
            " | Port: " + result.port +
            " | Firewall: " + (result.firewall ? "Enabled" : "Disabled");

        status.style.color = "#4ade80";

    } catch (error) {
        status.innerText = "Error: " + error.message;
        status.style.color = "#f87171";
    }
}
