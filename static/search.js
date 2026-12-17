const input = document.querySelector('#search');
document.addEventListener('keydown', event => {
  if (event.key !== '/' || event.metaKey || event.ctrlKey || event.altKey ||
      event.target.matches('input, textarea, [contenteditable]')) return;
  event.preventDefault();
  if (input) input.focus();
  else location.href = '/#search';
});

// Save the user's folders per history entry, independently of search expansion.
const searchQuery = () => input?.value.trim().toLowerCase().replace(/^\/+/, '');
const folders = [...document.querySelectorAll('.folder details')];
const folderPath = folder => folder.nextElementSibling.pathname;
const expanded = new Set(history.state?.expanded ??
  folders.filter(folder => folder.matches('main > .directory > .folder > details')).map(folderPath));
for (const folder of folders) {
  const path = folderPath(folder);
  folder.open = expanded.has(path);
  folder.addEventListener('toggle', () => {
    if (searchQuery() || folder.open === expanded.has(path)) return;
    if (folder.open) expanded.add(path);
    else expanded.delete(path);
    history.replaceState({expanded: [...expanded]}, '');
  });
}

if (input) {
  const status = document.querySelector('#search-status');
  const files = [...document.querySelectorAll('.file')];
  const branches = folders.slice().reverse();
  input.parentElement.hidden = false;
  input.value = new URLSearchParams(location.search).get('q') || '';
  let matches = [];

  function filterTree() {
    const query = searchQuery();
    const terms = query.split(/\s+/).filter(Boolean);
    const matchesAll = text => terms.every(term => text.includes(term));
    matches = [];
    for (const file of files) {
      const match = matchesAll(decodeURI(file.pathname).toLowerCase() + ' ' + file.firstElementChild.textContent.toLowerCase());
      file.parentElement.hidden = !match;
      if (match) matches.push(file);
    }
    // Work from the leaves up so a matching file keeps all its ancestors.
    for (const folder of branches) {
      const path = folderPath(folder);
      const match = matchesAll(decodeURI(path).toLowerCase());
      const hasChildren = folder.querySelector(':scope > ul > li:not([hidden])');
      folder.parentElement.hidden = !match && !hasChildren;
      folder.open = query ? Boolean(hasChildren) : expanded.has(path);
      if (match) matches.push(folder.nextElementSibling);
    }
    status.textContent = query && !matches.length ? 'No matching files or folders.' : '';
  }

  input.addEventListener('input', () => {
    filterTree();
    const url = new URL(location.href);
    if (input.value) url.searchParams.set('q', input.value);
    else url.searchParams.delete('q');
    history.replaceState(history.state, '', url);
  });
  input.addEventListener('keydown', event => {
    if (event.key === 'Enter' && !event.isComposing && matches.length === 1) matches[0].click();
  });
  filterTree();
  if (location.hash === '#search') input.focus();
}
