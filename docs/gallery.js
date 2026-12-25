"use strict";

const collection = document.querySelector("#works");
const filters = document.querySelector("#filters");
const galleryStatus = document.querySelector("#gallery-status");
const viewer = document.querySelector("#viewer");
const viewport = document.querySelector("#viewer-media");
const chapterControls = document.querySelector("#chapters");
const closeViewer = document.querySelector("#close-viewer");
const categories = {
  film: "Cinematic films",
  "motion-photo": "Motion photos",
  animation: "Animation",
  graphic: "Dynamic graphics",
  still: "Film stills",
};
const mediaRevision = document.documentElement.dataset.mediaRevision;
let works = [];
let openingLink;
let previousHash = "";
let selectedId;

function el(tag, className, contents) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (contents) node.textContent = contents;
  return node;
}

function localPath(path) {
  return typeof path === "string" && /^(media|experiences)\/[\w.-]+(?:\/[\w.-]+)*$/.test(path)
    && path.split("/").every(part => part !== "." && part !== "..");
}

function playable(work) {
  return work && /^[a-z0-9-]+$/.test(work.id) && Object.hasOwn(categories, work.category)
    && ["video", "image", "experience"].includes(work.mode)
    && localPath(work.src) && localPath(work.thumbnail)
    && (!work.cover || localPath(work.cover)) && (!work.captions || localPath(work.captions));
}

function assetUrl(path) {
  return mediaRevision ? path + "?v=" + encodeURIComponent(mediaRevision) : path;
}

function durationLabel(seconds) {
  const minutes = Math.floor(seconds / 60);
  return [minutes, Math.floor(seconds % 60).toString().padStart(2, "0")].join(":");
}

function card(work) {
  const article = el("article", "work");
  const link = el("a", "work-link");
  link.href = assetUrl(work.src);
  link.dataset.work = work.id;
  link.setAttribute("aria-label", work.title);
  const artwork = el("div", "work-media");
  const image = el("img");
  image.src = assetUrl(work.thumbnail);
  image.alt = work.alt || "";
  image.loading = "lazy";
  image.width = work.width || 1280;
  image.height = work.height || 720;
  const action = el("span", "corner-action", work.mode === "video" ? "▶" : "↗");
  action.setAttribute("aria-hidden", "true");
  artwork.append(image, action);
  const label = el("div", "work-line");
  const duration = work.seconds ? " · " + durationLabel(work.seconds) : "";
  label.append(el("h3", "", work.title), el("span", "", work.label + duration));
  link.append(artwork, label);
  article.append(link);
  return article;
}

function selectCategory(category, announce) {
  const selection = category === "all" ? works : works.filter(work => work.category === category);
  collection.replaceChildren(...selection.map(card));
  for (const button of filters.querySelectorAll("button")) {
    button.setAttribute("aria-pressed", String(button.dataset.category === category));
  }
  if (announce) {
    galleryStatus.textContent = selection.length + (selection.length === 1 ? " artwork" : " artworks");
  }
}

function mountFilters() {
  const types = [...new Set(works.map(work => work.category))];
  const choices = ["all", ...types].map(category => {
    const button = el("button", "", category === "all" ? "All work" : categories[category]);
    button.type = "button";
    button.dataset.category = category;
    button.addEventListener("click", () => selectCategory(category, true));
    return button;
  });
  filters.replaceChildren(...choices);
  filters.hidden = types.length < 2;
}

function updateFeature(work) {
  const link = document.querySelector("#hero-watch");
  const title = document.querySelector("#hero-title");
  const cover = document.querySelector("#hero-cover");
  const kicker = document.querySelector("#hero-kicker");
  cover.src = assetUrl(work.cover || work.thumbnail);
  title.textContent = (work.heroTitle || work.title) + (work.heroEmphasis ? " " : "");
  if (work.heroEmphasis) title.append(el("em", "", work.heroEmphasis));
  kicker.textContent = work.label;
  if (work.seconds) kicker.append(el("span"), document.createTextNode(work.seconds + " seconds"));
  document.querySelector("#hero-summary").textContent = work.summary;
  link.href = assetUrl(work.src);
  link.dataset.work = work.id;
  const verb = work.category === "film" ? "Watch the film" : work.mode === "video" ? "Play artwork" : "Open artwork";
  const icon = el("span", "play-mark");
  icon.setAttribute("aria-hidden", "true");
  link.replaceChildren(icon, document.createTextNode(verb));
}

function videoPlayer(work, playNow) {
  const video = el("video");
  video.src = assetUrl(work.src);
  video.poster = assetUrl(work.thumbnail);
  video.controls = true;
  video.preload = "metadata";
  video.playsInline = true;
  video.setAttribute("aria-label", work.title);
  if (work.captions) {
    const captions = el("track");
    captions.src = work.captions;
    captions.kind = "captions";
    captions.label = "English";
    captions.srclang = "en";
    video.append(captions);
  }
  if (Array.isArray(work.chapters) && work.chapters.length) {
    let pendingSeek;
    video.addEventListener("loadedmetadata", () => {
      if (pendingSeek !== undefined) video.currentTime = pendingSeek;
    }, { once: true });
    for (const chapter of work.chapters) {
      const button = el("button", "", chapter.title);
      button.type = "button";
      button.addEventListener("click", () => {
        if (video.readyState) video.currentTime = chapter.second;
        else pendingSeek = chapter.second;
        video.play().catch(() => {});
      });
      chapterControls.append(button);
    }
    chapterControls.hidden = false;
  }
  viewport.append(video);
  if (playNow) video.play().catch(() => {});
}

function showWork(work, playNow) {
  selectedId = work.id;
  document.querySelector("#viewer-title").textContent = work.title;
  document.querySelector("#viewer-summary").textContent = work.summary;
  document.querySelector("#open-original").href = assetUrl(work.src);
  document.querySelector("#sensory-edition")?.remove();
  if (localPath(work.experience) && work.experience.startsWith("experiences/")) {
    const edition = el("p");
    edition.id = "sensory-edition";
    const link = el("a", "quiet-link", "Open the sensory edition");
    link.href = work.experience;
    edition.append(link);
    document.querySelector("#open-original").before(edition);
  }
  viewport.replaceChildren();
  chapterControls.replaceChildren();
  chapterControls.hidden = true;

  if (work.mode === "video") {
    videoPlayer(work, playNow);
  } else if (work.mode === "experience") {
    const experience = el("iframe");
    experience.src = work.src;
    experience.title = work.title;
    experience.setAttribute("sandbox", "allow-scripts");
    viewport.append(experience);
  } else {
    const image = el("img");
    image.src = assetUrl(work.src);
    image.alt = work.alt;
    viewport.append(image);
  }
  if (!viewer.open) viewer.showModal();
}

function workFromHash() {
  const id = location.hash.match(/^#work\/([a-z0-9-]+)$/)?.[1];
  return works.find(work => work.id === id);
}

function syncViewer() {
  const work = workFromHash();
  if (work && selectedId !== work.id) showWork(work, false);
  if (!work && viewer.open) viewer.close();
}

document.addEventListener("click", event => {
  if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
  const link = event.target.closest("a[data-work]");
  const work = works.find(item => item.id === link?.dataset.work);
  if (!work || typeof viewer.showModal !== "function") return;
  event.preventDefault();
  openingLink = link;
  previousHash = location.hash;
  history.pushState(null, "", "#work/" + work.id);
  showWork(work, true);
});

closeViewer.addEventListener("click", () => viewer.close());
viewer.addEventListener("close", () => {
  viewport.querySelector("video")?.pause();
  viewport.replaceChildren();
  if (location.hash === "#work/" + selectedId) {
    history.replaceState(null, "", previousHash || location.pathname + location.search);
  }
  selectedId = undefined;
  openingLink?.focus({ preventScroll: true });
  openingLink = undefined;
  previousHash = "";
});
window.addEventListener("hashchange", syncViewer);

async function start() {
  try {
    const catalogUrl = new URL("catalog.json", document.baseURI);
    const featureInPage = document.querySelector("#hero-watch").dataset.work;
    if (featureInPage) catalogUrl.searchParams.set("featured", featureInPage);
    if (mediaRevision) catalogUrl.searchParams.set("v", mediaRevision);
    const response = await fetch(catalogUrl, { cache: "no-cache" });
    if (!response.ok) return;
    const catalog = await response.json();
    works = catalog.works.filter(playable);
    if (!works.length) return;
    const feature = works.find(work => work.id === catalog.featured);
    if (feature) updateFeature(feature);
    mountFilters();
    selectCategory("all", false);
    if (typeof viewer.showModal === "function") syncViewer();
  } catch (error) {
    console.warn("The gallery could not load the latest catalog.", error);
  }
}

start();
