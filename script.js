// Function to open the security key modal
function openModal() {
    document.getElementById("securityModal").style.display = "block";
}

// Function to close the security key modal
function closeModal() {
    document.getElementById("securityModal").style.display = "none";
}

function getSelectedDevice() {
    const sel = document.getElementById("deviceSelect");
    return sel ? sel.value : "all";
}

// Populate device dropdown without losing current selection
function loadDevices() {
    const sel = document.getElementById("deviceSelect");
    if (!sel) return;

    fetch("fetch_devices.php")
        .then(response => response.json())
        .then(devices => {
            const current = sel.value || "all";
            sel.innerHTML = '<option value="all">All Devices (Latest)</option>';
            devices.forEach(dev => {
                const opt = document.createElement("option");
                opt.value = dev.device_id;
                opt.textContent = `${dev.device_id} (${dev.status === "online" ? "Online" : "Offline"})`;
                sel.appendChild(opt);
            });
            if ([...sel.options].some(o => o.value === current)) {
                sel.value = current;
            }
        })
        .catch(error => console.error("Error fetching devices:", error));
}

// Function to validate the security key and proceed with data deletion
function validateKey() {
    const securityKey = document.getElementById("securityKey").value;
    if (securityKey === "Atmoquant_2024") {
        if (confirm("Are you sure you want to delete all data?")) {
            fetch("delete_data.php", {
                method: "POST",
                headers: {
                    'Content-Type': 'application/x-www-form-urlencoded',
                },
                body: new URLSearchParams({
                    'security_key': securityKey
                })
            }).then(response => response.text())
              .then(data => {
                  alert(data);
                  closeModal();
                  location.reload();
              }).catch(error => console.error("Error deleting data:", error));
        }
    } else {
        document.getElementById("modalMessage").textContent = "Invalid security key.";
    }
}

// Function to check device connection status from the server
function checkDeviceConnection() {
    const deviceId = encodeURIComponent(getSelectedDevice());
    fetch(`status_check.php?device_id=${deviceId}`)
        .then(response => response.json())
        .then(data => {
            updateConnectionStatus(data.status);
        })
        .catch(error => {
            console.error("Error checking device connection:", error);
            updateConnectionStatus("offline");
        });
}

// Function to update the connection indicator and text
function updateConnectionStatus(status) {
    const connectionIndicator = document.getElementById("connection-indicator");
    const connectionText = document.getElementById("connection-text");

    if (status === 'online') {
        connectionIndicator.classList.remove("offline");
        connectionIndicator.classList.add("online");
        connectionText.textContent = "Device is connected to the server";
    } else {
        connectionIndicator.classList.remove("online");
        connectionIndicator.classList.add("offline");
        connectionText.textContent = "Device is disconnected from the server";
    }
}

// Fetch the last updated data from the server and display it
function loadLatestData() {
    const deviceId = encodeURIComponent(getSelectedDevice());
    fetch(`fetch_data.php?device_id=${deviceId}`)
        .then(response => response.json())
        .then(data => {
            const devEl = document.getElementById("device-id");
            if (devEl && data.device_id !== undefined) devEl.textContent = data.device_id;
            if (data.date) document.getElementById("date").textContent = data.date;
            if (data.time) document.getElementById("time").textContent = data.time;
            if (data.temperature !== undefined) document.getElementById("temperature").textContent = data.temperature + " °C";
            if (data.humidity !== undefined) document.getElementById("humidity").textContent = data.humidity + " %";
            if (data.latitude !== undefined) document.getElementById("latitude").textContent = data.latitude;
            if (data.longitude !== undefined) document.getElementById("longitude").textContent = data.longitude;
        })
        .catch(error => console.error("Error fetching data:", error));
}

document.addEventListener("DOMContentLoaded", () => {
    loadDevices();
    checkDeviceConnection();
    loadLatestData();

    const sel = document.getElementById("deviceSelect");
    if (sel) {
        sel.addEventListener("change", () => {
            checkDeviceConnection();
            loadLatestData();
        });
    }

    // High-responsiveness polling every 1000ms (1 second)
    setInterval(() => {
        checkDeviceConnection();
        loadLatestData();
    }, 1000);

    // Refresh device list every 5 seconds
    setInterval(loadDevices, 5000);
});

// Download data in CSV format
function downloadCSV() {
    const deviceId = encodeURIComponent(getSelectedDevice());
    window.location.href = `download_csv.php?device_id=${deviceId}`;
}
