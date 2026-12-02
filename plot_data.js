document.addEventListener("DOMContentLoaded", () => {
    const plotTypeSelect = document.getElementById("plotType");
    const dateRangeContainer = document.getElementById("dateRangeContainer");
    const datePickerContainer = document.getElementById("datePickerContainer");
    const datePicker = document.getElementById("datePicker");
    const rangeButtons = document.querySelectorAll(".range-pill");
    let selectedRange = "all";
    let myChart = null;
    let lastData = null;
    let lastPlotType = "datewise";

    function getChartThemeColors() {
        const isDark = document.documentElement.getAttribute("data-theme") === "dark";
        return {
            textColor: isDark ? "#cbd5e1" : "#334155",
            gridColor: isDark ? "rgba(148, 163, 184, 0.14)" : "rgba(15, 23, 42, 0.08)"
        };
    }

    plotTypeSelect.addEventListener("change", async (event) => {
        const plotType = event.target.value;
        const isTimewise = plotType === "timewise";
        datePickerContainer.style.display = isTimewise ? "flex" : "none";
        if (dateRangeContainer) {
            dateRangeContainer.style.display = isTimewise ? "none" : "flex";
        }
        if (isTimewise && !datePicker.value) {
            datePicker.value = new Date().toISOString().split('T')[0];
        }
        const date = isTimewise ? datePicker.value : '';
        const data = await fetchData(plotType, date, selectedRange);
        createChart(data, plotType);
    });

    rangeButtons.forEach((btn) => {
        btn.addEventListener("click", async () => {
            selectedRange = btn.getAttribute("data-range") || "all";
            rangeButtons.forEach((b) => b.classList.remove("active"));
            btn.classList.add("active");
            if (plotTypeSelect.value === "datewise") {
                const data = await fetchData("datewise", "", selectedRange);
                createChart(data, "datewise");
            }
        });
    });

    datePicker.addEventListener("change", async () => {
        if (plotTypeSelect.value === "timewise") {
            const data = await fetchData('timewise', datePicker.value, selectedRange);
            createChart(data, 'timewise');
        }
    });

    window.addEventListener("themechange", () => {
        if (myChart && lastData) {
            const colors = getChartThemeColors();
            myChart.options.plugins.legend.labels.color = colors.textColor;
            myChart.options.scales.x.ticks.color = colors.textColor;
            myChart.options.scales.x.grid.color = colors.gridColor;
            myChart.options.scales.y.ticks.color = colors.textColor;
            myChart.options.scales.y.grid.color = colors.gridColor;
            myChart.update();
        }
    });

    // Initial load on page open
    fetchData('datewise', '', selectedRange).then(data => createChart(data, 'datewise'));

    function createChart(data, plotType) {
        lastData = data;
        lastPlotType = plotType;
        const ctx = document.getElementById('dataChart').getContext('2d');
        const colors = getChartThemeColors();

        if (myChart) {
            myChart.destroy();
        }

        const chartData = {
            labels: data.labels,
            datasets: [
                {
                    label: 'Temperature (°C)',
                    data: data.temperatures,
                    borderColor: '#f43f5e',
                    backgroundColor: 'rgba(244, 63, 94, 0.15)',
                    borderWidth: 2.5,
                    tension: 0.25,
                    pointRadius: 3,
                    pointHoverRadius: 5,
                    spanGaps: false,
                    fill: false
                },
                {
                    label: 'Humidity (%)',
                    data: data.humidities,
                    borderColor: '#3b82f6',
                    backgroundColor: 'rgba(59, 130, 246, 0.15)',
                    borderWidth: 2.5,
                    tension: 0.25,
                    pointRadius: 3,
                    pointHoverRadius: 5,
                    spanGaps: false,
                    fill: false
                }
            ]
        };

        const chartOptions = {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    labels: {
                        color: colors.textColor,
                        font: { size: 13, weight: '600' }
                    }
                }
            },
            scales: {
                x: {
                    type: plotType === 'datewise' ? 'category' : 'time',
                    time: {
                        unit: 'minute',
                        tooltipFormat: 'll HH:mm'
                    },
                    ticks: {
                        color: colors.textColor,
                        maxRotation: 45,
                        minRotation: 25
                    },
                    grid: {
                        color: colors.gridColor
                    }
                },
                y: {
                    beginAtZero: true,
                    ticks: {
                        color: colors.textColor
                    },
                    grid: {
                        color: colors.gridColor
                    }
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

async function fetchData(plotType, date = '', range = 'all') {
    try {
        const url = plotType === 'datewise'
            ? `fetch_datewise_data.php?range=${encodeURIComponent(range)}`
            : `fetch_timewise_data.php?date=${encodeURIComponent(date)}`;
        const response = await fetch(url);
        if (!response.ok) throw new Error('Network response was not ok');

        const text = await response.text();
        const data = JSON.parse(text);
        return data;
    } catch (error) {
        console.error('Error fetching data:', error);
        return { labels: [], temperatures: [], humidities: [] };
    }
}
