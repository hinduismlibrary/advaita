/* Optional analytics. No Google tag is requested until the visitor opts in. */
(function () {
  "use strict";
  const id = "G-FH734CL0CY";
  const key = "vd-analytics-preference-v1";
  let choice = null;
  try { choice = localStorage.getItem(key); } catch (_) {}
  let started = false;
  window["ga-disable-" + id] = true;
  function start() {
    window["ga-disable-" + id] = false;
    if (started) {
      window.gtag("consent", "update", { analytics_storage: "granted" });
      return;
    }
    started = true;
    window.dataLayer = window.dataLayer || [];
    window.gtag = function () { window.dataLayer.push(arguments); };
    window.gtag("consent", "default", {
      analytics_storage: "granted", ad_storage: "denied",
      ad_user_data: "denied", ad_personalization: "denied"
    });
    window.gtag("js", new Date());
    window.gtag("config", id, {
      allow_google_signals: false, allow_ad_personalization_signals: false,
      send_page_view: true,
      page_location: location.origin + location.pathname,
      page_referrer: document.referrer ? document.referrer.split(/[?#]/)[0] : "",
      cookie_expires: 7776000,
      cookie_update: false
    });
    const tag = document.createElement("script");
    tag.async = true;
    tag.src = "https://www.googletagmanager.com/gtag/js?id=" + encodeURIComponent(id);
    document.head.appendChild(tag);
  }
  function stop() {
    window["ga-disable-" + id] = true;
    if (started && window.gtag) {
      window.gtag("consent", "update", { analytics_storage: "denied" });
    }
    // Remove first-party GA cookies at the common host/path scopes.
    const names = document.cookie.split(";").map(s => s.split("=")[0].trim());
    for (const name of names.filter(n => n === "_ga" || n.startsWith("_ga_"))) {
      for (const path of ["/", "/advaita", "/advaita/"]) {
        document.cookie = name + "=; Max-Age=0; Path=" + path;
        document.cookie = name + "=; Max-Age=0; Path=" + path + "; Domain=" + location.hostname;
      }
    }
  }
  function choose(value) {
    choice = value;
    try { localStorage.setItem(key, value); } catch (_) {}
    if (value === "allow") start(); else stop();
    const panel = document.getElementById("vd-analytics-panel");
    if (panel) panel.hidden = true;
  }
  function makeUI() {
    if (document.getElementById("vd-analytics-panel")) return;
    const style = document.createElement("style");
    style.textContent = [
      "#vd-analytics-panel{box-sizing:border-box;width:calc(100% - 32px);max-width:850px;margin:12px auto 8px;padding:12px 14px;border:1px solid #e0e2e7;border-radius:4px;background:#fff;color:#252934;font:14px/1.5 system-ui,sans-serif}",
      "#vd-analytics-panel[hidden]{display:none!important}",
      "#vd-analytics-panel p{font:inherit!important;margin:0 0 8px!important;color:inherit!important;text-align:left!important}",
      "#vd-analytics-panel a{color:#5143b7;text-decoration:underline}",
      "#vd-analytics-panel .vd-analytics-actions{display:flex;flex-wrap:wrap;gap:8px}",
      "#vd-analytics-panel button,#vd-analytics-settings{font:500 13px/1.4 system-ui,sans-serif;min-height:36px;padding:7px 12px;border:1px solid #b9bbc5;border-radius:4px;background:white;color:#343747;cursor:pointer}",
      "#vd-analytics-panel button:focus-visible,#vd-analytics-settings:focus-visible{outline:2px solid #5143b7;outline-offset:2px}",
      "#vd-analytics-settings-wrap{margin:12px auto 18px;text-align:center;width:100%;box-sizing:border-box;clear:both}",
      "#vd-analytics-settings{border:0;background:transparent;text-decoration:underline;color:#626675}",
      "@media print{#vd-analytics-panel,#vd-analytics-settings-wrap{display:none!important}}"
    ].join("\n");
    document.head.appendChild(style);
    const panel = document.createElement("section");
    panel.id = "vd-analytics-panel";
    panel.setAttribute("aria-label", "Optional website analytics");
    panel.setAttribute("data-pagefind-ignore", "");
    panel.hidden = choice === "allow" || choice === "deny";
    panel.innerHTML = '<p><strong>Optional analytics</strong> — Allow Google Analytics to measure visits and improve the library? It uses cookies and sends usage data to Google. No advertising features are enabled by this tag. You can decline or change your choice at any time. <a href="https://policies.google.com/privacy" target="_blank" rel="noopener noreferrer">Google privacy policy</a>.</p><div class="vd-analytics-actions"><button type="button" data-choice="deny">Reject analytics</button><button type="button" data-choice="allow">Allow analytics</button></div>';
    panel.querySelectorAll("button").forEach(button => button.addEventListener("click", () => choose(button.dataset.choice)));
    const main = document.querySelector("main");
    if (main && main.parentElement) main.parentElement.insertBefore(panel, main);
    else document.body.prepend(panel);
    const settings = document.createElement("div");
    settings.id = "vd-analytics-settings-wrap";
    settings.setAttribute("data-pagefind-ignore", "");
    const button = document.createElement("button");
    button.type = "button";
    button.id = "vd-analytics-settings";
    button.textContent = "Analytics preferences";
    button.addEventListener("click", () => {
      panel.hidden = false;
      panel.scrollIntoView({ block: "center" });
      panel.querySelector("button").focus({ preventScroll: true });
    });
    settings.appendChild(button);
    document.body.appendChild(settings);
  }
  if (choice === "allow") start();
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", makeUI, { once: true });
  else makeUI();
}());
