"use strict";

const lights = document.querySelector("#lights-toggle");
const lightState = lights.querySelector(".setting-state");
lights.addEventListener("click", () => {
  const on = lights.getAttribute("aria-pressed") !== "true";
  lights.setAttribute("aria-pressed", String(on));
  lightState.textContent = on ? "On" : "Off";
  document.body.classList.toggle("lights-off", !on);
});
lights.hidden = false;

const snow = document.querySelector("#snow-toggle");
const snowLabel = snow.querySelector("span");
const snowfall = document.querySelector(".snowfall");
const reducedMotion = matchMedia("(prefers-reduced-motion: reduce)");
let pausedByVisitor = false;
let allowedReducedMotion = false;

// Negative delays scatter the flakes across the scene before the first frame.
for (let i = 0; i < 34; i += 1) {
  const flake = document.createElement("span");
  flake.className = "snowflake";
  flake.style.setProperty("--left", `${(i * 29 + 3) % 100}%`);
  flake.style.setProperty("--size", `${2 + (i * 3 % 8) / 2}px`);
  flake.style.setProperty("--opacity", `${(3 + i * 7 % 6) / 10}`);
  flake.style.setProperty("--duration", `${14 + i * 7 % 14 + i % 5}s`);
  flake.style.setProperty("--delay", `${-(i * 11 % 23 + 1)}s`);
  flake.style.setProperty("--sway", `${i * 23 % 73 - 36}px`);
  snowfall.append(flake);
}

function snowIsPaused() {
  return pausedByVisitor || (reducedMotion.matches && !allowedReducedMotion);
}

function renderSnow() {
  const paused = snowIsPaused();
  snowfall.classList.toggle("is-paused", paused);
  snowfall.classList.toggle("motion-allowed", !paused && reducedMotion.matches);
  snowLabel.textContent = paused ? "Resume snowfall" : "Pause snowfall";
}

snow.addEventListener("click", () => {
  if (snowIsPaused()) {
    pausedByVisitor = false;
    allowedReducedMotion = reducedMotion.matches;
  } else {
    pausedByVisitor = true;
  }
  renderSnow();
});

reducedMotion.addEventListener("change", () => {
  allowedReducedMotion = false;
  renderSnow();
});

renderSnow();
snow.hidden = false;

if (typeof HTMLDialogElement !== "undefined" && HTMLDialogElement.prototype.showModal) {
  document.querySelectorAll(".visit-button").forEach((button) => {
    const visit = document.getElementById(button.getAttribute("aria-controls"));
    button.addEventListener("click", () => visit.showModal());
    visit.addEventListener("close", () => button.focus());
    button.hidden = false;
  });
}
