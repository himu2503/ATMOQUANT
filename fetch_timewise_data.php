<?php
$servername = "193.203.184.166";
$username = "u586956932_Test";
$password = "8c^KAEk@L";
$dbname = "u586956932_Test";

$conn = new mysqli($servername, $username, $password, $dbname);

if ($conn->connect_error) {
    die("Connection failed: " . $conn->connect_error);
}

if (isset($_GET['date'])) {
    $date = $_GET['date'];
    $sql = "SELECT time, temperature, humidity FROM your_table WHERE date = '$date' ORDER BY time";
    $result = $conn->query($sql);

    $data = array('labels' => array(), 'temperatures' => array(), 'humidities' => array());

    if ($result->num_rows > 0) {
        while ($row = $result->fetch_assoc()) {
            $data['labels'][] = $row['time'];
            $data['temperatures'][] = $row['temperature'];
            $data['humidities'][] = $row['humidity'];
        }
    }
    
    // Convert labels (times) to ISO 8601 format for Chart.js
    $data['labels'] = array_map(function($time) {
        return date('c', strtotime($time)); // Convert to ISO 8601 format
    }, $data['labels']);

    echo json_encode($data);
} else {
    echo json_encode(array('labels' => [], 'temperatures' => [], 'humidities' => []));
}

$conn->close();
?>
