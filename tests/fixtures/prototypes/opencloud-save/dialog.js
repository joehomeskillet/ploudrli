'use strict';

// Lokale Beispieldaten des Design-Prototyps. Der echte Dialog bezieht seine Liste von OpenCloud.
const profiles = {
  leitung_schreibdienst: ['Petra Zimmermann', 'Leitung Schreibdienst', 'klinik haupt ambulanz'],
  chefarzt: ['Dr. Markus Brunner', 'Chefarzt', 'klinik haupt ambulanz'],
  assistenzaerztin: ['Dr. Laura Keller', 'Assistenzärztin', 'klinik haupt'],
  arzt_ambulant: ['Dr. med. Daniel Wyss', 'Arzt Ambulanz', 'ambulanz'],
  psychologe: ['lic. phil. Judith Frei', 'Psychologie', 'klinik haupt'],
  psychologe_ambulant: ['M.Sc. Claire Rochat', 'Psychologie Ambulanz', 'ambulanz'],
  pflege: ['Nadine Roth', 'Pflege', 'klinik haupt'],
  schreibkraft: ['Sandra Meier', 'Schreibdienst', 'klinik haupt'],
  schreibkraft_ambulant: ['Monika Steiner', 'Schreibdienst Ambulanz', 'ambulanz share'],
  sozialarbeit: ['Reto Hofer', 'Sozialarbeit', 'klinik haupt'],
  datenschutz: ['Dr. iur. Katrin Vogel', 'Datenschutz', 'lesen'],
  klinik_it: ['Thomas Gerber', 'Klinik-IT', '']
};
const common = { Allgemein: { Unterlagen: {} } };
const spaces = {
  personal: { name: 'Persönlich', type: 'Persönlicher Bereich', icon: 'person', tree: { Notizen: {}, Unterlagen: {} } },
  haupt: { name: 'Team Hauptklinik', type: 'Teambereich', icon: 'team', tree: common },
  ambulanz: { name: 'Team Ambulanz', type: 'Teambereich', icon: 'team', tree: common },
  klinik: { name: 'Klinik', type: 'Gemeinsamer Klinikbereich', icon: 'clinic', tree: {
    Allgemein: {}, Faelle: { '00142': { Verlauf: { Berichte: {} } }, '142': {}, '00004201': {}, 'FID-0007': {} }
  } },
  lesen: { name: 'Lesemappe', type: 'Nur lesen', icon: 'lock', tree: common },
  share: { name: 'Fremdfreigabe Schreibdienst Ambulanz', type: 'Freigegebener Teilordner', icon: 'folder', tree: { Unterlagen: {} } }
};
const $ = id => document.getElementById(id);
const dialog = $('save-dialog');
const files = new Map();
const uncertainOperations = new Map();
let currentPath = [];
let history = [];
let revoked = new Set();
let conflictKey = '';
let phase = 'pick';
let activeScenario = 'normal';
let saved = null;
let dirty = false;
let editFromPicker = false;
let version = 3;
let body = 'Die vereinbarten Schritte wurden gemeinsam besprochen. Die Rückmeldung aus dem Gespräch wurde festgehalten.';
const nextStep = 'Beim nächsten Gespräch wird der Verlauf gemeinsam besprochen.';

function element(tag, text, className) {
  const el = document.createElement(tag);
  if (text !== undefined) el.textContent = text;
  if (className) el.className = className;
  return el;
}
function icon(name) {
  const ns = 'http://www.w3.org/2000/svg';
  const svg = document.createElementNS(ns, 'svg');
  svg.setAttribute('class', 'icon');
  svg.setAttribute('aria-hidden', 'true');
  const use = document.createElementNS(ns, 'use');
  use.setAttribute('href', '#i-' + name);
  svg.append(use);
  return svg;
}
const field = $('filename');
const isCase = () => !$('no-fid').checked;
const defaultName = () => (isCase() ? 'Verlaufsbericht-00142' : 'Verlaufsbericht') + '.' + $('format').value;
const available = () => ['personal', ...profiles[$('profile').value][2].split(' ').filter(Boolean)];
const pathText = () => currentPath.length ? [spaces[currentPath[0]].name, ...currentPath.slice(1)].join(' / ') : '';
const scopeKey = () => JSON.stringify([currentPath[0] === 'personal' ? $('profile').value : '', ...currentPath]);
const fileKey = () => JSON.stringify([scopeKey(), field.value]);
const operationKey = () => JSON.stringify([$('profile').value, fileKey()]);
const revokedKey = path => JSON.stringify([$('profile').value, ...path]);
const readonly = () => currentPath[0] === 'lesen' ||
  currentPath.some((part, index) => revoked.has(revokedKey(currentPath.slice(0, index + 1))));
const conflictText = 'Eine Datei mit diesem Namen ist bereits vorhanden. Ändere den Dateinamen oder wähle einen anderen Ordner.';
const frozen = () => ['pending','unknown','open-status'].includes(phase);
const canClose = () => phase !== 'pending';
const sourceMeta = () => [isCase() ? 'Fall-ID 00142' : 'Ohne Fall-ID', 'Version\u00a0' + version].join(' · ');

function showCard() {
  const [name, role] = profiles[$('profile').value];
  $('account-name').textContent = name;
  $('initials').textContent = name.split(' ').slice(-2).map(word => word[0]).join('');
  $('initials').title = role;
  $('version').textContent = 'Version ' + version;
  $('doc-meta').textContent = [isCase() ? 'Fall-ID 00142' : 'Ohne Fall-ID', dirty ? 'Ungespeicherte Änderungen' : 'Gespeicherte Fassung'].join(' · ');
  $('doc-body').textContent = body;
  $('card-note').textContent = '';
}
function validation() {
  const name = field.value;
  const suffix = '.' + $('format').value;
  if (!name.trim()) return 'Gib einen Dateinamen ein.';
  if (name !== name.trim() || name.endsWith('.') || /[<>:"/\\|?*\u0000-\u001f\u007f]/u.test(name)) {
    return 'Verwende einen gültigen Dateinamen ohne Pfad, Sonderzeichen oder Leerzeichen am Rand.';
  }
  if (new TextEncoder().encode(name).length > 255) return 'Der Dateiname ist zu lang.';
  if (!name.toLowerCase().endsWith(suffix) || name.length === suffix.length) return 'Der Dateiname braucht einen Namen vor der Endung ' + suffix + '.';
  return '';
}
function message(text = '', remedy = '') {
  $('message').hidden = !text;
  $('message-text').textContent = text;
  $('remedy').hidden = !remedy;
  $('remedy').textContent = remedy;
}
function updateForm() {
  const operation = uncertainOperations.get(operationKey());
  if (phase === 'pick' && operation) {
    phase = operation;
  } else if (phase === 'unresolved' && !operation) {
    phase = 'pick';
    message();
  }
  if (phase === 'unknown' || phase === 'open-status') {
    message('Der Speicherstatus ist unklar. Prüfe, ob die Datei angekommen ist.', 'Status prüfen');
  } else if (phase === 'unresolved') {
    message('Das Ergebnis ist weiterhin offen. Du kannst den Dialog schliessen. Ein erneutes Speichern unter diesem Namen bleibt gesperrt.');
  } else if (phase === 'pick' && conflictKey === fileKey()) {
    message(conflictText);
  }
  const error = validation();
  $('name-error').textContent = error;
  field.setAttribute('aria-invalid', String(Boolean(error)));
  const blocked = frozen() || ['expired','offline','dirty','unresolved'].includes(phase);
  $('save').disabled = !currentPath.length || readonly() || Boolean(error) || blocked || conflictKey === fileKey();
  $('save').textContent = phase === 'pending' ? 'Wird gespeichert…' : 'Speichern';
  field.disabled = frozen();
  $('format').disabled = frozen();
  $('back').disabled = !history.length || frozen();
  $('up').disabled = !currentPath.length || frozen();
  $('cancel').disabled = !canClose();
  $('cancel').textContent = ['unknown','open-status','unresolved'].includes(phase) ? 'Schliessen' : 'Abbrechen';
  $('close-dialog').disabled = !canClose();
  $('rights').textContent = !currentPath.length ? 'Wähle einen Arbeitsbereich.' : readonly()
    ? 'Du kannst diesen Ordner ansehen. Wähle zum Speichern einen beschreibbaren Ordner.'
    : 'Für die Kopie gelten die Zugriffsrechte dieses Ordners.';
  $('path').textContent = pathText() || 'Noch kein Zielordner gewählt';
}
function navigate(next, remember = true) {
  if (frozen()) return;
  if (remember) history.push(currentPath);
  currentPath = next;
  if (!['dirty','expired','offline'].includes(phase)) {
    phase = 'pick';
    message();
  }
  renderLocation();
  $('listing-title').focus({preventScroll:true});
}
function locationRow(name, detail, symbol, next) {
  const button = element('button', undefined, 'location');
  button.type = 'button';
  button.setAttribute('aria-label', name);
  button.disabled = frozen();
  const tile = element('span', undefined, 'tile');
  tile.append(icon(symbol));
  const texts = element('span', undefined, 'texts');
  texts.append(element('strong', name));
  if (detail) texts.append(element('small', detail));
  const arrow = element('span', '›', 'chevron');
  arrow.setAttribute('aria-hidden','true');
  button.append(tile, texts, arrow);
  button.addEventListener('click', () => navigate(next));
  return button;
}
function renderLocation() {
  const crumbs = $('crumbs');
  crumbs.replaceChildren();
  const names = ['Arbeitsbereiche', ...(currentPath.length ? [spaces[currentPath[0]].name, ...currentPath.slice(1)] : [])];
  names.forEach((name, i) => {
    if (i) { const divider = element('span', '›'); divider.setAttribute('aria-hidden','true'); crumbs.append(divider); }
    const button = element('button', name);
    if (i === names.length - 1) button.setAttribute('aria-current','location');
    button.disabled = frozen() || i === names.length - 1;
    button.addEventListener('click', () => navigate(currentPath.slice(0,i)));
    crumbs.append(button);
  });
  const list = $('locations');
  list.replaceChildren();
  $('listing-title').textContent = currentPath.length ? 'Ordnerinhalt' : 'Arbeitsbereiche';
  if (!currentPath.length) {
    available().forEach(id => list.append(locationRow(spaces[id].name, spaces[id].type, spaces[id].icon, [id])));
  } else {
    let node = spaces[currentPath[0]].tree;
    for (const part of currentPath.slice(1)) node = node[part];
    Object.keys(node).sort((a,b) => a.localeCompare(b,'de-CH')).forEach(name => {
      list.append(locationRow(name, readonly() ? 'Nur lesen' : '', 'folder', [...currentPath,name]));
    });
    for (const file of files.values()) {
      if (file.scope !== scopeKey()) continue;
      const row = element('div', undefined, 'file-entry');
      row.append(icon('file'), element('span', file.name));
      list.append(row);
    }
  }
  const count = list.children.length;
  $('list-count').textContent = count === 1 ? '1 Eintrag' : count + ' Einträge';
  if (!count) list.append(element('p','Der Ordner ist leer.','empty'));
  updateForm();
}
function openPicker() {
  currentPath = [];
  history = [];
  conflictKey = '';
  revoked = new Set();
  activeScenario = $('scenario').value;
  phase = dirty ? 'dirty' : 'pick';
  saved = null;
  $('picker').hidden = false;
  $('result').hidden = true;
  $('dialog-title').textContent = 'In OpenCloud speichern';
  $('dialog-meta').textContent = 'Verlaufsbericht · ' + sourceMeta();
  $('format').value = 'md';
  field.value = defaultName();
  message();
  if (dirty) message('Es gibt ungespeicherte Änderungen. Speichere zuerst die gewünschte Dokumentfassung.', 'Zur Bearbeitung');
  renderLocation();
  dialog.showModal();
  if (dirty) $('remedy').focus();
  else $('locations').querySelector('button')?.focus();
}
function storeCopy() {
  const copy = {name: field.value, path: pathText(), scope: scopeKey(), source: sourceMeta(), body};
  files.set(fileKey(), copy);
  return copy;
}
function showReceipt(copy) {
  saved = copy;
  phase = 'success';
  $('picker').hidden = true;
  $('result').hidden = false;
  $('result').dataset.count = String(files.size);
  $('dialog-title').textContent = 'Speichern abgeschlossen';
  $('dialog-meta').textContent = 'Lokale Simulation';
  $('result-title').textContent = 'In OpenCloud gespeichert';
  $('saved-name').textContent = saved.name;
  $('saved-path').textContent = saved.path;
  $('preview-body').hidden = true;
  $('open-file').hidden = false;
  $('close-dialog').disabled = false;
  $('result-title').focus();
}
function save() {
  if ($('save').disabled || phase !== 'pick') return;
  const condition = activeScenario;
  activeScenario = 'normal';
  if (files.has(fileKey()) || condition === 'conflict') {
    conflictKey = fileKey();
    if (!files.has(conflictKey)) {
      files.set(conflictKey, {scope: scopeKey(), name: field.value});
    }
    field.focus();
    field.select();
  } else if (condition === 'revoked') {
    revoked.add(revokedKey(currentPath));
    message('Das Schreibrecht wurde entzogen. Wähle einen anderen Zielordner.');
  } else if (condition === 'expired') {
    phase = 'expired';
    message('Deine Anmeldung ist abgelaufen. Erneuere die Verbindung und klicke danach auf Speichern.', 'Verbindung erneuern');
  } else if (condition === 'offline') {
    phase = 'offline';
    message('Keine Verbindung. Die Datei wurde nicht übertragen. Prüfe die Verbindung vor einem neuen Versuch.', 'Verbindung prüfen');
  } else if (condition === 'unknown' || condition === 'unknown-open') {
    // One fixture records arrival before the response is lost. Status checks only read.
    if (condition === 'unknown') storeCopy();
    phase = condition === 'unknown' ? 'unknown' : 'open-status';
    uncertainOperations.set(operationKey(), phase);
  } else {
    phase = 'pending';
    message('Die Kopie wird am gewählten Ort gespeichert.');
    window.setTimeout(() => showReceipt(storeCopy()), 180);
  }
  renderLocation();
  if (['expired','offline','unknown','open-status'].includes(phase)) $('remedy').focus();
}
function edit(fromPicker = false) {
  editFromPicker = fromPicker;
  if (dialog.open) dialog.close();
  $('draft').value = body;
  $('editor').showModal();
  $('draft').focus();
}
for (const [id, [name,role]] of Object.entries(profiles)) $('profile').add(new Option(name + ' · ' + role,id));
$('profile').onchange = showCard;
$('no-fid').onchange = showCard;
$('scenario').onchange = () => { dirty = $('scenario').value === 'dirty'; showCard(); };
$('launch').onclick = openPicker;
$('edit').onclick = () => edit();
$('confirm-edit').onclick = () => {
  if (!$('draft').value.trim()) { $('draft').focus(); return; }
  body = $('draft').value;
  version += 1;
  dirty = false;
  if ($('scenario').value === 'dirty') $('scenario').value = 'normal';
  $('editor').close();
  showCard();
  $('card-note').textContent = 'Die bearbeitete Fassung wurde in der Vorlage gespeichert.';
  (editFromPicker ? $('launch') : $('edit')).focus();
};
$('discard-edit').onclick = () => $('editor').close();
for (const [id,ext] of [['download-word','.docx'],['download-markdown','.md']]) {
  $(id).onclick = () => { $('card-note').textContent = 'Download-Vorschau · Verlaufsbericht' + (isCase() ? '-00142' : '') + ext; };
}
$('back').onclick = () => { if (history.length) navigate(history.pop(),false); };
$('up').onclick = () => navigate(currentPath.slice(0,-1));
field.oninput = () => {
  if (phase === 'pick' && conflictKey && conflictKey !== fileKey()) message();
  updateForm();
};
$('format').onchange = () => {
  field.value = field.value.replace(/\.(md|docx)$/i,'') + '.' + $('format').value;
  field.oninput();
};
$('save').onclick = save;
$('remedy').onclick = () => {
  if (phase === 'dirty') return edit(true);
  if (phase === 'unknown' || phase === 'open-status') {
    const copy = files.get(fileKey());
    if (phase === 'unknown' && copy) {
      uncertainOperations.delete(operationKey());
      showReceipt(copy);
    } else {
      phase = 'unresolved';
      uncertainOperations.set(operationKey(), phase);
      renderLocation();
      $('cancel').focus();
    }
    return;
  }
  if (phase === 'expired' || phase === 'offline') {
    phase = 'pick';
    message('Die Verbindung ist wieder bereit. Klicke auf Speichern.');
    renderLocation();
    $('save').focus();
  }
};
for (const id of ['cancel','finish','close-dialog']) $(id).onclick = () => { if (canClose()) dialog.close(); };
dialog.addEventListener('cancel', event => { if (!canClose()) event.preventDefault(); });
dialog.addEventListener('close', () => { if (!$('editor').open) $('launch').focus(); });
$('open-file').onclick = () => {
  $('dialog-title').textContent = 'OpenCloud-Vorschau';
  $('result-title').textContent = 'Gespeicherte Datei';
  $('dialog-meta').textContent = 'Lokale, schreibgeschützte Vorschau';
  $('preview-body').replaceChildren(element('p',saved.source), element('h3','Gesprächsverlauf'),element('p',saved.body),element('h3','Weiteres Vorgehen'),element('p',nextStep));
  $('preview-body').hidden = false;
  $('open-file').hidden = true;
  $('result-title').focus();
};
showCard();
