document.addEventListener("DOMContentLoaded", () => {
    const plotTypeSelect = document.getElementById("plotType");
    const datePickerContainer = document.getElementById("datePickerContainer");
    const datePicker = document.getElementById("datePicker");
    let myChart = null; // Initialize myChart as null

    plotTypeSelect.addEventListener("change", async (event) => {
        const plotType = event.target.value;
        datePickerContainer.style.display = plotType === "timewise" ? "block" : "none";
        if (plotType === "timewise" && !datePicker.value) {
            datePicker.value = new Date().toISOString().split('T')[0];
        }
        const date = plotType === "timewise" ? datePicker.value : '';
        const data = await fetchData(plotType, date);
        createChart(data, plotType);
    });

    datePicker.addEventListener("change", async () => {
        if (plotTypeSelect.value === "timewise") {
            const data = await fetchData('timewise', datePicker.value);
            createChart(data, 'timewise');
        }
    });

    // Initial load on page open
    fetchData('datewise').then(data => createChart(data, 'datewise'));

    function createChart(data, plotType) {
        const ctx = document.getElementById('dataChart').getContext('2d');

        // Destroy the previous chart instance if it exists
        if (myChart) {
            myChart.destroy();
        }

        const chartData = {
            labels: data.labels,
            datasets: [
                {
                    label: 'Temperature (°C)',
                    data: data.temperatures,
                    borderColor: 'rgba(255, 99, 132, 1)',
                    backgroundColor: 'rgba(255, 99, 132, 0.2)',
                    borderWidth: 2,
                    fill: false
                },
                {
                    label: 'Humidity (%)',
                    data: data.humidities,
                    borderColor: 'rgba(54, 162, 235, 1)',
                    backgroundColor: 'rgba(54, 162, 235, 0.2)',
                    borderWidth: 2,
                    fill: false
                }
            ]
        };

        const chartOptions = {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                x: {
                    type: plotType === 'datewise' ? 'category' : 'time',
                    time: {
                        unit: 'minute',
                        tooltipFormat: 'll HH:mm'
                    },
                    ticks: {
                        maxRotation: 45,
                        minRotation: 30
                    }
                },
                y: {
                    beginAtZero: true
                }
            }
        };

        myChart = new Chart(ctx, {
            type: 'line',
            data: chartData,
            options: chartOptions
        });
    }
});

async function fetchData(plotType, date = '') {
    try {
        const url = plotType === 'datewise' ? 'fetch_datewise_data.php' : `fetch_timewise_data.php?date=${encodeURIComponent(date)}`;
        const response = await fetch(url);
        if (!response.ok) throw new Error('Network response was not ok');
        
        const text = await response.text();
        console.log('Raw response:', text); // Log raw response for debugging
        const data = JSON.parse(text);
        console.log('Parsed data:', data); // Log parsed data for debugging
        return data;
    } catch (error) {
        console.error('Error fetching data:', error);
        return { labels: [], temperatures: [], humidities: [] };
    }
}
