/*
 * ارتباط آزمایشی سرمایه‌بان با سرور
 * این فایل فقط وضعیت اتصال API را بررسی می‌کند.
 * هیچ داده آزمایشی سهام را تغییر نمی‌دهد.
 */

window.SARMAYEBAN_API = {
  baseUrl: "https://sarmayeban-api.onrender.com",

  async checkConnection() {
    try {
      const response = await fetch(
        `${this.baseUrl}/api/v1/status`,
        {
          method: "GET",
          headers: {
            "Accept": "application/json"
          }
        }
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
  }
};
