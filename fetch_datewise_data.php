<?php
$servername = "193.203.184.166";
$username = "u586956932_Test";
$password = "8c^KAEk@L";
$dbname = "u586956932_Test";

$conn = new mysqli($servername, $username, $password, $dbname);

if ($conn->connect_error) {
    die("Connection failed: " . $conn->connect_error);
}

$sql = "SELECT date, AVG(temperature) as avg_temp, AVG(humidity) as avg_humid FROM your_table GROUP BY date";
$result = $conn->query($sql);

$data = array('labels' => array(), 'temperatures' => array(), 'humidities' => array());

if ($result->num_rows > 0) {
    while ($row = $result->fetch_assoc()) {
        $data['labels'][] = $row['date'];
        $data['temperatures'][] = $row['avg_temp'];
        $data['humidities'][] = $row['avg_humid'];
    }
}

echo json_encode($data);

$conn->close();
?>
