(function () {
  var meta = document.querySelector('meta[name="csrf-token"]');
  var token = meta ? meta.content : '';
  if (!token) return;

  function mesmaOrigem(url) {
    try {
      return new URL(url, window.location.href).origin === window.location.origin;
    } catch (e) {
      return true;
    }
  }

  var originalFetch = window.fetch;
  if (originalFetch) {
    window.fetch = function (input, init) {
      init = init || {};
      var url = typeof input === 'string' ? input : (input && input.url) || '';
      var metodo = (init.method || (input && input.method) || 'GET').toUpperCase();
      if (metodo !== 'GET' && metodo !== 'HEAD' && mesmaOrigem(url)) {
        var headers = new Headers(init.headers || (input && input.headers) || {});
        if (!headers.has('X-CSRFToken')) headers.set('X-CSRFToken', token);
        init.headers = headers;
        init.credentials = init.credentials || 'same-origin';
      }
      return originalFetch.call(this, input, init);
    };
  }

  var abrir = XMLHttpRequest.prototype.open;
  XMLHttpRequest.prototype.open = function (metodo, url) {
    this._csrfMetodo = (metodo || 'GET').toUpperCase();
    this._csrfUrl = url;
    return abrir.apply(this, arguments);
  };
  var enviar = XMLHttpRequest.prototype.send;
  XMLHttpRequest.prototype.send = function () {
    if (this._csrfMetodo !== 'GET' && this._csrfMetodo !== 'HEAD' && mesmaOrigem(this._csrfUrl)) {
      try { this.setRequestHeader('X-CSRFToken', token); } catch (e) {}
    }
    return enviar.apply(this, arguments);
  };

  function injetarEmFormularios() {
    document.querySelectorAll('form').forEach(function (form) {
      if ((form.method || '').toLowerCase() !== 'post') return;
      if (form.querySelector('input[name="csrf_token"]')) return;
      var campo = document.createElement('input');
      campo.type = 'hidden';
      campo.name = 'csrf_token';
      campo.value = token;
      form.appendChild(campo);
    });
  }
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', injetarEmFormularios);
  } else {
    injetarEmFormularios();
  }
})();
