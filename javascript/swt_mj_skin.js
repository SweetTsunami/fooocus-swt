// fooocus-swt: Midjourney-style skin behaviour.
// Loaded only when the preset or config.txt sets "swt_ui_skin": "mj" (see modules/ui_gradio_extensions.py).
// Everything here is cosmetic: it clicks the existing U1-4 / V1-4 buttons and never talks to the backend itself.

(function () {
    // The skin is designed for the dark palette, so switch to it once (same mechanism as --theme dark).
    if (!window.location.href.includes('__theme=')) {
        set_theme('dark');
    }

    function swtGalleryUrl() {
        const meta = document.querySelector('meta[name="swt-gallery-port"]');
        const port = meta ? meta.content : '7866';
        return `${window.location.protocol}//${window.location.hostname}:${port}/`;
    }

    // Per-image hover actions on the result grid. Index i maps to the i-th image of the last result,
    // which is exactly what the U(i+1) / V(i+1) buttons act on. Items past the 4th (e.g. the optional
    // image wall) get no actions.
    function swtAddHoverActions() {
        const items = gradioApp().querySelectorAll('#final_gallery .grid-container > .thumbnail-item');
        items.forEach((item, i) => {
            if (i > 3 || item.querySelector('.swt-hover-actions')) return;
            const bar = document.createElement('div');
            bar.className = 'swt-hover-actions';
            [['U', 'mj_u', 'Upscale'], ['V', 'mj_v', 'Vary']].forEach(([label, idPrefix, title]) => {
                // span, not button: the thumbnail itself is a <button> and buttons cannot nest
                const action = document.createElement('span');
                action.className = 'swt-hover-action';
                action.setAttribute('role', 'button');
                action.title = `${title} image ${i + 1}`;
                action.textContent = `${label}${i + 1}`;
                action.addEventListener('click', (ev) => {
                    ev.preventDefault();
                    ev.stopPropagation(); // do not open the gallery preview
                    gradioApp().querySelector(`#${idPrefix}${i + 1}`)?.click();
                });
                bar.appendChild(action);
            });
            item.appendChild(bar);
        });
    }

    function swtAddGalleryLink() {
        if (document.getElementById('swt_gallery_link')) return;
        const link = document.createElement('a');
        link.id = 'swt_gallery_link';
        link.href = swtGalleryUrl();
        link.target = '_blank';
        link.rel = 'noopener';
        link.textContent = 'Gallery';
        link.title = 'Opens the gallery page. Start it with launchers/run_gallery.bat first.';
        document.body.appendChild(link);
    }

    onUiLoaded(() => {
        document.body.classList.add('swt-mj');
        swtAddGalleryLink();
        swtAddHoverActions();
    });
    onAfterUiUpdate(swtAddHoverActions);
})();
