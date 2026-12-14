"use strict";

const root = document.documentElement;
const language = document.getElementById("language");
const theme = document.getElementById("theme");
const docs = document.querySelector("[data-local]");
const statusLine = document.getElementById("status");

const text = (zh, en) => root.lang === "en" ? en : zh;
let clearStatus = () => {};

function showStatus(button, copied) {
  clearStatus();
  const label = button.querySelector("span");
  const icon = button.querySelector("use");
  const original = label.textContent;
  label.textContent = copied ? text("已复制", "Copied") : text("手动复制", "Copy manually");
  icon.setAttribute("href", copied ? "#done" : "#copy");
  statusLine.textContent = copied ? label.textContent : text("已选中文本，请手动复制", "Text selected. Copy it manually.");

  const timer = setTimeout(() => clearStatus(), 3200);
  clearStatus = () => {
    clearTimeout(timer);
    label.textContent = original;
    icon.setAttribute("href", "#copy");
    statusLine.textContent = "";
    clearStatus = () => {};
  };
}

async function copyText(element, button) {
  const contents = element.textContent;
  try {
    await navigator.clipboard.writeText(contents);
  } catch {
    // Offline files and embedded browsers can restrict clipboard access.
    if (element.textContent !== contents || !element.getClientRects().length) return;
    const range = document.createRange();
    range.selectNodeContents(element);
    const selection = window.getSelection();
    selection.removeAllRanges();
    selection.addRange(range);
    let copied = false;
    try { copied = document.execCommand("copy"); } catch { /* Keep the selection. */ }
    if (!copied) {
      showStatus(button, false);
      return;
    }
    selection.removeAllRanges();
  }
  showStatus(button, true);
}

const template = document.getElementById("copy-button");
for (const [index, element] of document.querySelectorAll("blockquote, .terminal code").entries()) {
  const button = template.content.firstElementChild.cloneNode(true);
  element.id = "snippet-" + index;
  button.setAttribute("aria-describedby", element.id);
  if (element.matches("blockquote")) {
    const copyLabel = button.querySelector("span");
    copyLabel.textContent = "复制示例";
    copyLabel.dataset.en = "Copy prompt";
  }
  button.addEventListener("click", () => copyText(element, button));
  element.after(button);
}

for (const buttons of document.querySelectorAll(".choices")) {
  const choices = [...buttons.querySelectorAll("button")];
  function activate(current) {
    for (const button of choices) {
      const active = button === current;
      const panel = document.getElementById(button.getAttribute("aria-controls"));
      button.setAttribute("aria-pressed", String(active));
      panel.hidden = !active;
    }
  }
  for (const button of choices) {
    button.addEventListener("click", () => activate(button));
  }
  activate(choices[0]);
  buttons.hidden = false;
}

// Keep the Chinese HTML readable even when scripts are blocked.
const labels = Array.from(document.querySelectorAll("[data-en]"), el => ({
  el, zh: el.textContent, en: el.dataset.en
}));
const zhTitle = document.title;
const description = document.querySelector('meta[name="description"]');
const zhDescription = description.content;
const target = document.querySelector("[data-en-label]");
const zhTarget = target.getAttribute("aria-label");

function updateTheme() {
  const dark = root.classList.contains("dark");
  const label = dark ? text("切换到浅色", "Use light theme") : text("切换到深色", "Use dark theme");
  theme.setAttribute("aria-label", label);
  theme.title = label;
}

function updateLanguage() {
  clearStatus();
  for (const { el, zh, en } of labels) el.textContent = text(zh, en);
  document.title = text(zhTitle, "Hana · Open-source collaboration skills for Codex and Claude Code");
  description.content = text(zhDescription, "12 open-source AI skills for testing assumptions, making changes and checking results.");
  language.textContent = text("EN", "中文");
  language.lang = text("en", "zh-CN");
  language.title = text("Switch to English", "切换到中文");
  language.setAttribute("aria-label", language.title);
  target.setAttribute("aria-label", text(zhTarget, target.dataset.enLabel));
  // A separately hosted copy has no repository files above its web root.
  if (location.protocol === "file:") docs.setAttribute("href", text(docs.dataset.local, "../README.md"));
  updateTheme();
}

language.addEventListener("click", () => {
  root.lang = text("en", "zh-CN");
  updateLanguage();
});
theme.addEventListener("click", () => {
  root.classList.toggle("dark");
  updateTheme();
});
updateLanguage();
theme.hidden = false;
language.hidden = false;
