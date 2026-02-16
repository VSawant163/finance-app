// static/js/dashboard.js
// Parses JSON payload from template and renders charts + modal + export

(function() {
  // parse server payload (safe JSON)
  const payloadEl = document.getElementById('dashboard-data');
  if (!payloadEl) {
    console.error('dashboard-data not found');
    return;
  }

  let payload;
  try {
    payload = JSON.parse(payloadEl.textContent);
  } catch (e) {
    console.error('Invalid dashboard payload', e);
    return;
  }

  const expenseData     = payload.expense_breakdown || {};
  const weeklyLabels    = payload.weekly_labels || [];
  const weeklyData      = payload.weekly_values || [];
  const trendLabels     = payload.trend_labels || [];
  const trendData       = payload.trend_values || [];
  const budgetPercent   = Number(payload.budget_percent || 0);
  const budgetRemaining = payload.budget_remaining || "";
  const addUrl          = payload.addUrl;
  const exportUrl       = payload.exportUrl;

  // --- PIE CHART ---
  (function renderPie(){
    const ctx = document.getElementById("pieChart");
    if (!ctx) return;
    const labels = Object.keys(expenseData);
    const values = Object.values(expenseData);
    const colors = ["#6366F1","#60A5FA","#34D399","#F97316","#F87171","#A78BFA","#FCD34D"];

    new Chart(ctx, {
      type: "pie",
      data: { labels, datasets: [{ data: values, backgroundColor: colors, borderWidth: 0 }] },
      options: { plugins: { legend: { display: false } } }
    });

    const legend = document.getElementById("pieLegend");
    if (legend) {
      labels.forEach((label, i) => {
        const div = document.createElement("div");
        div.className = "flex items-center gap-2 text-sm text-slate-600 dark:text-slate-300";
        div.innerHTML = `<span class="w-3 h-3 rounded-full" style="background:${colors[i]}"></span> ${label} — ₹${values[i] || 0}`;
        legend.appendChild(div);
      });
    }
  })();

  // --- BUDGET RING ---
  (function renderBudget(){
    const ctx = document.getElementById("budgetRing");
    if (!ctx) return;
    const used = Math.max(0, Math.min(100, budgetPercent));
    const remain = 100 - used;

    new Chart(ctx, {
      type: "doughnut",
      data: {
        labels: ["Used","Remaining"],
        datasets: [{ data: [used, remain], backgroundColor: ["#6366F1","#E0E7FF"], borderWidth: 0 }]
      },
      options: {
        cutout: "78%",
        plugins: { legend: { display: false }, tooltip: { enabled: false } }
      }
    });

    const center = document.getElementById("budgetCenterText");
    if (center) center.innerText = used + "%";
  })();

  // --- WEEKLY BAR CHART ---
  (function renderBar(){
    const ctx = document.getElementById("barChart");
    if (!ctx) return;
    new Chart(ctx, {
      type: "bar",
      data: {
        labels: weeklyLabels,
        datasets: [{
          label: "Spent",
          data: weeklyData,
          backgroundColor: "#60A5FA",
          borderRadius: 6,
          maxBarThickness: 40
        }]
      },
      options: { plugins: { legend: { display: false } } }
    });
  })();

  // --- TREND LINE CHART ---
  (function renderLine(){
    const ctx = document.getElementById("lineChart");
    if (!ctx) return;
    new Chart(ctx, {
      type: "line",
      data: {
        labels: trendLabels,
        datasets: [{
          label: "Trend",
          data: trendData,
          fill: true,
          backgroundColor: "rgba(99,102,241,0.08)",
          borderColor: "#6366F1",
          tension: 0.35,
          pointRadius: 3
        }]
      },
      options: { plugins: { legend: { display: false } } }
    });
  })();

  // --- QUICK ADD MODAL LOGIC ---
  (function modalLogic(){
    const modal = document.getElementById("quick-add-modal");
    const openBtn = document.getElementById("quick-add-open");
    const closeBtn = document.getElementById("quick-add-close");
    const cancelBtn = document.getElementById("quick-add-cancel");
    const backdrop = document.getElementById("quick-add-backdrop");
    const form = document.getElementById("quick-add-form");

    if (!modal || !openBtn || !form) return;

    const show = () => { modal.classList.remove("hidden"); modal.classList.add("flex"); };
    const hide = () => { modal.classList.add("hidden"); modal.classList.remove("flex"); };

    openBtn.addEventListener("click", show);
    closeBtn && closeBtn.addEventListener("click", hide);
    cancelBtn && cancelBtn.addEventListener("click", hide);
    backdrop && backdrop.addEventListener("click", hide);

    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      const data = Object.fromEntries(new FormData(form).entries());
      try {
        const res = await fetch(addUrl, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(data)
        });
        const json = await res.json();
        if (json.success) {
          location.reload();
        } else {
          alert(json.error || "Failed to add transaction");
        }
      } catch (err) {
        console.error(err);
        alert("Network error");
      }
    });
  })();

  // --- EXPORT CSV ---
  (function wireExport(){
    const btn = document.getElementById("export-btn");
    if (!btn) return;
    btn.addEventListener("click", () => {
      window.location = exportUrl;
    });
  })();

})();
