(function () {
    "use strict";

    var dataEl = document.getElementById("dashboard-chart-data");
    if (!dataEl || typeof Chart === "undefined") {
        return;
    }

    var data = JSON.parse(dataEl.textContent);

    function hexToRgba(hex, alpha) {
        var r = parseInt(hex.slice(1, 3), 16);
        var g = parseInt(hex.slice(3, 5), 16);
        var b = parseInt(hex.slice(5, 7), 16);
        return "rgba(" + r + ", " + g + ", " + b + ", " + alpha + ")";
    }

    function formatCurrency(value) {
        return value.toLocaleString("pt-BR", {
            style: "currency",
            currency: "BRL"
        });
    }

    function sum(values) {
        return values.reduce(function (a, b) {
            return a + b;
        }, 0);
    }

    function barChart(id, dataset, label) {
        var canvas = document.getElementById(id);
        if (!canvas) {
            return;
        }
        new Chart(canvas, {
            type: "bar",
            data: {
                labels: dataset.labels,
                datasets: [{
                    label: label,
                    data: dataset.data,
                    backgroundColor: dataset.colors.map(function (c) {
                        return hexToRgba(c, 0.5);
                    }),
                    borderColor: dataset.colors.map(function (c) {
                        return hexToRgba(c, 1);
                    }),
                    borderWidth: 1
                }]
            },
            options: {
                responsive: true,
                indexAxis: "y",
                plugins: { legend: { labels: { font: { size: 12 } } } },
                layout: { padding: 0 }
            }
        });
    }

    function doughnut(id, labels, values, colors) {
        var canvas = document.getElementById(id);
        if (!canvas) {
            return;
        }
        var total = sum(values);

        new Chart(canvas, {
            type: "doughnut",
            data: {
                labels: labels,
                datasets: [{
                    data: values,
                    backgroundColor: colors,
                    borderWidth: 0
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                cutout: "72%",
                plugins: {
                    legend: { position: "bottom" },
                    tooltip: {
                        callbacks: {
                            label: function (context) {
                                var pct = total > 0
                                    ? (context.raw / total * 100).toFixed(1).replace(".", ",")
                                    : "0,0";
                                return context.label + ": " + formatCurrency(context.raw) + " (" + pct + "%)";
                            }
                        }
                    }
                }
            }
        });
    }

    function setText(id, text) {
        var el = document.getElementById(id);
        if (el) {
            el.textContent = text;
        }
    }

    function setPercent(id, part, total) {
        setText(id, total > 0
            ? (part / total * 100).toFixed(1).replace(".", ",") + "%"
            : "0,0%");
    }

    barChart("expenses-essential-month", data.essential, "Despesas Essenciais");
    barChart("expenses-non-essential-month", data.nonEssential, "Despesas Não Essenciais");

    var essentialTotal = sum(data.essential.data);
    var nonEssentialTotal = sum(data.nonEssential.data);
    var expenseTotal = essentialTotal + nonEssentialTotal;
    doughnut(
        "essentials-superfluous",
        ["Essenciais", "Supérfluas"],
        [essentialTotal, nonEssentialTotal],
        ["rgb(0, 47, 255)", "rgb(245, 9, 60)"]
    );
    setText("ess-value", formatCurrency(essentialTotal));
    setText("noness-value", formatCurrency(nonEssentialTotal));
    setPercent("ess-pct", essentialTotal, expenseTotal);
    setPercent("noness-pct", nonEssentialTotal, expenseTotal);

    var fixedTotal = sum(data.fixed.data);
    var variableTotal = sum(data.variable.data);
    var spendingTotal = fixedTotal + variableTotal;
    doughnut(
        "fixed-variable",
        ["Fixas", "Variáveis"],
        [fixedTotal, variableTotal],
        ["rgb(255, 159, 64)", "rgb(54, 162, 235)"]
    );
    setText("fix-value", formatCurrency(fixedTotal));
    setText("var-value", formatCurrency(variableTotal));
    setPercent("fix-pct", fixedTotal, spendingTotal);
    setPercent("var-pct", variableTotal, spendingTotal);

    var yearCanvas = document.getElementById("expenses-incomes-year");
    if (yearCanvas) {
        new Chart(yearCanvas, {
            type: "line",
            data: {
                labels: data.year.labels,
                datasets: [
                    {
                        label: "Receitas",
                        data: data.year.incomes,
                        borderColor: "rgb(0, 47, 255)",
                        borderWidth: 1,
                        tension: 0.35
                    },
                    {
                        label: "Despesas",
                        data: data.year.expenses,
                        borderColor: "rgb(245, 9, 60)",
                        borderWidth: 1,
                        tension: 0.35
                    }
                ]
            },
            options: {
                responsive: true,
                plugins: { legend: { labels: { font: { size: 12 } } } },
                layout: { padding: 0 },
                scales: {
                    y: {
                        beginAtZero: false,
                        ticks: {
                            callback: function (value) {
                                return value.toLocaleString("pt-BR", {
                                    style: "currency",
                                    currency: "BRL",
                                    maximumFractionDigits: 0
                                });
                            }
                        }
                    }
                }
            }
        });
    }
})();
