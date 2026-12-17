// Configura o gráfico do painel e os campos dependentes.
document.addEventListener("DOMContentLoaded", () => {
  const dataElement = document.getElementById("chart-data");
  const canvas = document.getElementById("expensesChart");
  if (dataElement && canvas && window.Chart) {
    const data = JSON.parse(dataElement.textContent);
    new Chart(canvas, {
      type: "doughnut",
      data: {
        labels: data.labels,
        datasets: [{ data: data.values.map(v => v / 100), backgroundColor: ["#25e4ff", "#9b72ff", "#38e6a5", "#ff668e", "#ffbd5c", "#5b8cff", "#e879f9"], borderColor: "#0d1426", borderWidth: 3, hoverOffset: 12 }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { position: "bottom", labels: { color: "#aab4c5", padding: 18, usePointStyle: true, pointStyle: "circle" } } }, animation: { animateRotate: true, duration: 1300 }
      }
    });
  }

  const tipo = document.getElementById("tipo");
  const categoria = document.getElementById("categoria");
  function filtrarCategorias() {
    if (!tipo || !categoria) return;
    const opcoes = [...categoria.options];
    opcoes.forEach(opcao => {
      opcao.hidden = opcao.dataset.tipo !== tipo.value;
    });
    const atual = categoria.selectedOptions[0];
    if (!atual || atual.dataset.tipo !== tipo.value) {
      const primeira = opcoes.find(opcao => opcao.dataset.tipo === tipo.value);
      if (primeira) categoria.value = primeira.value;
    }
  }
  if (tipo && categoria) {
    tipo.addEventListener("change", filtrarCategorias);
    filtrarCategorias();
  }
});
