/*
 * ماژول ارتباط با سرور سرمایه‌بان
 * بررسی اتصال سرور بدون دریافت داده معاملاتی
 */

window.SARMAYEBAN_API = {
  baseUrl: "https://sarmayeban-api.onrender.com",

  async checkConnection() {
    try {
      const response = await fetch(
        `${this.baseUrl}/api/v1/status`
      );

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}`);
      }

      const data = await response.json();

      return {
        connected: true,
        data: data
      };

    } catch (error) {
      return {
        connected: false,
        error: error.message
      };
    }
  },

  async updateStatus() {
    const element = document.getElementById("apiStatus");

    if (!element) return;

    element.textContent = "در حال بررسی سرور...";
    element.className = "api-status";

    const result = await this.checkConnection();

    const badge = document.getElementById("connectionBadge");

    if (result.connected) {
      element.textContent =
        "سرور متصل است؛ داده زنده بورس هنوز متصل نیست.";
      if (badge) badge.textContent = "سرور متصل · داده زنده بورس متصل نیست";

      element.className = "api-status connected";

    } else {
      element.textContent =
        "اتصال به سرور برقرار نشد.";
      if (badge) badge.textContent = "سرور در دسترس نیست";

      element.className = "api-status disconnected";
    }
  }
};

window.SARMAYEBAN_API.updateStatus();
