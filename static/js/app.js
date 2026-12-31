/* Small page behaviour. Every page also works without this file. */
(function () {
    'use strict';

    /* A link with data-dialog opens that page's [data-dialog-content] in a dialog.
       Anything unexpected (login needed, no permission, network error) opens the page itself. */
    const dialog = document.getElementById('app-dialog');

    async function openDialog(link) {
        const url = link.href;
        try {
            const response = await fetch(url, {cache: 'no-store', credentials: 'same-origin'});
            if (!response.ok || response.redirected) throw new Error('not a dialog page');
            const page = new DOMParser().parseFromString(await response.text(), 'text/html');
            const content = page.querySelector('[data-dialog-content]');
            if (!content) throw new Error('not a dialog page');
            content.querySelectorAll('form:not([action])').forEach(function (form) {
                form.setAttribute('action', url);
            });
            dialog.replaceChildren(document.importNode(content, true));
            dialog.showModal();
        } catch (error) {
            window.location.assign(url);
        }
    }

    document.addEventListener('click', function (event) {
        const plainClick = event.button === 0 && !(event.ctrlKey || event.metaKey || event.shiftKey || event.altKey);
        if (!plainClick) return;
        const link = event.target.closest('a[data-dialog]');
        if (link && dialog) {
            event.preventDefault();
            openDialog(link);
            return;
        }
        if (dialog && dialog.open && event.target.closest('[data-dialog-close]')) {
            event.preventDefault();
            dialog.close();
        }
    });

    /* A form that changes data is sent once. The button is disabled after the browser has read its name and value. */
    document.addEventListener('submit', function (event) {
        const form = event.target;
        if (event.defaultPrevented || form.method !== 'post') return;
        if (form.dataset.sent) {
            event.preventDefault();
            return;
        }
        form.dataset.sent = 'true';
        setTimeout(function () {
            form.querySelectorAll('[type="submit"]').forEach(function (button) { button.disabled = true; });
        });
    });
    window.addEventListener('pageshow', function (event) {
        if (!event.persisted) return;  // only a page restored by the back button
        document.querySelectorAll('form[data-sent]').forEach(function (form) {
            delete form.dataset.sent;
            form.querySelectorAll('[type="submit"]').forEach(function (button) { button.disabled = false; });
        });
    });

    /* Show or hide a password. */
    function icon(name) {
        const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
        svg.setAttribute('class', 'icon');
        svg.setAttribute('aria-hidden', 'true');
        const use = document.createElementNS('http://www.w3.org/2000/svg', 'use');
        use.setAttribute('href', document.body.dataset.icons + '#' + name);
        svg.append(use);
        return svg;
    }

    document.querySelectorAll('input[type="password"]').forEach(function (input) {
        const group = document.createElement('div');
        group.className = 'input-group input-group-flat';
        const holder = document.createElement('span');
        holder.className = 'input-group-text';
        const button = document.createElement('button');
        button.type = 'button';
        button.className = 'link-secondary input-group-link border-0 bg-transparent p-0';

        function show(visible) {
            input.type = visible ? 'text' : 'password';
            button.setAttribute('aria-label', visible ? 'Hide password' : 'Show password');
            button.replaceChildren(icon(visible ? 'eye-off' : 'eye'));
        }

        input.before(group);
        holder.append(button);
        group.append(input, holder);
        show(false);
        button.addEventListener('click', function () { show(input.type === 'password'); });
        if (input.form) input.form.addEventListener('submit', function () { show(false); });
    });
})();
