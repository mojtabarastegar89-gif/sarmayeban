(function () {
  "use strict";

  const settings = window.SARMAYEBAN_SETTINGS;
  const data = window.SARMAYEBAN_DATA;

  const $ = (id) => document.getElementById(id);
  const toFa = (value) => String(value).replace(/\\d/g, d => "۰۱۲۳۴۵۶۷۸۹"[d]);

  function render() {
    const query = $("search").value.trim().toLowerCase();
    const risk = $("risk").value;
    const filtered = data.filter(item =>
      (risk === "all" || item.risk === risk) &&
      (!query || (item.symbol + item.company).toLowerCase().includes(query))
    );

    $("rows").innerHTML = filtered.map(item => `
      <tr>
        <td><span class="symbol">${item.symbol}</span><span class="sub">${item.company}</span></td>
        <td class="score">${toFa(item.score)} از ۱۰۰</td>
        <td><span class="risk ${item.risk}">${settings.riskLabels[item.risk]}</span></td>
        <td>${item.state}</td>
        <td><button class="view" data-symbol="${item.symbol}">جزئیات</button></td>
      </tr>
    `).join("");

    $("empty").style.display = filtered.length ? "none" : "block";
    $("count").textContent = toFa(data.length);
    $("highRiskCount").textContent = toFa(data.filter(x => x.risk === "high").length);
    $("mandatoryCount").textContent = toFa(settings.mandatoryFiltersCount);
  }

  function openDetail(symbol) {
    const item = data.find(x => x.symbol === symbol);
    if (!item) return;
    $("modalTitle").textContent = item.symbol + " · " + item.company;
    $("modalBody").innerHTML = `
      <p><b>امتیاز کیفیت بررسی:</b> ${toFa(item.score)} از ۱۰۰</p>
      <p><b>سطح ریسک:</b> ${settings.riskLabels[item.risk]}</p>
      <p><b>وضعیت:</b> ${item.state}</p>
      <p><b>دلیل نمایش:</b> ${item.reason}</p>
      <p><b>ریسک‌های قابل توجه:</b> ${item.risks}</p>
      <p><b>زمان و منبع داده:</b> داده آزمایشی؛ زمان و منبع واقعی ثبت نشده است.</p>
    `;
    $("modal").classList.add("open");
  }

  function showRules() {
    $("modalTitle").textContent = "قواعد ایمنی سرمایه‌بان";
    $("modalBody").innerHTML = `
      <p>۱. داده قدیمی یا ناقص: توقف معرفی.</p>
      <p>۲. نماد متوقف یا کم‌معامله: حذف از فهرست.</p>
      <p>۳. رویداد منفی مهم یا ابهام مالی: توقف بررسی تا روشن شدن وضعیت.</p>
      <p>۴. امتیاز بالا نمی‌تواند فیلترهای اجباری را دور بزند.</p>
      <p>۵. سابقه همه بررسی‌ها، حتی موارد ناموفق، باید حفظ شود.</p>
      <p>۶. هیچ سودی تضمین نمی‌شود و هیچ دستور خریدوفروش خودکاری صادر نمی‌شود.</p>
    `;
    $("modal").classList.add("open");
  }

  function closeModal() { $("modal").classList.remove("open"); }

  $("search").addEventListener("input", render);
  $("risk").addEventListener("change", render);
  $("rows").addEventListener("click", event => {
    const button = event.target.closest("button[data-symbol]");
    if (button) openDetail(button.dataset.symbol);
  });
  $("showMarket").addEventListener("click", () => $("market").scrollIntoView({ behavior: "smooth" }));
  $("showRules").addEventListener("click", showRules);
  $("closeModal").addEventListener("click", closeModal);
  $("modal").addEventListener("click", event => { if (event.target === $("modal")) closeModal(); });
  document.addEventListener("keydown", event => { if (event.key === "Escape") closeModal(); });

  render();
})();
