<?php
$servername = "193.203.184.166";
$username = "u586956932_Test";
$password = "8c^KAEk@L";
$dbname = "u586956932_Test";

// Security key
$security_key = "Atmoquant_2024";

// Check if the security key is provided and correct
if (isset($_POST['security_key'])) {
    if ($_POST['security_key'] === $security_key) {
        // Create connection
        $conn = new mysqli($servername, $username, $password, $dbname);

        // Check connection
        if ($conn->connect_error) {
            die("Connection failed: " . $conn->connect_error);
        }

        $sql = "DELETE FROM your_table"; // Replace 'your_table' with your actual table name
        if ($conn->query($sql) === TRUE) {
            echo "All data deleted successfully";
        } else {
            echo "Error deleting data: " . $conn->error;
        }

        $conn->close();
    } else {
        echo "Invalid security key.";
    }
} else {
    echo "Security key not provided.";
}
?>
