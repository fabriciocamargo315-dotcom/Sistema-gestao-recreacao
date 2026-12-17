document.addEventListener('DOMContentLoaded', () => {
    aplicarMascaras();
});

function openTab(evt, tabName) {
    let i, tabcontent, tablinks;
    
    tabcontent = document.getElementsByClassName("tab-content");
    for (i = 0; i < tabcontent.length; i++) {
        tabcontent[i].classList.remove("active");
    }
    
    tablinks = document.getElementsByClassName("tab-btn");
    for (i = 0; i < tablinks.length; i++) {
        tablinks[i].classList.remove("active");
    }
    
    document.getElementById(tabName).classList.add("active");
    evt.currentTarget.classList.add("active");
}

function carregarAjudanteParaEdicao(btn) {
    const abaCadastro = document.querySelectorAll('.tab-btn')[1];
    if (abaCadastro) abaCadastro.click();

    document.getElementById('txt_id').value = btn.dataset.id;
    document.getElementById('txt_nome').value = btn.dataset.nome;
    document.getElementById('txt_telefone').value = btn.dataset.telefone;
    document.getElementById('txt_documento').value = btn.dataset.documento;

    document.getElementById('titulo-form').innerText = "Editar Ajudante";
    document.getElementById('btn-submit').innerText = "Atualizar Ajudante";
    document.getElementById('btn-cancelar').classList.remove('d-none');
}

function limparFormularioAjudante() {
    document.getElementById('form-ajudante').reset();
    document.getElementById('txt_id').value = "";
    
    document.getElementById('titulo-form').innerText = "Cadastro de Ajudante";
    document.getElementById('btn-submit').innerText = "Salvar Ajudante";
    document.getElementById('btn-cancelar').classList.add('d-none');
}

function validarFormularioAjudante(event) {
    const nome = document.getElementById('txt_nome').value;
    const telefone = document.getElementById('txt_telefone').value;
    const documento = document.getElementById('txt_documento').value;

    if (!nome.trim()) {
        alert("O nome é obrigatório.");
        event.preventDefault();
        return false;
    }

    if (telefone && telefone.length < 14) {
        alert("Por favor, preencha um telefone válido.");
        event.preventDefault();
        return false;
    }

    if (documento && documento.length < 14) {
        alert("Por favor, preencha um CPF válido.");
        event.preventDefault();
        return false;
    }

    return true;
}

function aplicarMascaras() {
    const inputTelefone = document.getElementById('txt_telefone');
    const inputDocumento = document.getElementById('txt_documento');

    if (inputTelefone) {
        inputTelefone.addEventListener('input', (e) => {
            let v = e.target.value.replace(/\D/g, '');
            if (v.length > 11) v = v.slice(0, 11);
            
            if (v.length > 10) {
                v = v.replace(/^(\d{2})(\d{5})(\d{4}).*/, '($1) $2-$3');
            } else if (v.length > 6) {
                v = v.replace(/^(\d{2})(\d{4})(\d{0,4}).*/, '($1) $2-$3');
            } else if (v.length > 2) {
                v = v.replace(/^(\d{2})(\d{0,5}).*/, '($1) $2');
            } else {
                v = v.replace(/^(\d*)/, '($1');
            }
            e.target.value = v;
        });
    }

    if (inputDocumento) {
        inputDocumento.addEventListener('input', (e) => {
            let v = e.target.value.replace(/\D/g, '');
            if (v.length > 11) v = v.slice(0, 11);
            
            v = v.replace(/(\d{3})(\d)/, '$1.$2');
            v = v.replace(/(\d{3})(\d)/, '$1.$2');
            v = v.replace(/(\d{3})(\d{1,2})$/, '$1-$2');
            
            e.target.value = v;
        });
    }
}
