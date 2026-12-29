
let environment = null;
let buildTimer = null;

function selectEnvironment(env) {
    environment = env;

    document.getElementById("selectedEnvironment").textContent =
        "Selected: " + env + " cloud";

    document.getElementById("hvBox").style.display =
        env === "PUBLIC" ? "none" : "block";

    document.getElementById("ec2Box").style.display =
        env === "PRIVATE" ? "none" : "block";
}

function setStatus(message) {
    document.getElementById("status").textContent = message;
}

async function lastBuildNumber() {
    const response = await fetch("/api/status");

    if (!response.ok) {
        throw new Error("Unable to check Jenkins status.");
    }

    const data = await response.json();
    return data.number || 0;
}

async function deployApplication() {
    if (!environment) {
        setStatus("Please select a deployment environment.");
        return;
    }

    const repoField = document.getElementById("repoUrl");
    const portField = document.getElementById("port");
    const ec2Field = document.getElementById("ec2Ip");
    const hypervisorField = document.getElementById("hypervisor");

    if (!repoField || !portField || !ec2Field || !hypervisorField) {
        setStatus("Some dashboard fields are missing. Check index.html.");
        return;
    }

    const repoUrl = repoField.value.trim();
    const port = Number(portField.value);
    const ec2Ip = ec2Field.value.trim();

    if (!repoUrl) {
        setStatus("Please enter your GitHub repository URL.");
        return;
    }

    if (!/^https:\/\/github\.com\/[^/]+\/[^/]+(?:\.git)?\/?$/.test(repoUrl)) {
        setStatus("Please enter a valid public GitHub repository URL.");
        return;
    }

    if (!Number.isInteger(port) || port < 1 || port > 65535) {
        setStatus("Enter a valid application port (1–65535).");
        return;
    }

    if (
        (environment === "PUBLIC" || environment === "HYBRID") &&
        !ec2Ip
    ) {
        setStatus("Please enter your EC2 public IP address.");
        return;
    }

    const payload = {
        environment: environment,
        repo_url: repoUrl,
        port: port,
        ec2_ip: ec2Ip,
        hypervisor: hypervisorField.value
    };

    const deployButton = document.querySelector(".deploy-btn");

    if (deployButton) {
        deployButton.disabled = true;
    }

    if (buildTimer) {
        clearInterval(buildTimer);
    }

    setStatus("Connecting to Jenkins...");

    try {
        const previousBuild = await lastBuildNumber();

        const response = await fetch("/api/deploy", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify(payload)
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.message || "Deployment request failed.");
        }

        setStatus(
            (data.message || "Deployment request sent.") +
            " Waiting for Jenkins build..."
        );

        pollBuild(previousBuild);

    } catch (error) {
        setStatus("Error: " + error.message);

        if (deployButton) {
            deployButton.disabled = false;
        }
    }
}

function pollBuild(previousBuild) {
    let attempts = 0;
    const maxAttempts = 150;

    buildTimer = setInterval(async () => {
        attempts++;

        try {
            const response = await fetch("/api/status");

            if (!response.ok) {
                throw new Error("Could not read Jenkins status.");
            }

            const data = await response.json();

            if (data.number > previousBuild) {
                if (data.building) {
                    setStatus(
                        "Jenkins Build #" + data.number + " is running..."
                    );
                } else {
                    setStatus(
                        "Build #" + data.number +
                        " finished: " + data.result +
                        (data.console_url
                            ? ". Console: " + data.console_url
                            : "")
                    );

                    clearInterval(buildTimer);
                    buildTimer = null;

                    const deployButton =
                        document.querySelector(".deploy-btn");

                    if (deployButton) {
                        deployButton.disabled = false;
                    }
                }
            } else {
                setStatus("Waiting for Jenkins to start the build...");
            }

            if (attempts >= maxAttempts) {
                clearInterval(buildTimer);
                buildTimer = null;
                setStatus(
                    "Timed out waiting for Jenkins. Check Jenkins manually."
                );

                const deployButton =
                    document.querySelector(".deploy-btn");

                if (deployButton) {
                    deployButton.disabled = false;
                }
            }

        } catch (error) {
            setStatus("Checking Jenkins status...");

            if (attempts >= maxAttempts) {
                clearInterval(buildTimer);
                buildTimer = null;

                const deployButton =
                    document.querySelector(".deploy-btn");

                if (deployButton) {
                    deployButton.disabled = false;
                }
            }
        }
    }, 4000);
}
