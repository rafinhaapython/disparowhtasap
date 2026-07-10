var API = window.location.origin;
var TOKEN = localStorage.getItem('token');
var EDITING_TEMPLATE_ID = null;

if (!TOKEN) window.location.href = '/login';

var authHeaders = {
    'Content-Type': 'application/json',
    'Authorization': 'Bearer ' + TOKEN
};

function showMessage(text, type) {
    if (!type) type = 'success';
    var msg = document.getElementById('message');
    msg.innerHTML = '<div class="message ' + type + '">' + text + '</div>';
    setTimeout(function() { msg.innerHTML = ''; }, 5000);
}

function logout() { localStorage.clear(); window.location.href = '/'; }

function showSection(section, btn) {
    var tabs = document.querySelectorAll('.tab');
    for (var i = 0; i < tabs.length; i++) tabs[i].classList.remove('active');
    btn.classList.add('active');
    document.getElementById('section-whatsapp').classList.add('hidden');
    document.getElementById('section-contacts').classList.add('hidden');
    document.getElementById('section-templates').classList.add('hidden');
    document.getElementById('section-send').classList.add('hidden');
    document.getElementById('section-media').classList.add('hidden');
    document.getElementById('section-schedule').classList.add('hidden');
    document.getElementById('section-' + section).classList.remove('hidden');
    if (section === 'templates') loadTemplates();
    if (section === 'send') loadTemplatesToBulkSelect();
    if (section === 'schedule') loadSchedules();
}

function insertVar(targetId, varName) {
    var textarea = document.getElementById(targetId);
    var start = textarea.selectionStart;
    var end = textarea.selectionEnd;
    textarea.value = textarea.value.substring(0, start) + varName + textarea.value.substring(end);
    textarea.focus();
}

function loadUserData() {
    fetch(API + '/auth/me', {headers: authHeaders})
        .then(function(res) { return res.json(); })
        .then(function(data) { document.getElementById('credits-count').textContent = data.credits || 0; });
    loadContactsCount();
    checkStatus();
}

function loadContactsCount() {
    fetch(API + '/contacts/', {headers: authHeaders})
        .then(function(res) { return res.json(); })
        .then(function(data) { document.getElementById('contacts-count').textContent = data.length || 0; });
}

function connectWhatsApp() {
    showMessage('Gerando QR Code...', 'success');
    fetch(API + '/whatsapp/connect', {method: 'POST', headers: authHeaders})
    .then(function(res) { return res.json(); })
    .then(function(data) {
        if (data.qrcode && data.qrcode.base64) {
            document.getElementById('qr-image').src = data.qrcode.base64;
            document.getElementById('qr-display').classList.remove('hidden');
        } else { setTimeout(getQrCode, 2000); }
    });
}

function getQrCode() {
    fetch(API + '/whatsapp/qrcode', {headers: authHeaders})
        .then(function(res) { return res.json(); })
        .then(function(data) {
            if (data.base64) {
                document.getElementById('qr-image').src = data.base64;
                document.getElementById('qr-display').classList.remove('hidden');
            }
        });
}

function checkStatus() {
    fetch(API + '/whatsapp/status', {headers: authHeaders})
        .then(function(res) { return res.json(); })
        .then(function(data) {
            var state = 'disconnected';
            if (data.instance && data.instance.state) state = data.instance.state;
            if (data.state) state = data.state;
            var el = document.getElementById('wa-status');
            if (state === 'open') el.textContent = '✅';
            else el.textContent = '❌';
        });
}

function addContact() {
    var name = document.getElementById('contact-name').value.trim();
    var phone = document.getElementById('contact-phone').value.trim();
    if (!name || !phone) { showMessage('Preencha tudo', 'error'); return; }
    fetch(API + '/contacts/', {method: 'POST', headers: authHeaders, body: JSON.stringify({name: name, phone: phone})})
    .then(function(res) {
        if (res.ok) {
            showMessage('Adicionado!', 'success');
            document.getElementById('contact-name').value = '';
            document.getElementById('contact-phone').value = '';
            loadContacts(); loadContactsCount();
        }
    });
}

function importCsv() {
    var fileInput = document.getElementById('csv-file');
    if (!fileInput.files[0]) { showMessage('Selecione arquivo', 'error'); return; }
    var formData = new FormData();
    formData.append('file', fileInput.files[0]);
    fetch(API + '/contacts/import', {method: 'POST', headers: {'Authorization': 'Bearer ' + TOKEN}, body: formData})
    .then(function(res) { return res.json(); })
    .then(function(data) { showMessage(data.message || 'OK', 'success'); loadContacts(); loadContactsCount(); });
}

function loadContacts() {
    fetch(API + '/contacts/', {headers: authHeaders})
        .then(function(res) { return res.json(); })
        .then(function(contacts) {
            var tbody = document.getElementById('contacts-body');
            tbody.innerHTML = '';
            if (contacts.length === 0) { tbody.innerHTML = '<tr><td colspan="3">Nenhum contato</td></tr>'; return; }
            for (var i = 0; i < contacts.length; i++) {
                var c = contacts[i];
                tbody.innerHTML += '<tr><td>' + c.name + '</td><td>' + c.phone + '</td><td><button class="btn btn-danger" style="width:auto;padding:6px 12px;margin:0" onclick="deleteContact(' + c.id + ')">Excluir</button></td></tr>';
            }
        });
}

function deleteContact(id) {
    if (!confirm('Excluir?')) return;
    fetch(API + '/contacts/' + id, {method: 'DELETE', headers: authHeaders})
    .then(function(res) { if (res.ok) { loadContacts(); loadContactsCount(); } });
}

function loadTemplates() {
    fetch(API + '/templates/', {headers: authHeaders})
        .then(function(res) { return res.json(); })
        .then(function(templates) {
            var div = document.getElementById('templates-list');
            if (templates.length === 0) { div.innerHTML = '<p>Nenhum template</p>'; return; }
            var html = '';
            for (var i = 0; i < templates.length; i++) {
                var t = templates[i];
                html += '<div style="background:white;padding:15px;border-radius:10px;margin-bottom:10px;border-left:4px solid #25D366"><h4>' + t.title + '</h4><p style="white-space:pre-wrap">' + t.content + '</p><button class="btn" style="width:auto;padding:6px 15px" onclick="editTemplate(' + t.id + ')">Editar</button> <button class="btn btn-danger" style="width:auto;padding:6px 15px" onclick="deleteTemplate(' + t.id + ')">Excluir</button></div>';
            }
            div.innerHTML = html;
        });
}

function saveTemplate() {
    var title = document.getElementById('template-title').value.trim();
    var content = document.getElementById('template-content').value.trim();
    if (!title || !content) { showMessage('Preencha tudo', 'error'); return; }
    var url = API + '/templates/';
    var method = 'POST';
    if (EDITING_TEMPLATE_ID) { url = API + '/templates/' + EDITING_TEMPLATE_ID; method = 'PUT'; }
    fetch(url, {method: method, headers: authHeaders, body: JSON.stringify({title: title, content: content})})
    .then(function(res) {
        if (res.ok) {
            showMessage('Salvo!', 'success');
            document.getElementById('template-title').value = '';
            document.getElementById('template-content').value = '';
            EDITING_TEMPLATE_ID = null;
            document.getElementById('cancel-edit-btn').style.display = 'none';
            loadTemplates();
        }
    });
}

function editTemplate(id) {
    fetch(API + '/templates/', {headers: authHeaders})
        .then(function(res) { return res.json(); })
        .then(function(templates) {
            for (var i = 0; i < templates.length; i++) {
                if (templates[i].id === id) {
                    document.getElementById('template-title').value = templates[i].title;
                    document.getElementById('template-content').value = templates[i].content;
                    EDITING_TEMPLATE_ID = id;
                    document.getElementById('cancel-edit-btn').style.display = 'inline-block';
                    window.scrollTo({top: 0, behavior: 'smooth'});
                    break;
                }
            }
        });
}

function cancelEdit() {
    EDITING_TEMPLATE_ID = null;
    document.getElementById('template-title').value = '';
    document.getElementById('template-content').value = '';
    document.getElementById('cancel-edit-btn').style.display = 'none';
}

function deleteTemplate(id) {
    if (!confirm('Excluir?')) return;
    fetch(API + '/templates/' + id, {method: 'DELETE', headers: authHeaders})
    .then(function(res) { if (res.ok) loadTemplates(); });
}

function loadTemplatesToBulkSelect() {
    fetch(API + '/templates/', {headers: authHeaders})
        .then(function(res) { return res.json(); })
        .then(function(templates) {
            var select = document.getElementById('template-select-bulk');
            select.innerHTML = '<option value="">-- Selecione --</option>';
            for (var i = 0; i < templates.length; i++) {
                select.innerHTML += '<option value="' + templates[i].id + '">' + templates[i].title + '</option>';
            }
        });
}

function loadTemplateToBulk() {
    var id = document.getElementById('template-select-bulk').value;
    if (!id) return;
    fetch(API + '/templates/', {headers: authHeaders})
        .then(function(res) { return res.json(); })
        .then(function(templates) {
            for (var i = 0; i < templates.length; i++) {
                if (templates[i].id == id) { document.getElementById('bulk-text').value = templates[i].content; break; }
            }
        });
}

function sendSingle() {
    var number = document.getElementById('send-number').value.trim();
    var text = document.getElementById('send-text').value.trim();
    if (!number || !text) { showMessage('Preencha tudo', 'error'); return; }
    fetch(API + '/whatsapp/send', {method: 'POST', headers: authHeaders, body: JSON.stringify({number: number, text: text})})
    .then(function(res) { return res.json(); })
    .then(function(data) {
        showMessage(data.message || 'OK', 'success');
        if (data.creditos_restantes !== undefined) document.getElementById('credits-count').textContent = data.creditos_restantes;
    });
}

function loadContactsForBulk(targetId) {
    fetch(API + '/contacts/', {headers: authHeaders})
        .then(function(res) { return res.json(); })
        .then(function(contacts) {
            var div = document.getElementById(targetId);
            if (contacts.length === 0) { div.innerHTML = '<p>Nenhum contato</p>'; return; }
            var html = '<label><input type="checkbox" id="all-' + targetId + '" onclick="toggleAll(\'' + targetId + '\')"> <strong>Todos</strong></label><br>';
            for (var i = 0; i < contacts.length; i++) {
                var c = contacts[i];
                html += '<label style="display:block;padding:5px 0"><input type="checkbox" class="cb-' + targetId + '" value="' + c.id + '"> ' + c.name + ' - ' + c.phone + '</label>';
            }
            div.innerHTML = html;
        });
}

function toggleAll(targetId) {
    var checked = document.getElementById('all-' + targetId).checked;
    var cbs = document.querySelectorAll('.cb-' + targetId);
    for (var i = 0; i < cbs.length; i++) cbs[i].checked = checked;
}

function sendBulk() {
    var text = document.getElementById('bulk-text').value.trim();
    var cbs = document.querySelectorAll('.cb-bulk-contacts:checked');
    var selected = [];
    for (var i = 0; i < cbs.length; i++) selected.push(parseInt(cbs[i].value));
    if (selected.length === 0) { showMessage('Selecione contatos', 'error'); return; }
    if (!text) { showMessage('Digite mensagem', 'error'); return; }
    if (!confirm('Enviar para ' + selected.length + ' contatos?')) return;
    showMessage('Enviando...', 'success');
    fetch(API + '/whatsapp/bulk-send', {method: 'POST', headers: authHeaders, body: JSON.stringify({contact_ids: selected, text: text})})
    .then(function(res) { return res.json(); })
    .then(function(data) {
        showMessage(data.message || 'OK', 'success');
        if (data.creditos_restantes !== undefined) document.getElementById('credits-count').textContent = data.creditos_restantes;
    });
}

function sendMediaSingle() {
    var number = document.getElementById('media-number').value.trim();
    var caption = document.getElementById('media-caption').value.trim();
    var fileInput = document.getElementById('media-file');
    if (!number) { showMessage('Digite numero', 'error'); return; }
    if (!fileInput.files[0]) { showMessage('Selecione arquivo', 'error'); return; }
    var formData = new FormData();
    formData.append('number', number);
    formData.append('caption', caption);
    formData.append('file', fileInput.files[0]);
    showMessage('Enviando...', 'success');
    fetch(API + '/whatsapp/send-media', {method: 'POST', headers: {'Authorization': 'Bearer ' + TOKEN}, body: formData})
    .then(function(res) { return res.json(); })
    .then(function(data) {
        showMessage(data.message || 'OK', 'success');
        if (data.creditos_restantes !== undefined) document.getElementById('credits-count').textContent = data.creditos_restantes;
    });
}

function sendBulkMedia() {
    var caption = document.getElementById('bulk-media-caption').value.trim();
    var fileInput = document.getElementById('bulk-media-file');
    var cbs = document.querySelectorAll('.cb-bulk-media-contacts:checked');
    var selected = [];
    for (var i = 0; i < cbs.length; i++) selected.push(cbs[i].value);
    if (selected.length === 0) { showMessage('Selecione contatos', 'error'); return; }
    if (!fileInput.files[0]) { showMessage('Selecione arquivo', 'error'); return; }
    if (!confirm('Enviar para ' + selected.length + '?')) return;
    var formData = new FormData();
    formData.append('contact_ids', selected.join(','));
    formData.append('caption', caption);
    formData.append('file', fileInput.files[0]);
    showMessage('Enviando...', 'success');
    fetch(API + '/whatsapp/bulk-send-media', {method: 'POST', headers: {'Authorization': 'Bearer ' + TOKEN}, body: formData})
    .then(function(res) { return res.json(); })
    .then(function(data) {
        showMessage(data.message || 'OK', 'success');
        if (data.creditos_restantes !== undefined) document.getElementById('credits-count').textContent = data.creditos_restantes;
    });
}

function loadSchedules() {
    fetch(API + '/schedule/', {headers: authHeaders})
        .then(function(res) { return res.json(); })
        .then(function(schedules) {
            var div = document.getElementById('schedules-list');
            if (schedules.length === 0) { div.innerHTML = '<p>Nenhum agendamento</p>'; return; }
            var html = '';
            for (var i = 0; i < schedules.length; i++) {
                var s = schedules[i];
                var data = new Date(s.scheduled_at + 'Z').toLocaleString('pt-BR');
                var color = '#ffc107';
                var txt = 'Pendente';
                if (s.status === 'sent') { color = '#28a745'; txt = 'Enviado'; }
                if (s.status === 'failed') { color = '#dc3545'; txt = 'Falhou'; }
                if (s.status === 'cancelled') { color = '#6c757d'; txt = 'Cancelado'; }
                if (s.status === 'processing') { color = '#17a2b8'; txt = 'Processando'; }
                html += '<div style="background:white;padding:15px;border-radius:10px;margin-bottom:10px;border-left:4px solid ' + color + '"><h4>' + s.title + ' <span style="background:' + color + ';color:white;padding:4px 10px;border-radius:12px;font-size:12px">' + txt + '</span></h4><p style="white-space:pre-wrap">' + s.content + '</p><p style="color:#666;font-size:12px">📅 ' + data + ' | 👥 ' + s.total_contacts + ' | 📤 ' + s.sent_count + '</p>';
                if (s.status === 'pending') html += '<button class="btn btn-danger" style="width:auto;padding:6px 15px" onclick="cancelSchedule(' + s.id + ')">Cancelar</button>';
                html += '</div>';
            }
            div.innerHTML = html;
        });
}

function createSchedule() {
    var title = document.getElementById('schedule-title').value.trim();
    var content = document.getElementById('schedule-content').value.trim();
    var datetime = document.getElementById('schedule-datetime').value;
    var cbs = document.querySelectorAll('.cb-bulk-schedule-contacts:checked');
    var selected = [];
    for (var i = 0; i < cbs.length; i++) selected.push(parseInt(cbs[i].value));
    if (!title || !content || !datetime) { showMessage('Preencha tudo', 'error'); return; }
    if (selected.length === 0) { showMessage('Selecione contatos', 'error'); return; }
    
    // Converte horario local para ISO UTC
    var isoDate = new Date(datetime).toISOString();
    
    fetch(API + '/schedule/', {
        method: 'POST', 
        headers: authHeaders, 
        body: JSON.stringify({
            title: title, 
            content: content, 
            contact_ids: selected, 
            scheduled_at: isoDate
        })
    })
    .then(function(res) { return res.json().then(function(data) { return {ok: res.ok, data: data}; }); })
    .then(function(result) {
        if (result.ok) {
            showMessage('Agendado!', 'success');
            document.getElementById('schedule-title').value = '';
            document.getElementById('schedule-content').value = '';
            document.getElementById('schedule-datetime').value = '';
            loadSchedules();
        } else {
            showMessage(result.data.detail || 'Erro ao agendar', 'error');
        }
    });
}

function cancelSchedule(id) {
    if (!confirm('Cancelar?')) return;
    fetch(API + '/schedule/' + id, {method: 'DELETE', headers: authHeaders})
    .then(function(res) { if (res.ok) loadSchedules(); });
}

loadUserData();