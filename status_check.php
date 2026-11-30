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

// Query to get the most recent data
$sql = "SELECT date, time FROM your_table ORDER BY id DESC LIMIT 1";
$result = $conn->query($sql);

if ($result->num_rows > 0) {
    $row = $result->fetch_assoc();
    $lastDateTime = $row['date'] . ' ' . $row['time'];
    $lastTime = strtotime($lastDateTime);

    // Get current time
    $currentTime = time();

    // High responsiveness: if data arrived within the last 30 seconds, device is online
    if (($currentTime - $lastTime) <= 30) {
        echo json_encode(['status' => 'online']);
    } else {
        echo json_encode(['status' => 'offline']);
    }
} else {
    echo json_encode(['status' => 'offline']);
}

$conn->close();
?>
