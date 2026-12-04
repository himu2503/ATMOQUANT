document.addEventListener("DOMContentLoaded", () => {
    const deviceSelect = document.getElementById("deviceSelect");
    const plotTypeSelect = document.getElementById("plotType");
    const dateRangeContainer = document.getElementById("dateRangeContainer");
    const datePickerContainer = document.getElementById("datePickerContainer");
    const datePicker = document.getElementById("datePicker");
    const rangeButtons = document.querySelectorAll(".range-pill");
    let selectedRange = "all";
    let myChart = null;
    let lastData = null;
    let lastPlotType = "datewise";

    function getSelectedDevice() {
        return deviceSelect ? deviceSelect.value : "all";
    }

    async function loadDevices() {
        if (!deviceSelect) return;
        try {
            const res = await fetch("fetch_devices.php");
            const devices = await res.json();
            const current = deviceSelect.value || "all";
            deviceSelect.innerHTML = '<option value="all">All Devices</option>';
            devices.forEach((dev) => {
                const opt = document.createElement("option");
                opt.value = dev.device_id;
                opt.textContent = dev.device_id;
                deviceSelect.appendChild(opt);
            });
            if ([...deviceSelect.options].some((o) => o.value === current)) {
                deviceSelect.value = current;
            }
        } catch (err) {
            console.error("Error fetching devices:", err);
        }
    }

    async function refreshChart() {
        const plotType = plotTypeSelect.value;
        const date = plotType === "timewise" ? datePicker.value : "";
        const data = await fetchData(plotType, date, selectedRange, getSelectedDevice());
        createChart(data, plotType);
    }

    function getChartThemeColors() {
        const isDark = document.documentElement.getAttribute("data-theme") === "dark";
        return {
            textColor: isDark ? "#cbd5e1" : "#334155",
            gridColor: isDark ? "rgba(148, 163, 184, 0.14)" : "rgba(15, 23, 42, 0.08)"
        };
    }

    if (deviceSelect) {
        deviceSelect.addEventListener("change", refreshChart);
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
        await refreshChart();
    });

    rangeButtons.forEach((btn) => {
        btn.addEventListener("click", async () => {
            selectedRange = btn.getAttribute("data-range") || "all";
            rangeButtons.forEach((b) => b.classList.remove("active"));
            btn.classList.add("active");
            if (plotTypeSelect.value === "datewise") {
                await refreshChart();
            }
        });
    });

    datePicker.addEventListener("change", async () => {
        if (plotTypeSelect.value === "timewise") {
            await refreshChart();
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
    loadDevices();
    refreshChart();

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

async function fetchData(plotType, date = '', range = 'all', deviceId = 'all') {
    try {
        const devParam = encodeURIComponent(deviceId || 'all');
        const url = plotType === 'datewise'
            ? `fetch_datewise_data.php?range=${encodeURIComponent(range)}&device_id=${devParam}`
            : `fetch_timewise_data.php?date=${encodeURIComponent(date)}&device_id=${devParam}`;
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
