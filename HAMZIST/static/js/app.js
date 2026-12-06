
const API = "";

const $ = (id) => document.getElementById(id);

let factoriesCache = [];
let toastTimer;


// -----------------------------
// HELPERS
// -----------------------------

function escapeHTML(value) {
    return String(value ?? "").replace(/[&<>"']/g, char => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;"
    })[char]);
}

function faNumber(value) {
    return Number(value || 0).toLocaleString("fa-IR");
}

function showToast(message, error = false) {
    const toast = $("toast");
    if (!toast) return;

    toast.textContent = message;
    toast.className = error ? "toast show error" : "toast show";

    clearTimeout(toastTimer);

    toastTimer = setTimeout(() => {
        toast.className = "toast";
    }, 3500);
}

async function apiRequest(endpoint, options = {}) {
    const response = await fetch(`${API}${endpoint}`, {
        ...options,
        headers: {
            "Content-Type": "application/json",
            ...(options.headers || {})
        }
    });

    const data = await response.json().catch(() => ({}));

    if (!response.ok) {
        throw new Error(
            typeof data.detail === "string"
                ? data.detail
                : "عملیات ناموفق بود."
        );
    }

    return data;
}


// -----------------------------
// FACTORIES
// -----------------------------

async function loadFactories() {
    try {
        const factories = await apiRequest("/factories");

        factoriesCache = factories;

        $("factoryCount").textContent = faNumber(factories.length);
        $("factoryBadge").textContent = `${faNumber(factories.length)} کارخانه`;

        const container = $("factoryList");
        container.innerHTML = "";

        if (!factories.length) {
            container.innerHTML = `
                <div class="empty-text">
                    هنوز کارخانه‌ای ثبت نشده است.
                </div>
            `;
        }

        factories.forEach(factory => {
            container.innerHTML += `
                <div class="data-item">
                    <div class="data-item-main">
                        <strong>${escapeHTML(factory.name)}</strong>
                        <small>
                            ${escapeHTML(factory.industry || "صنعت نامشخص")}
                            · ${escapeHTML(factory.city || factory.location || "شهر نامشخص")}
                        </small>
                    </div>

                    <div style="display:flex;align-items:center;gap:10px;">
                        <span class="data-tag">#${factory.id}</span>

                        <button
                            type="button"
                            class="factory-delete-btn"
                            data-factory-id="${factory.id}"
                            data-factory-name="${escapeHTML(factory.name)}"
                            style="
                                background:#7f1d1d;
                                color:white;
                                border:0;
                                border-radius:8px;
                                padding:7px 12px;
                                cursor:pointer;
                                font-family:inherit;
                            "
                        >
                            حذف
                        </button>
                    </div>
                </div>
            `;
        });

        updateFactorySelects();

    } catch (error) {
        $("factoryList").textContent = "خطا در دریافت کارخانه‌ها.";
        showToast(error.message, true);
    }
}


async function deleteFactory(factoryId, factoryName) {
    const confirmed = window.confirm(
        `آیا از حذف کارخانه «${factoryName}» اطمینان داری؟\n\n` +
        "با این کار، تمام ضایعات، نیازها و درخواست‌های همکاری مرتبط با این کارخانه نیز حذف خواهند شد.\n\n" +
        "این عملیات قابل بازگشت نیست."
    );

    if (!confirmed) return;

    try {
        await apiRequest(`/factories/${factoryId}`, {
            method: "DELETE"
        });

        showToast(`کارخانه «${factoryName}» با موفقیت حذف شد.`);

        await refreshDashboard();

    } catch (error) {
        showToast(error.message, true);
    }
}


function updateFactorySelects() {
    const selects = document.querySelectorAll(".factory-select");

    selects.forEach(select => {
        const previousValue = select.value;

        select.innerHTML = `
            <option value="">انتخاب کارخانه...</option>
        `;

        factoriesCache.forEach(factory => {
            const option = document.createElement("option");
            option.value = factory.id;
            option.textContent = factory.name;
            select.appendChild(option);
        });

        if (previousValue) {
            select.value = previousValue;
        }
    });
}


// -----------------------------
// WASTES
// -----------------------------

async function loadWastes() {
    try {
        const wastes = await apiRequest("/wastes");

        $("wasteCount").textContent = faNumber(wastes.length);
        $("wasteBadge").textContent = `${faNumber(wastes.length)} مورد`;

        const container = $("wasteList");
        container.innerHTML = "";

        if (!wastes.length) {
            container.innerHTML = `
                <div class="empty-text">
                    هنوز ضایعاتی ثبت نشده است.
                </div>
            `;
            return;
        }

        wastes.forEach(waste => {
            container.innerHTML += `
                <div class="data-item">
                    <div class="data-item-main">
                        <strong>${escapeHTML(waste.title)}</strong>
                        <small>
                            ${escapeHTML(waste.category)}
                            · ${faNumber(waste.quantity)} ${escapeHTML(waste.unit)}
                        </small>
                    </div>
                    <span class="data-tag">
                        ${faNumber(waste.price)} تومان
                    </span>
                </div>
            `;
        });

    } catch (error) {
        $("wasteList").textContent = "خطا در دریافت ضایعات.";
        showToast(error.message, true);
    }
}


// -----------------------------
// DEMANDS
// -----------------------------

async function loadDemands() {
    try {
        const demands = await apiRequest("/demands");

        $("demandCount").textContent = faNumber(demands.length);
        $("demandBadge").textContent = `${faNumber(demands.length)} نیاز`;

        const container = $("demandList");
        const select = $("demandId");

        container.innerHTML = "";
        select.innerHTML = `
            <option value="">انتخاب نیاز کارخانه...</option>
        `;

        if (!demands.length) {
            container.innerHTML = `
                <div class="empty-text">
                    هنوز نیازی ثبت نشده است.
                </div>
            `;
            return;
        }

        demands.forEach(demand => {
            const option = document.createElement("option");
            option.value = demand.id;
            option.textContent = `${demand.title} (شناسه ${demand.id})`;
            select.appendChild(option);

            container.innerHTML += `
                <div class="data-item">
                    <div class="data-item-main">
                        <strong>${escapeHTML(demand.title)}</strong>
                        <small>
                            ${escapeHTML(demand.category)}
                            · ${faNumber(demand.quantity)} ${escapeHTML(demand.unit)}
                        </small>
                    </div>
                    <span class="data-tag">#${demand.id}</span>
                </div>
            `;
        });

    } catch (error) {
        $("demandList").textContent = "خطا در دریافت نیازها.";
        showToast(error.message, true);
    }
}


// -----------------------------
// MATCHING ENGINE
// -----------------------------

async function loadMatches() {
    const id = $("demandId").value;
    const container = $("matchList");
    const button = $("matchButton");

    if (!id) {
        showToast("ابتدا یک نیاز را انتخاب کنید.", true);
        return;
    }

    button.disabled = true;
    button.textContent = "در حال تحلیل...";

    container.innerHTML = `
        <div class="empty-state">
            <div class="empty-icon">⌘</div>
            <strong>در حال تحلیل اطلاعات صنعتی</strong>
            <span>لطفاً منتظر بمانید...</span>
        </div>
    `;

    try {
        const data = await apiRequest(`/matches/${id}`);

        const matches = Array.isArray(data)
            ? data
            : (data.matches || []);

        $("matchCount").textContent = faNumber(matches.length);
        container.innerHTML = "";

        if (!matches.length) {
            container.innerHTML = `
                <div class="empty-state">
                    <div class="empty-icon">⌕</div>
                    <strong>تطبیق مناسبی پیدا نشد</strong>
                    <span>می‌توانید نیاز یا مشخصات عرضه‌ها را بررسی کنید.</span>
                </div>
            `;
            return;
        }

        matches.forEach(match => {
            const score = Math.max(
                0,
                Math.min(100, Number(match.match_score))
            );

            const reasons = (match.reasons || [])
                .map(reason => `<li>${escapeHTML(reason)}</li>`)
                .join("");

            container.innerHTML += `
                <article class="match-card">

                    <div class="match-card-top">
                        <div>
                            <strong>${escapeHTML(match.waste_title)}</strong>
                            <small>
                                <br>
                                عرضه‌کننده: ${escapeHTML(match.supplier_factory)}
                                · ${escapeHTML(match.supplier_city || "شهر نامشخص")}
                            </small>
                        </div>

                        <div class="match-score">
                            ${faNumber(score)}٪
                        </div>
                    </div>

                    <div class="score-track">
                        <div class="score-fill" style="width:${score}%"></div>
                    </div>

                    <small>
                        مقدار: ${faNumber(match.quantity)}
                        ${escapeHTML(match.unit)}
                        · قیمت: ${faNumber(match.price)} تومان
                    </small>

                    <ul class="match-reasons">
                        ${reasons}
                    </ul>

                    <div class="match-actions">
                        <button
                            type="button"
                            class="request-match-btn"
                            data-waste-id="${match.waste_id}"
                            data-demand-id="${match.demand_id || id}"
                        >
                            درخواست همکاری
                        </button>
                    </div>

                </article>
            `;
        });

    } catch (error) {
        container.innerHTML = `
            <div class="empty-state">
                <strong>خطا در اجرای تطبیق</strong>
                <span>${escapeHTML(error.message)}</span>
            </div>
        `;

        showToast(error.message, true);

    } finally {
        button.disabled = false;
        button.innerHTML = "<span>⌘</span> تحلیل و تطبیق";
    }
}


// -----------------------------
// SEND MATCH REQUEST
// -----------------------------

async function sendMatchRequest(wasteId, demandId) {
    const message = window.prompt(
        "پیام خود را برای تأمین‌کننده بنویسید:"
    );

    if (message === null) return;

    try {
        await apiRequest("/match-requests", {
            method: "POST",
            body: JSON.stringify({
                waste_id: Number(wasteId),
                demand_id: Number(demandId),
                message: message.trim()
            })
        });

        showToast("درخواست همکاری با موفقیت ارسال شد.");

        await loadRequests();

    } catch (error) {
        showToast(error.message, true);
    }
}


// -----------------------------
// REQUEST MANAGEMENT
// -----------------------------

function getRequestStatus(status) {
    const statuses = {
        pending: "در انتظار بررسی",
        accepted: "پذیرفته‌شده",
        rejected: "ردشده"
    };

    return statuses[status] || status;
}


function formatRequestDate(value) {
    if (!value) return "نامشخص";

    const date = new Date(value);

    if (Number.isNaN(date.getTime())) {
        return "نامشخص";
    }

    return date.toLocaleString("fa-IR");
}


async function loadRequests() {
    const container = $("requestList");
    const badge = $("requestBadge");

    try {
        const requests = await apiRequest("/match-requests");

        badge.textContent = `${faNumber(requests.length)} درخواست`;
        container.innerHTML = "";

        if (!requests.length) {
            container.innerHTML = `
                <div class="empty-state">
                    <div class="empty-icon">⇄</div>
                    <strong>هنوز درخواستی ثبت نشده است.</strong>
                    <span>درخواست‌های همکاری در این قسمت نمایش داده می‌شوند.</span>
                </div>
            `;
            return;
        }

        requests.forEach(request => {
            const status = request.status || "pending";
            const isPending = status === "pending";

            const actions = isPending
                ? `
                    <div class="request-actions">
                        <button
                            type="button"
                            class="request-status-btn accept-request-btn"
                            data-request-id="${request.id}"
                            data-status="accepted"
                        >
                            پذیرش درخواست
                        </button>

                        <button
                            type="button"
                            class="request-status-btn reject-request-btn"
                            data-request-id="${request.id}"
                            data-status="rejected"
                        >
                            رد درخواست
                        </button>
                    </div>
                `
                : `
                    <div class="request-final-status">
                        ${escapeHTML(getRequestStatus(status))}
                    </div>
                `;

            container.innerHTML += `
                <article class="data-item request-item">

                    <div class="data-item-main">

                        <strong>
                            درخواست همکاری شماره ${faNumber(request.id)}
                        </strong>

                        <small>
                            شناسه ضایعات: ${faNumber(request.waste_id)}
                            · شناسه نیاز: ${faNumber(request.demand_id)}
                        </small>

                        <small>
                            پیام: ${escapeHTML(request.message || "بدون پیام")}
                        </small>

                        <small>
                            تاریخ ثبت: ${escapeHTML(formatRequestDate(request.created_at))}
                        </small>

                        <small>
                            وضعیت:
                            <strong>${escapeHTML(getRequestStatus(status))}</strong>
                        </small>

                        ${actions}

                    </div>

                </article>
            `;
        });

    } catch (error) {
        container.innerHTML = `
            <div class="empty-state">
                <strong>دریافت درخواست‌ها ناموفق بود.</strong>
                <span>${escapeHTML(error.message)}</span>
            </div>
        `;

        showToast(error.message, true);
    }
}


async function updateRequestStatus(requestId, status) {
    const action = status === "accepted" ? "پذیرش" : "رد";

    const confirmed = window.confirm(
        `آیا از ${action} این درخواست اطمینان دارید؟`
    );

    if (!confirmed) return;

    try {
        await apiRequest(
            `/match-requests/${requestId}?status=${status}`,
            {
                method: "PATCH"
            }
        );

        showToast(
            status === "accepted"
                ? "درخواست با موفقیت پذیرفته شد."
                : "درخواست با موفقیت رد شد."
        );

        await loadRequests();

    } catch (error) {
        showToast(error.message, true);
    }
}


// -----------------------------
// FORM HELPERS
// -----------------------------

function formToObject(form) {
    const formData = new FormData(form);
    const result = {};

    for (const [key, value] of formData.entries()) {
        result[key] = value.trim();
    }

    return result;
}


async function submitForm(formId, endpoint, numberFields, successMessage) {
    const form = $(formId);
    const button = form.querySelector("button[type='submit']");

    if (!form.reportValidity()) return;

    const data = formToObject(form);

    numberFields.forEach(field => {
        data[field] = Number(data[field]);
    });

    button.disabled = true;
    button.textContent = "در حال ثبت...";

    try {
        await apiRequest(endpoint, {
            method: "POST",
            body: JSON.stringify(data)
        });

        form.reset();

        showToast(successMessage);

        await refreshDashboard();

    } catch (error) {
        showToast(error.message, true);

    } finally {
        button.disabled = false;

        const labels = {
            factoryForm: "ثبت کارخانه",
            wasteForm: "ثبت ضایعات",
            demandForm: "ثبت نیاز"
        };

        button.textContent = labels[formId];
    }
}


// -----------------------------
// EVENT LISTENERS
// -----------------------------

$("factoryForm").addEventListener("submit", event => {
    event.preventDefault();

    submitForm(
        "factoryForm",
        "/factories",
        [],
        "کارخانه با موفقیت ثبت شد."
    );
});


$("wasteForm").addEventListener("submit", event => {
    event.preventDefault();

    submitForm(
        "wasteForm",
        "/wastes",
        ["factory_id", "quantity", "price"],
        "ضایعات با موفقیت ثبت شد."
    );
});


$("demandForm").addEventListener("submit", event => {
    event.preventDefault();

    submitForm(
        "demandForm",
        "/demands",
        ["factory_id", "quantity", "max_price"],
        "نیاز صنعتی با موفقیت ثبت شد."
    );
});


$("matchButton").addEventListener("click", loadMatches);


$("factoryList").addEventListener("click", event => {
    const button = event.target.closest(".factory-delete-btn");

    if (!button) return;

    deleteFactory(
        button.dataset.factoryId,
        button.dataset.factoryName
    );
});


$("matchList").addEventListener("click", event => {
    const button = event.target.closest(".request-match-btn");

    if (!button) return;

    sendMatchRequest(
        button.dataset.wasteId,
        button.dataset.demandId
    );
});


$("requestList").addEventListener("click", event => {
    const button = event.target.closest(".request-status-btn");

    if (!button) return;

    updateRequestStatus(
        button.dataset.requestId,
        button.dataset.status
    );
});


// -----------------------------
// INITIAL LOAD
// -----------------------------

async function refreshDashboard() {
    await Promise.all([
        loadFactories(),
        loadWastes(),
        loadDemands(),
        loadRequests()
    ]);
}

refreshDashboard();
