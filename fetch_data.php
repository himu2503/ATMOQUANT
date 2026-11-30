<?php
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

$sql = "SELECT * FROM your_table ORDER BY id DESC LIMIT 1"; // Fetch last updated data
$result = $conn->query($sql);

if ($result->num_rows > 0) {
    $row = $result->fetch_assoc();
    echo json_encode($row);
} else {
    echo json_encode(["date" => "N/A", "time" => "N/A", "temperature" => "N/A", "humidity" => "N/A", "latitude" => "N/A", "longitude" => "N/A"]);
}

$conn->close();
?>
