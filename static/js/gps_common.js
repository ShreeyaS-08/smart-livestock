// Small helper functions shared by the profile map and the dashboard map.

// Stops animal names typed by users from being treated as HTML
function escapeHtml(text) {
  return String(text).replace(/[&<>"']/g, function (c) {
    return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
  });
}

// How many seconds ago was this UTC time?
function secondsSince(iso) {
  return Math.max(0, Math.round((Date.now() - new Date(iso).getTime()) / 1000));
}

// "just now", "12 seconds ago", "3 minutes ago" ...
function agoText(iso) {
  var s = secondsSince(iso);
  if (s < 5) return "just now";
  if (s < 60) return s + " seconds ago";
  if (s < 3600) return Math.round(s / 60) + " minutes ago";
  if (s < 86400) return Math.round(s / 3600) + " hours ago";
  return Math.round(s / 86400) + " days ago";
}

// A tracker is "live" if it reported in the last 30 seconds
function isLive(iso) {
  return secondsSince(iso) <= 30;
}

// Show the time in the viewer's own time zone
function formatTime(iso) {
  return new Date(iso).toLocaleString();
}

// Add the free OpenStreetMap picture tiles to a Leaflet map
function addMapTiles(map) {
  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 19,
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
  }).addTo(map);
}
