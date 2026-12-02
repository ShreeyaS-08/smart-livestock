// Live location card on the animal profile page.
// Every 3 seconds it asks the website for this animal's latest location.
(function () {
  var card = document.getElementById("gps-card");
  if (!card) return;

  var url = card.dataset.url;
  var emptyBox = document.getElementById("gps-empty");
  var dataBox = document.getElementById("gps-data");
  var badge = document.getElementById("gps-status");
  var map = null;
  var marker = null;

  if (typeof L === "undefined") {
    emptyBox.textContent = "The map could not load. Please check your internet connection.";
    return;
  }

  function showLocation(loc) {
    var position = [loc.latitude, loc.longitude];

    emptyBox.classList.add("hidden");
    dataBox.classList.remove("hidden");

    document.getElementById("gps-lat").textContent = loc.latitude.toFixed(6);
    document.getElementById("gps-lng").textContent = loc.longitude.toFixed(6);
    document.getElementById("gps-sats").textContent = loc.satellites;
    document.getElementById("gps-time").textContent =
      formatTime(loc.updated_at) + " (" + agoText(loc.updated_at) + ")";

    if (isLive(loc.updated_at)) {
      badge.textContent = "Live";
      badge.className = "badge badge-live";
    } else {
      badge.textContent = "Last seen " + agoText(loc.updated_at);
      badge.className = "badge badge-stale";
    }

    // Create the map the first time, afterwards only move the marker
    if (map === null) {
      map = L.map("profile-map").setView(position, 16);
      addMapTiles(map);
      marker = L.marker(position).addTo(map);
    } else {
      marker.setLatLng(position);
      if (!map.getBounds().contains(position)) {
        map.panTo(position);
      }
    }
    map.invalidateSize();
  }

  function showNoLocation(message) {
    dataBox.classList.add("hidden");
    emptyBox.classList.remove("hidden");
    emptyBox.textContent = message;
    badge.textContent = "No GPS";
    badge.className = "badge badge-none";
  }

  function check() {
    fetch(url)
      .then(function (response) { return response.json(); })
      .then(function (data) {
        if (data.has_location) {
          showLocation(data);
        } else {
          showNoLocation("No GPS location has been received for this animal yet.");
        }
      })
      .catch(function () {
        showNoLocation("Cannot reach the website server right now.");
      });
  }

  check();
  setInterval(check, 3000);
})();
