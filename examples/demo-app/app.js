// TaskBoard — todos page logic
const STORAGE_KEY = 'taskboard.todos';

let todos = load();
let currentFilter = 'all';
let pendingDeleteId = null;

function load() {
  try {
    return JSON.parse(localStorage.getItem(STORAGE_KEY)) || seed();
  } catch {
    return seed();
  }
}

function seed() {
  return [
    { id: 1, text: 'Review pull requests', done: false },
    { id: 2, text: 'Update deployment docs', done: true },
    { id: 3, text: 'Plan sprint retro', done: false },
  ];
}

function save() {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(todos));
}

function render() {
  const list = document.getElementById('todo-list');
  list.innerHTML = '';
  const visible = todos.filter(t =>
    currentFilter === 'all' ? true :
    currentFilter === 'active' ? !t.done : t.done);

  for (const t of visible) {
    const li = document.createElement('li');
    li.className = t.done ? 'todo done' : 'todo';

    const cb = document.createElement('input');
    cb.type = 'checkbox';
    cb.checked = t.done;
    cb.setAttribute('aria-label', `Mark "${t.text}" ${t.done ? 'active' : 'done'}`);
    cb.addEventListener('change', () => toggle(t.id));

    const span = document.createElement('span');
    span.textContent = t.text;

    const del = document.createElement('button');
    del.textContent = 'Delete';
    del.className = 'delete';
    del.setAttribute('aria-label', `Delete "${t.text}"`);
    del.addEventListener('click', () => openConfirm(t));

    li.append(cb, span, del);
    list.appendChild(li);
  }
  updateCount();
}

function updateCount() {
  const left = todos.filter(t => !t.done).length;
  document.getElementById('items-left').textContent =
    `${left} item${left === 1 ? '' : 's'} left`;
}

function addTodo(text) {
  todos.push({ id: Date.now(), text, done: false });
  save();
  render();
}

function toggle(id) {
  const t = todos.find(t => t.id === id);
  if (t) t.done = !t.done;
  save();
  render();
}

function openConfirm(todo) {
  pendingDeleteId = String(todo.id);
  document.getElementById('confirm-text').textContent = `Delete "${todo.text}"?`;
  document.getElementById('confirm-dialog').hidden = false;
}

function closeConfirm() {
  pendingDeleteId = null;
  document.getElementById('confirm-dialog').hidden = true;
}

document.getElementById('confirm-delete').addEventListener('click', () => {
  todos = todos.filter(t => t.id !== pendingDeleteId);
  save();
  closeConfirm();
  render();
});

document.getElementById('confirm-cancel').addEventListener('click', closeConfirm);

document.getElementById('add-form').addEventListener('submit', e => {
  e.preventDefault();
  const input = document.getElementById('new-todo');
  const text = input.value.trim();
  const error = document.getElementById('form-error');
  if (!text) {
    error.hidden = false;
    return;
  }
  error.hidden = true;
  addTodo(text);
  input.value = '';
});

document.querySelectorAll('.filter').forEach(btn => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('.filter').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    currentFilter = btn.dataset.filter;
    render();
  });
});

document.getElementById('clear-completed').addEventListener('click', () => {
  todos = todos.filter(t => !t.done);
  save();
  renderList();
});

render();
