
const $ = id => document.getElementById(id);

let currentRunId = null;
let currentRows = [];
let busy = false;

const riskColors = {
    critical: "#ef4444",
    high: "#fb923c",
    medium: "#facc15",
    low: "#4ade80",
    info: "#64748b"
};

async function api(path, options = {}) {

    const response = await fetch(path, options);

    if (!response.ok) {

        let detail = "";

        try {
            const data = await response.json();
            detail = JSON.stringify(data.detail);
        } catch {
            detail = response.statusText;
        }

        const error = new Error(
            `HTTP ${response.status}: ${detail}`
        );

        error.status = response.status;

        throw error;
    }

    return response.json();
}

async function optionalApi(path) {

    try {
        return await api(path);
    } catch (error) {
        if (error.status === 404) {
            return null;
        }
        throw error;
    }
}

function setBusy(value) {

    busy = value;

    $("startScan").disabled = value;
    $("refreshHistory").disabled = value;

    document.querySelectorAll(
        "#historyBody button"
    ).forEach(button => {
        button.disabled = value;
    });

    $("htmlReport").disabled = value || !currentRunId;
    $("pdfReport").disabled = value || !currentRunId;
}

async function checkHealth() {

    try {

        await api("/api/health");

        $("health").textContent = "Backend Online";
        $("health").className = "status green";

    } catch {

        $("health").textContent = "Backend Unavailable";
        $("health").className = "status red";
    }
}

function createCell(row, value, className = "") {

    const cell = document.createElement("td");

    cell.textContent = String(value ?? "-");

    cell.className = className;

    row.appendChild(cell);

    return cell;
}

function renderRisk(summary = {}) {

    const levels = Object.keys(riskColors);

    const total = levels.reduce(
        (sum, level) => sum + Number(summary[level] || 0),
        0
    );

    $("riskTotal").textContent = total;

    const legend = $("riskLegend");

    legend.replaceChildren();

    let position = 0;
    const segments = [];

    for (const level of levels) {

        const count = Number(summary[level] || 0);

        const percentage = total
            ? count / total * 100
            : 0;

        if (percentage > 0) {

            segments.push(
                `${riskColors[level]} ${position}% ` +
                `${position + percentage}%`
            );
        }

        position += percentage;

        const row = document.createElement("div");

        row.className = "legend-row";

        const label = document.createElement("span");

        const dot = document.createElement("i");

        dot.className = "legend-dot";

        dot.style.background = riskColors[level];

        label.appendChild(dot);

        label.append(
            level[0].toUpperCase() + level.slice(1)
        );

        const value = document.createElement("strong");

        value.textContent = count;

        row.append(label, value);

        legend.appendChild(row);
    }

    $("riskChart").style.background = total
        ? `conic-gradient(${segments.join(",")})`
        : "#26364c";
}

function renderPipeline(nodes = []) {

    document.querySelectorAll(
        "[data-node]"
    ).forEach(element => {

        element.classList.toggle(
            "visited",
            nodes.includes(element.dataset.node)
        );
    });
}

function renderFindings() {

    const search = $("search").value.toLowerCase();

    const filter = $("filter").value;

    const tbody = $("findingsBody");

    tbody.replaceChildren();

    const rows = currentRows.filter(item => {

        const matchesSearch = item.title
            .toLowerCase()
            .includes(search);

        const matchesFilter = filter === "all"
            || item.verdict_status === filter;

        return matchesSearch && matchesFilter;
    });

    for (const item of rows) {

        const row = document.createElement("tr");

        createCell(row, item.title);

        createCell(
            row,
            item.original_severity
        );

        const verdictClass =
            item.verdict_status === "confirmed"
                ? "green"
                : item.verdict_status === "unconfirmed"
                    ? "red"
                    : "yellow";

        createCell(
            row,
            item.verdict_status,
            verdictClass
        );

        createCell(
            row,
            item.decision_source
        );

        createCell(
            row,
            item.final_score == null
                ? "-"
                : Number(item.final_score).toFixed(2)
        );

        tbody.appendChild(row);
    }

    if (!rows.length) {

        const row = document.createElement("tr");

        const cell = createCell(
            row,
            "No matching findings."
        );

        cell.colSpan = 5;

        tbody.appendChild(row);
    }
}

async function loadRun(runId, scanResponse = null) {

    const base = `/api/scans/${encodeURIComponent(runId)}`;

    const [
        details,
        findingsData,
        verdictData,
        risks,
        workflow
    ] = await Promise.all([

        api(base),

        api(`${base}/findings`),

        api(`${base}/verdicts`),

        optionalApi(`${base}/risks`),

        optionalApi(`${base}/workflow`)
    ]);

    const verdicts = verdictData.verdicts || [];

    const findings = findingsData.findings || [];

    const confirmed = verdicts.filter(
        item => item.status === "confirmed"
    ).length;

    const refuted = verdicts.filter(
        item => item.rule_outcome === "refuted"
    ).length;

    const unresolved = Math.max(
        0,
        findings.length - confirmed - refuted
    );

    const ruleDecisions = verdicts.filter(
        item => ["confirmed", "refuted"]
            .includes(item.rule_outcome)
    ).length;

    // Historical runs do not currently expose
    // an authoritative LLM attempt count.

    const llmCalls = scanResponse
        ? scanResponse.llm_calls
        : null;

    $("totalFindings").textContent = findings.length;
    $("confirmed").textContent = confirmed;
    $("refuted").textContent = refuted;
    $("unresolved").textContent = unresolved;

    $("llmCalls").textContent = llmCalls ?? "-";

    $("apiCost").textContent = scanResponse
        ? `$${Number(scanResponse.estimated_cost).toFixed(6)}`
        : "-";

    const denominator = findings.length || 1;

    const rulePercentage =
        ruleDecisions / denominator * 100;

    $("ruleBar").style.width =
        `${rulePercentage}%`;

    $("ruleCoverage").textContent =
        `${rulePercentage.toFixed(2)}%`;

    $("llmBar").style.width = llmCalls === null
        ? "0%"
        : `${Math.min(100, llmCalls / denominator * 100)}%`;

    $("llmCoverage").textContent = llmCalls === null
        ? "Not available for this historical run"
        : `${(llmCalls / denominator * 100).toFixed(2)}%`;

    renderRisk(risks?.summary || {});

    renderPipeline(workflow?.visited_nodes || []);

    const riskById = new Map(
        (risks?.risk_assessments || [])
            .map(item => [item.finding_id, item])
    );

    const verdictById = new Map(
        verdicts.map(item => [item.finding_id, item])
    );

    currentRows = findings.map(finding => {

        const verdict = verdictById.get(
            finding.finding_id
        );

        const risk = riskById.get(
            finding.finding_id
        );

        return {
            title: finding.title,
            original_severity: finding.severity,
            verdict_status: verdict?.status || "pending",
            decision_source: verdict?.decision_source || "-",
            final_score: risk?.final_score ?? null
        };
    });

    currentRows.sort(
        (a, b) => (b.final_score ?? -1)
            - (a.final_score ?? -1)
    );

    renderFindings();

    currentRunId = runId;

    $("reportInfo").textContent =
        `Run: ${runId} | Mode: ${details.mode} | ` +
        `Status: ${details.status}`;

    $("htmlReport").disabled = busy;
    $("pdfReport").disabled = busy;
}

async function loadHistory() {

    const data = await api(
        "/api/scans?limit=30&offset=0"
    );

    const tbody = $("historyBody");

    tbody.replaceChildren();

    for (const scan of data.scans) {

        const row = document.createElement("tr");

        createCell(
            row,
            scan.run_id.slice(0, 12) + "..."
        );

        createCell(row, scan.mode);

        createCell(
            row,
            scan.status,
            scan.status === "completed"
                ? "green"
                : "yellow"
        );

        createCell(
            row,
            new Date(scan.started_at).toLocaleString()
        );

        const cell = document.createElement("td");

        const button = document.createElement("button");

        button.textContent = "View";

        button.className = "secondary";

        button.disabled = busy;

        button.addEventListener("click", async () => {

            if (busy) return;

            setBusy(true);

            currentRunId = null;

            try {

                await loadRun(scan.run_id);

                $("scanMessage").textContent =
                    "Historical assessment loaded.";

            } catch (error) {

                $("scanMessage").textContent =
                    error.message;

            } finally {

                setBusy(false);
            }
        });

        cell.appendChild(button);

        row.appendChild(cell);

        tbody.appendChild(row);
    }
}

async function startScan() {

    if (busy) return;

    setBusy(true);

    currentRunId = null;

    renderPipeline([]);

    $("scanMessage").textContent =
        "Executing CyberVision assessment...";

    try {

        const response = await api("/api/scans", {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({
                lab: $("lab").value,
                mode: $("mode").value,
                offline: true
            })
        });

        await loadRun(
            response.run_id,
            response
        );

        await loadHistory();

        $("scanMessage").textContent =
            `Assessment ${response.status}. ` +
            `${response.total_findings} findings.`;

    } catch (error) {

        $("scanMessage").textContent =
            `Assessment error: ${error.message}`;

    } finally {

        setBusy(false);
    }
}

async function downloadReport(format) {

    if (!currentRunId || busy) return;

    const runId = currentRunId;

    setBusy(true);

    try {

        const response = await fetch(
            `/api/scans/${encodeURIComponent(runId)}` +
            `/reports/${format}`
        );

        if (!response.ok) {

            throw new Error(
                `Report unavailable: HTTP ${response.status}`
            );
        }

        const blob = await response.blob();

        const url = URL.createObjectURL(blob);

        const link = document.createElement("a");

        link.href = url;

        link.download =
            `CyberVision-${runId}.${format}`;

        document.body.appendChild(link);

        link.click();

        link.remove();

        setTimeout(
            () => URL.revokeObjectURL(url),
            1000
        );

        $("reportInfo").textContent =
            `${format.toUpperCase()} report downloaded.`;

    } catch (error) {

        $("reportInfo").textContent = error.message;

    } finally {

        setBusy(false);
    }
}

$("startScan").addEventListener("click", startScan);

$("search").addEventListener("input", renderFindings);

$("filter").addEventListener("change", renderFindings);

$("refreshHistory").addEventListener(
    "click",
    () => loadHistory().catch(error => {
        $("scanMessage").textContent = error.message;
    })
);

$("htmlReport").addEventListener(
    "click",
    () => downloadReport("html")
);

$("pdfReport").addEventListener(
    "click",
    () => downloadReport("pdf")
);

async function initialize() {

    renderRisk({});

    renderFindings();

    await checkHealth();

    try {

        await loadHistory();

    } catch (error) {

        $("scanMessage").textContent = error.message;
    }
}

initialize();