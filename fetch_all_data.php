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

$sql = "SELECT * FROM your_table ORDER BY date ASC, time ASC"; // Fetch all data sorted by date and time
$result = $conn->query($sql);

$data = array();
while ($row = $result->fetch_assoc()) {
    $data[] = $row;
}

// Set content type to JSON
header('Content-Type: application/json');

// Output data as JSON
echo json_encode($data, JSON_PRETTY_PRINT);

$conn->close();
?>
