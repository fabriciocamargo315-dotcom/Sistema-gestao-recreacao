document.addEventListener('DOMContentLoaded', () => {
    configurarMascaraTelefone();
    configurarMascaraDocumento();
});

function openTab(evt, tabId) {
    document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
    document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));

    document.getElementById(tabId).classList.add('active');
    evt.currentTarget.classList.add('active');
}

function configurarMascaraTelefone() {
    const input = document.getElementById('txt_telefone');
    if (!input) return;

    input.addEventListener('input', () => {
        let v = input.value.replace(/\D/g, '').slice(0, 11);

        if (v.length === 0) {
            input.value = '';
            return;
        }

        if (v.length <= 2) {
            input.value = `(${v}`;
        } else if (v.length <= 6) {
            input.value = `(${v.slice(0,2)}) ${v.slice(2)}`;
        } else if (v.length <= 10) {
            input.value = `(${v.slice(0,2)}) ${v.slice(2,6)}-${v.slice(6)}`;
        } else {
            input.value = `(${v.slice(0,2)}) ${v.slice(2,7)}-${v.slice(7,11)}`;
        }

        limparErro('erro-telefone');
    });
}

function configurarMascaraDocumento() {
    const input = document.getElementById('txt_documento');
    if (!input) return;

    input.addEventListener('input', () => {
        let v = input.value.replace(/\D/g, '').slice(0, 14);

        if (v.length === 0) {
            input.value = '';
            return;
        }

        if (v.length <= 11) {
            if (v.length <= 3) {
                input.value = v;
            } else if (v.length <= 6) {
                input.value = `${v.slice(0,3)}.${v.slice(3)}`;
            } else if (v.length <= 9) {
                input.value = `${v.slice(0,3)}.${v.slice(3,6)}.${v.slice(6)}`;
            } else {
                input.value = `${v.slice(0,3)}.${v.slice(3,6)}.${v.slice(6,9)}-${v.slice(9,11)}`;
            }
        } else {
            if (v.length <= 2) {
                input.value = v;
            } else if (v.length <= 5) {
                input.value = `${v.slice(0,2)}.${v.slice(2)}`;
            } else if (v.length <= 8) {
                input.value = `${v.slice(0,2)}.${v.slice(2,5)}.${v.slice(5)}`;
            } else if (v.length <= 12) {
                input.value = `${v.slice(0,2)}.${v.slice(2,5)}.${v.slice(5,8)}/${v.slice(8)}`;
            } else {
                input.value = `${v.slice(0,2)}.${v.slice(2,5)}.${v.slice(5,8)}/${v.slice(8,12)}-${v.slice(12,14)}`;
            }
        }

        limparErro('erro-documento');
    });
}

function validarFormularioCliente(event) {
    const docInput = document.getElementById('txt_documento');
    const telInput = document.getElementById('txt_telefone');

    const docDigitos = (docInput.value || '').replace(/\D/g, '');
    const telDigitos = (telInput.value || '').replace(/\D/g, '');

    if (docDigitos) {
        if (docDigitos.length !== 11 && docDigitos.length !== 14) {
            event.preventDefault();
            mostrarErro('erro-documento', 'Documento deve ter 11 (CPF) ou 14 (CNPJ) dígitos.');
            docInput.focus();
            return false;
        }
    }

    if (telDigitos) {
        if (telDigitos.length !== 10 && telDigitos.length !== 11) {
            event.preventDefault();
            mostrarErro('erro-telefone', 'Telefone deve ter DDD + 8 ou 9 dígitos.');
            telInput.focus();
            return false;
        }
    }

    return true;
}

function mostrarErro(id, msg) {
    const el = document.getElementById(id);
    if (!el) return;
    el.textContent = msg;
}

function limparErro(id) {
    const el = document.getElementById(id);
    if (!el) return;
    el.textContent = '';
}

function carregarClienteParaEdicao(btn) {
    const id        = btn.getAttribute('data-id');
    const nome      = btn.getAttribute('data-nome');
    const email     = btn.getAttribute('data-email');
    const telefone  = btn.getAttribute('data-telefone');
    const documento = btn.getAttribute('data-documento');
    const tipo      = btn.getAttribute('data-tipo');

    document.getElementById('txt_id').value = id;
    document.getElementById('txt_nome').value = nome;
    document.getElementById('txt_email').value = email;
    document.getElementById('txt_telefone').value = telefone;
    document.getElementById('txt_documento').value = documento;
    document.getElementById('select_tipo').value = tipo;

    limparErro('erro-telefone');
    limparErro('erro-documento');

    document.getElementById('titulo-form').innerText = 'Editar Cliente';
    document.getElementById('btn-submit').innerText = 'Atualizar Cliente';
    document.getElementById('btn-cancelar').style.display = 'inline-block';

    const btnCadastroTab = document.querySelectorAll('.tab-btn')[1];
    if (btnCadastroTab) {
        openTab({ currentTarget: btnCadastroTab }, 'tab-cadastro');
    }
}

function limparFormulario() {
    document.getElementById('txt_id').value = '';
    document.getElementById('txt_nome').value = '';
    document.getElementById('txt_email').value = '';
    document.getElementById('txt_telefone').value = '';
    document.getElementById('txt_documento').value = '';
    document.getElementById('select_tipo').value = '';

    limparErro('erro-telefone');
    limparErro('erro-documento');

    document.getElementById('titulo-form').innerText = 'Cadastro de Cliente';
    document.getElementById('btn-submit').innerText = 'Salvar Cliente';
    document.getElementById('btn-cancelar').style.display = 'none';
}
