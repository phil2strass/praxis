(async () => {
  const container = document.querySelector('#practice-map');
  if (!container) return;
  const status = document.querySelector('#map-status');
  let map;
    status.textContent = 'Karte wird geladen …';
    try {
      if (!window.maplibregl) {
        await new Promise((resolve, reject) => {
          const script = document.createElement('script');
          script.src = '/assets/vendor/maplibre/maplibre-gl-csp.js';
          script.onload = resolve; script.onerror = reject;
          document.head.append(script);
        });
      }
      maplibregl.setWorkerUrl('/assets/vendor/maplibre/maplibre-gl-csp-worker.js');
      container.hidden = false;
      const response = await fetch(container.dataset.style);
      if (!response.ok) throw new Error('Map style unavailable');
      const style = await response.json();
      // Consolidate the known duplicate OSM credit, preserving other source credits.
      if (style.sources.protomaps?.attribution === '© OpenStreetMap contributors · Protomaps · Style Randolib / OpenTopoMap (CC BY-SA 3.0)' &&
          style.sources['randolib-vineyards-bw']?.attribution === '© OpenStreetMap contributors · ODbL') {
        style.sources.protomaps.attribution = '© <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a> contributors (ODbL) · <a href="https://protomaps.com/" target="_blank" rel="noopener">Protomaps</a> · Style Randolib / <a href="https://opentopomap.org/about" target="_blank" rel="noopener">OpenTopoMap</a> (<a href="https://creativecommons.org/licenses/by-sa/3.0/" target="_blank" rel="noopener">CC BY-SA 3.0</a>)';
        delete style.sources['randolib-vineyards-bw'].attribution;
      }
      const center = [Number(container.dataset.longitude), Number(container.dataset.latitude)];
      map = new maplibregl.Map({
        container, style, attributionControl: false, center, zoom: 13, minZoom: 5, maxZoom: 19,
        scrollZoom: false, dragRotate: false, pitchWithRotate: false, touchPitch: false,
        locale: {'NavigationControl.ZoomIn': 'Vergrößern', 'NavigationControl.ZoomOut': 'Verkleinern', 'AttributionControl.ToggleAttribution': 'Kartenquellen', 'Map.Title': 'Standort der Praxis'}
      });
      map.addControl(new maplibregl.AttributionControl({compact: false, customAttribution: []}), 'bottom-right');
      map.touchZoomRotate.disableRotation();
      map.addControl(new maplibregl.NavigationControl({showCompass: false}), 'top-left');
      const label = document.createElement('p');
      label.textContent = container.dataset.label;
      const pin = document.createElement('button');
      pin.type = 'button'; pin.className = 'practice-map-pin';
      pin.setAttribute('aria-label', container.dataset.label);
      pin.textContent = '+';
      new maplibregl.Marker({element: pin, anchor: 'bottom'}).setLngLat(center)
        .setPopup(new maplibregl.Popup({offset: 36, closeButton: false}).setDOMContent(label)).addTo(map);
      map.on('load', () => { status.textContent = 'Mit + und − können Sie die Karte vergrößern und verkleinern.'; });
      map.on('error', () => { status.textContent = 'Die Karte ist derzeit nicht vollständig verfügbar. Nutzen Sie bitte die Adresse und Anfahrtshinweise auf dieser Seite.'; });
      new ResizeObserver(() => map.resize()).observe(container);
      const expand = document.querySelector('#expand-map');
      const dialog = document.querySelector('#map-dialog');
      const home = container.parentNode;
      const next = container.nextSibling;
      let previousOverflow;
      expand.hidden = false;
      expand.addEventListener('click', () => {
        previousOverflow = document.body.style.overflow;
        document.querySelector('#map-dialog-content').append(container);
        dialog.showModal();
        document.body.style.overflow = 'hidden';
        map.scrollZoom.enable();
        map.resize();
      });
      document.querySelector('#close-map').addEventListener('click', () => dialog.close());
      dialog.addEventListener('click', event => {
        const bounds = dialog.getBoundingClientRect();
        if (event.target === dialog && (event.clientX < bounds.left || event.clientX > bounds.right || event.clientY < bounds.top || event.clientY > bounds.bottom)) dialog.close();
      });
      dialog.addEventListener('close', () => {
        home.insertBefore(container, next);
        document.body.style.overflow = previousOverflow;
        map.scrollZoom.disable();
        map.resize();
        expand.focus({preventScroll: true});
      });
    } catch {
      map?.remove(); container.hidden = true;
      status.textContent = 'Die Karte konnte nicht geladen werden. Bitte laden Sie die Seite erneut oder nutzen Sie die Anfahrtshinweise.';
    }
})();
