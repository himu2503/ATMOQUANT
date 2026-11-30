<?php
$servername = "193.203.184.166"; // Replace with your server info
$username = "u586956932_Test"; // Replace with your username
$password = "8c^KAEk@L"; // Replace with your password
$dbname = "u586956932_Test"; // Replace with your database name

// Create connection
$conn = new mysqli($servername, $username, $password, $dbname);

// Check connection
if ($conn->connect_error) {
    die("Connection failed: " . $conn->connect_error);
}

// Get date range from query parameters
$startDate = isset($_GET['start_date']) ? $_GET['start_date'] : '1970-01-01';
$endDate = isset($_GET['end_date']) ? $_GET['end_date'] : '2100-12-31';

// Sanitize the date inputs to prevent SQL injection
$startDate = $conn->real_escape_string($startDate);
$endDate = $conn->real_escape_string($endDate);

// Fetch data including latitude, longitude, temperature, etc.
$sql = "SELECT date, time, temperature, humidity, latitude, longitude 
        FROM your_table 
        WHERE date BETWEEN '$startDate' AND '$endDate' 
        ORDER BY date DESC, time DESC";
$result = $conn->query($sql);

$data = array();
while ($row = $result->fetch_assoc()) {
    $data[] = $row;
}

// Set the content type to JSON
header('Content-Type: application/json');

// Output the data as JSON
echo json_encode($data, JSON_PRETTY_PRINT);

$conn->close();
?>
