<?php
// Replace with your MySQL credentials
$servername = "193.203.184.166";
$username = "u586956932_Test";
$password = "8c^KAEk@L";
$dbname = "u586956932_Test";

// Create connection
$conn = new mysqli($servername, $username, $password, $dbname);

// Check connection
if ($conn->connect_error) {
    die("Connection failed: " . $conn->connect_error);
}

// Get data from the ESP32 request
if(isset($_POST['temperature']) && isset($_POST['humidity']) && isset($_POST['latitude']) && isset($_POST['longitude']) && isset($_POST['date']) && isset($_POST['time'])) {
    $temperature = floatval($_POST['temperature']);
    $humidity = floatval($_POST['humidity']);
    $latitude = floatval($_POST['latitude']);
    $longitude = floatval($_POST['longitude']);
    $date = trim($_POST['date']);
    $time = trim($_POST['time']);

    // Fallback if GPS has not yet acquired satellite lock
    if ($date === 'N/A' || empty($date)) {
        $date = date('Y-m-d');
    }
    if ($time === 'N/A' || empty($time)) {
        $time = date('H:i:s');
    }

    // Use prepared statements to insert the data
    $stmt = $conn->prepare("INSERT INTO your_table (date, time, temperature, humidity, latitude, longitude) VALUES (?, ?, ?, ?, ?, ?)");
    $stmt->bind_param("ssdddd", $date, $time, $temperature, $humidity, $latitude, $longitude);

    if ($stmt->execute()) {
        echo "Data inserted successfully";
    } else {
        echo "Error: " . $stmt->error;
    }

    $stmt->close();
} else {
    echo "Incomplete data provided.";
}

$conn->close();
?>
