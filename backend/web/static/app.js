// Клиент без сборки: обычный JS и fetch. Токен хранится в sessionStorage
// (пропадает при закрытии вкладки). Весь вывод идёт через textContent,
// поэтому данные из API не могут внедрить разметку.
(function () {
  "use strict";

  var STATUS_TEXT = {
    no_data: "Нет данных",
    achieved: "Выполнена",
    on_track: "По плану",
    at_risk: "Есть риск",
    off_track: "Отстаёт"
  };
  var PERSPECTIVE_TEXT = {
    finance: "Финансы",
    clients: "Клиенты",
    processes: "Внутренние процессы",
    learning: "Обучение и развитие"
  };

  function $(id) { return document.getElementById(id); }

  function show(el, visible) { el.hidden = !visible; }

  function showError(el, text) {
    el.textContent = text || "";
    show(el, Boolean(text));
  }

  function token() { return sessionStorage.getItem("token"); }

  function api(path, options) {
    options = options || {};
    var headers = { "Content-Type": "application/json" };
    if (token()) { headers["Authorization"] = "Token " + token(); }
    return fetch("/api/" + path, {
      method: options.method || "GET",
      headers: headers,
      body: options.body ? JSON.stringify(options.body) : undefined
    }).then(function (resp) {
      if (resp.status === 401) { logout(true); throw new Error("Нужно войти заново."); }
      if (resp.status === 403) { throw new Error("Для вашей роли этот раздел недоступен."); }
      if (!resp.ok) { throw new Error("Ошибка " + resp.status); }
      return resp.status === 204 ? null : resp.json();
    });
  }

  function cell(row, text, className) {
    var td = document.createElement("td");
    td.textContent = text == null ? "—" : text;
    if (className) { td.className = className; }
    row.appendChild(td);
  }

  function clear(tbody) { while (tbody.firstChild) { tbody.removeChild(tbody.firstChild); } }

  function loadGoals() {
    return api("goals/").then(function (page) {
      var tbody = document.querySelector("#goals-table tbody");
      clear(tbody);
      page.results.forEach(function (goal) {
        var tr = document.createElement("tr");
        cell(tr, goal.title);
        cell(tr, PERSPECTIVE_TEXT[goal.perspective] || goal.perspective);
        cell(tr, goal.progress);
        cell(tr, goal.expected_progress);
        cell(tr, STATUS_TEXT[goal.status] || goal.status, "st st-" + goal.status);
        tbody.appendChild(tr);
      });
    });
  }

  function loadDashboard() {
    var query = "?from=" + $("from").value + "&to=" + $("to").value;
    return api("reports/dashboard/" + query).then(function (data) {
      var util = data.utilization;
      show($("util-block"), Boolean(util));
      if (util) {
        $("util-text").textContent = util.utilization == null
          ? "За период нет доступных часов."
          : "Загрузка: " + util.utilization + " % (" + util.billable_hours + " из " +
            util.available_hours + " ч)";
      }
      show($("margin-block"), Boolean(data.margins));
      var tbody = document.querySelector("#margin-table tbody");
      clear(tbody);
      (data.margins || []).forEach(function (row) {
        var tr = document.createElement("tr");
        cell(tr, row.project);
        cell(tr, row.revenue);
        cell(tr, row.cost);
        cell(tr, row.margin_percent);
        tbody.appendChild(tr);
      });
    });
  }

  function refresh() {
    showError($("app-error"), "");
    return Promise.all([loadGoals(), loadDashboard()]).catch(function (err) {
      showError($("app-error"), err.message);
    });
  }

  function enterApp(info) {
    $("whoami").textContent = info.username + " (" + info.role + ")";
    show($("userbox"), true);
    show($("login-view"), false);
    show($("app-view"), true);
    var now = new Date();
    var first = new Date(now.getFullYear(), now.getMonth(), 1);
    $("from").value = $("from").value || first.toLocaleDateString("sv-SE");
    $("to").value = $("to").value || now.toLocaleDateString("sv-SE");
    refresh();
  }

  function logout(silent) {
    var done = function () {
      sessionStorage.removeItem("token");
      show($("userbox"), false);
      show($("app-view"), false);
      show($("login-view"), true);
    };
    if (silent || !token()) { done(); return; }
    api("auth/logout/", { method: "POST" }).then(done, done);
  }

  $("login-form").addEventListener("submit", function (event) {
    event.preventDefault();
    showError($("login-error"), "");
    fetch("/api/auth/login/", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username: $("username").value, password: $("password").value })
    }).then(function (resp) {
      if (!resp.ok) { throw new Error("Неверный логин или пароль."); }
      return resp.json();
    }).then(function (info) {
      sessionStorage.setItem("token", info.token);
      $("password").value = "";
      enterApp(info);
    }).catch(function (err) { showError($("login-error"), err.message); });
  });

  $("logout").addEventListener("click", function () { logout(false); });
  $("refresh").addEventListener("click", refresh);

  if (token()) {
    api("auth/me/").then(enterApp).catch(function () { logout(true); });
  }
})();
