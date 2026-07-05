const filtersForm = document.getElementById("filters");
const statusEl = document.getElementById("status");
const tableBody = document.querySelector("#results-table tbody");
const productSelect = document.getElementById("produit_key");
const modelSelect = document.getElementById("model");
const modelHeader = document.getElementById("selected-model-header");
const activeModelEl = document.getElementById("active-model");
const activeProductEl = document.getElementById("active-product");
const activeCountEl = document.getElementById("active-count");
const avgRealEl = document.getElementById("avg-real");
const avgForecastEl = document.getElementById("avg-forecast");
const emptyState = document.getElementById("empty-state");
const alertStatusEl = document.getElementById("alert-status");
const alertSoldNotForecastCountEl = document.getElementById("alert-sold-not-forecast-count");
const alertForecastNotSoldCountEl = document.getElementById("alert-forecast-not-sold-count");
const alertSoldNotForecastListEl = document.getElementById("alert-sold-not-forecast-list");
const alertForecastNotSoldListEl = document.getElementById("alert-forecast-not-sold-list");

const modelLabels = {
    rf: "Random Forest",
    prophet: "Prophet",
    prophet_events: "Prophet with events",
};
const monthLabels = ["Jan", "Fev", "Mar", "Avr", "Mai", "Jun", "Jul", "Aou", "Sep", "Oct", "Nov", "Dec"];

const productNameMap = {};

function formatNumber(value) {
    if (value === null || value === undefined || value === "") return "-";
    return Number(value).toLocaleString("fr-FR");
}

async function loadData() {
    const formData = new FormData(filtersForm);
    const params = new URLSearchParams();
    const produitKey = formData.get("produit_key");
    const year = formData.get("year");
    const model = formData.get("model");

    if (produitKey) params.append("produit_key", produitKey);
    if (year) params.append("year", year);
    if (model) params.append("model", model);

    const modelLabel = modelLabels[model] ?? model;
    modelHeader.textContent = `${modelLabel} forecast`;
    activeModelEl.textContent = modelLabel;
    activeProductEl.textContent = produitKey
        ? (productNameMap[produitKey] || produitKey)
        : "Tous";

    statusEl.textContent = "Chargement...";
    tableBody.innerHTML = "";
    emptyState.classList.add("hidden");
    avgRealEl.textContent = "-";
    avgForecastEl.textContent = "-";

    try {
        const response = await fetch(`/api/forecasts/comparison?${params.toString()}`);
        const payload = await response.json();

        if (!response.ok) {
            throw new Error(payload.error || "Erreur API");
        }

        statusEl.textContent = `${payload.count} ligne(s) chargée(s).`;
        activeCountEl.textContent = String(payload.count);

        if (payload.count === 0) {
            emptyState.classList.remove("hidden");
        }

        const realValues = [];
        const forecastValues = [];

        for (const item of payload.items) {
            const real = item.real_quantity;
            const forecast = item.selected_forecast;
            if (real !== null && real !== undefined) realValues.push(Number(real));
            if (forecast !== null && forecast !== undefined) forecastValues.push(Number(forecast));
            const delta = (real !== null && real !== undefined && forecast !== null && forecast !== undefined)
                ? Number(forecast) - Number(real)
                : null;

            const productLabel = item.nom_produit || item.produit_key || "";

            const row = document.createElement("tr");
            row.innerHTML = `
                <td>${productLabel}</td>
                <td>${item.year ?? ""}</td>
                <td>${monthLabels[(item.month ?? 1) - 1] ?? item.month ?? ""}</td>
                <td>${formatNumber(real)}</td>
                <td>${formatNumber(forecast)}</td>
                <td class="${delta !== null ? (delta >= 0 ? "delta-up" : "delta-down") : ""}">${delta === null ? "-" : formatNumber(delta)}</td>
            `;
            tableBody.appendChild(row);
        }

        if (realValues.length > 0) {
            const avgReal = realValues.reduce((sum, v) => sum + v, 0) / realValues.length;
            avgRealEl.textContent = formatNumber(Math.round(avgReal));
        }
        if (forecastValues.length > 0) {
            const avgForecast = forecastValues.reduce((sum, v) => sum + v, 0) / forecastValues.length;
            avgForecastEl.textContent = formatNumber(Math.round(avgForecast));
        }

        await loadCoverageAlerts(year);
    } catch (error) {
        statusEl.textContent = `Erreur: ${error.message}`;
        emptyState.classList.remove("hidden");
    }
}

filtersForm.addEventListener("submit", (event) => {
    event.preventDefault();
    loadData();
});

async function loadProducts() {
    try {
        const response = await fetch("/api/products");
        const payload = await response.json();

        if (!response.ok) {
            throw new Error(payload.error || "Erreur produits");
        }

        for (const product of payload.items) {
            const option = document.createElement("option");
            option.value = product.produit_key;
            option.textContent = product.nom_produit || `Produit ${product.produit_key}`;
            productSelect.appendChild(option);
            productNameMap[product.produit_key] = product.nom_produit;
        }
    } catch (error) {
        statusEl.textContent = `Erreur: ${error.message}`;
    }
}

function renderAlertList(element, items, formatter) {
    element.innerHTML = "";
    if (!items || items.length === 0) {
        element.innerHTML = `<p class="muted-text">Aucun produit.</p>`;
        return;
    }
    for (const item of items.slice(0, 5)) {
        const row = document.createElement("p");
        row.className = "alert-item";
        row.innerHTML = formatter(item);
        element.appendChild(row);
    }
}

async function loadCoverageAlerts(year = null) {
    const params = new URLSearchParams({ limit: "10" });
    if (year) params.append("year", year);
    try {
        const response = await fetch(`/api/alerts/coverage?${params.toString()}`);
        const payload = await response.json();
        if (!response.ok) throw new Error(payload.error || "Erreur alerts");

        alertSoldNotForecastCountEl.textContent = String(payload.sold_not_forecast_count ?? 0);
        alertForecastNotSoldCountEl.textContent = String(payload.forecast_not_sold_count ?? 0);
        alertStatusEl.textContent = "Actif";

        renderAlertList(
            alertSoldNotForecastListEl,
            payload.sold_not_forecast_items,
            (item) => `Produit <strong>${item.nom_produit || item.produit_key}</strong> - Vente: ${formatNumber(item.sold_qty)}`
        );
        renderAlertList(
            alertForecastNotSoldListEl,
            payload.forecast_not_sold_items,
            (item) => `Produit <strong>${item.nom_produit || item.produit_key}</strong> - Lignes forecast: ${formatNumber(item.forecast_rows)}`
        );
    } catch (error) {
        alertStatusEl.textContent = "Erreur";
        alertSoldNotForecastListEl.innerHTML = `<p class="muted-text">Erreur de chargement.</p>`;
        alertForecastNotSoldListEl.innerHTML = `<p class="muted-text">Erreur de chargement.</p>`;
    }
}

loadProducts();
loadCoverageAlerts();