// Function to open the security key modal
function openModal() {
    document.getElementById("securityModal").style.display = "block";
}

// Function to close the security key modal
function closeModal() {
    document.getElementById("securityModal").style.display = "none";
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
    fetch("status_check.php")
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
    fetch("fetch_data.php")
        .then(response => response.json())
        .then(data => {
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
    // Immediate check on page load
    checkDeviceConnection();
    loadLatestData();

    // High-responsiveness polling every 1000ms (1 second)
    setInterval(() => {
        checkDeviceConnection();
        loadLatestData();
    }, 1000);
});

// Download data in CSV format
function downloadCSV() {
    window.location.href = "download_csv.php";
}
