// TaskBoard — stats page logic
const STORAGE_KEY = 'taskboard.todos';

let todos;
try {
  todos = JSON.parse(localStorage.getItem(STORAGE_KEY)) || [];
} catch {
  todos = [];
}

document.getElementById('stat-total').textContent = todos.length;
document.getElementById('stat-done').textContent = todos.filter(t => t.done).length;
document.getElementById('stat-open').textContent = todos.filter(t => !t.done).length;
