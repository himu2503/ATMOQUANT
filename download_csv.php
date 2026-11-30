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

header('Content-Type: text/csv');
header('Content-Disposition: attachment;filename=data.csv');

$output = fopen("php://output", "w");
fputcsv($output, array('Date', 'Time', 'Temperature', 'Humidity', 'Latitude', 'Longitude'));

$sql = "SELECT date, time, temperature, humidity, latitude, longitude FROM your_table";
$result = $conn->query($sql);

if ($result->num_rows > 0) {
    while($row = $result->fetch_assoc()) {
        fputcsv($output, $row);
    }
}

fclose($output);
$conn->close();
?>
