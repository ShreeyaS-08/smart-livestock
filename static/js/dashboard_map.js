// Live herd map on the dashboard: one marker for every animal that has a GPS location.
// Every 3 seconds it asks the website for the latest locations and moves the markers.
(function () {
  var card = document.getElementById("herd-map-card");
  if (!card) return;

  var url = card.dataset.url;
  var mapDiv = document.getElementById("herd-map");
  var statusText = document.getElementById("herd-map-status");
  var map = null;
  var markers = {};      // animal_pk -> Leaflet marker

  if (typeof L === "undefined") {
    statusText.textContent = "The map could not load. Please check your internet connection.";
    return;
  }

  function popupHtml(loc) {
    var state = isLive(loc.updated_at) ? "Live" : "Last seen " + agoText(loc.updated_at);
    return "<strong>" + escapeHtml(loc.name) + "</strong><br>" +
           "ID: " + escapeHtml(loc.animal_id) + "<br>" +
           loc.latitude.toFixed(6) + ", " + loc.longitude.toFixed(6) + "<br>" +
           escapeHtml(state) + "<br>" +
           '<a href="/animals/' + loc.animal_pk + '">Open profile</a>';
  }

  function updateMap(locations) {
    if (locations.length === 0) {
      mapDiv.classList.add("hidden");
      statusText.textContent = "No animal is sending GPS yet. Locations appear here automatically.";
      return;
    }

    // Create the map the first time a location arrives
    if (map === null) {
      mapDiv.classList.remove("hidden");
      map = L.map("herd-map");
      addMapTiles(map);
    }

    var seen = {};
    var newMarker = false;
    var positions = [];

    locations.forEach(function (loc) {
      var position = [loc.latitude, loc.longitude];
      positions.push(position);
      seen[loc.animal_pk] = true;

      if (markers[loc.animal_pk]) {
        markers[loc.animal_pk].setLatLng(position);
        markers[loc.animal_pk].setPopupContent(popupHtml(loc));
      } else {
        markers[loc.animal_pk] = L.marker(position).addTo(map).bindPopup(popupHtml(loc));
        newMarker = true;
      }
    });

    // Remove markers of animals that no longer have a location (for example deleted)
    Object.keys(markers).forEach(function (pk) {
      if (!seen[pk]) {
        map.removeLayer(markers[pk]);
        delete markers[pk];
      }
    });

    // Zoom to fit everyone only when a new animal appears (so the map does not jump around)
    if (newMarker) {
      map.invalidateSize();
      if (positions.length === 1) {
        map.setView(positions[0], 16);
      } else {
        map.fitBounds(positions, { padding: [40, 40], maxZoom: 17 });
      }
    }

    statusText.textContent = locations.length + (locations.length === 1 ? " animal" : " animals") +
                             " with GPS. Updates every few seconds.";
  }

  function check() {
    fetch(url)
      .then(function (response) { return response.json(); })
      .then(updateMap)
      .catch(function () {
        statusText.textContent = "Cannot reach the website server right now.";
      });
  }

  check();
  setInterval(check, 3000);
})();
