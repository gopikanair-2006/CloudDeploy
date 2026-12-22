let environment = null;

function selectEnvironment(env) {
    environment = env;
    document.getElementById("selectedEnvironment").textContent = "Selected: " + env + " cloud";
    document.getElementById("hvBox").style.display = env === "PUBLIC" ? "none" : "block";
    document.getElementById("ec2Box").style.display = env === "PRIVATE" ? "none" : "block";
}

function setStatus(text) {
    document.getElementById("status").textContent = text;
}

async function lastBuildNumber() {
    const res = await fetch("/api/status");
    const data = await res.json();
    return data.number || 0;
}

async function deployApplication() {
    if (!environment) {
        setStatus("Please select an environment first.");
        return;
    }
    const payload = {
        environment: environment,
        repo_url: document.getElementById("repoUrl").value.trim(),
        port: document.getElementById("port").value,
        ec2_ip: document.getElementById("ec2Ip").value.trim(),
        hypervisor: document.getElementById("hypervisor").value
    };

    setStatus("Sending to Jenkins...");
    let previous = 0;
    try { previous = await lastBuildNumber(); } catch (e) {}

    const res = await fetch("/api/deploy", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
    });
    const data = await res.json();
    if (!res.ok) {
        setStatus(data.message);
        return;
    }
    setStatus(data.message + " Waiting for the build to start...");
    pollBuild(previous);
}

function pollBuild(previous) {
    const timer = setInterval(async () => {
        try {
            const res = await fetch("/api/status");
            const d = await res.json();
            if (d.number > previous) {
                if (d.building) {
                    setStatus("Build #" + d.number + " is running...");
                } else {
                    setStatus("Build #" + d.number + " finished: " + d.result + ". Console: " + d.console_url);
                    clearInterval(timer);
                }
            }
        } catch (e) {}
    }, 4000);
}