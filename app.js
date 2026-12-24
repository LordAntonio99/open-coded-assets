const RELEASES = 'https://github.com/LordAntonio99/open-coded-assets/releases/latest/download/';
const $ = id => document.getElementById(id);
const number = n => n.toLocaleString('en');
const viewer = $('viewer'), status = $('status');
const models = await fetch('models.json').then(r => r.json());

const items = models.map(m => {
  const item = document.createElement('li'), link = document.createElement('a'), image = new Image();
  const length = document.createElement('span'), name = document.createElement('strong');
  link.href = '#' + m.slug;
  link.style.setProperty('--mm', m.size_mm[0]);
  image.src = `models/${m.slug}.webp`;
  image.alt = '';
  length.textContent = number(m.size_mm[0]) + ' mm';
  name.textContent = m.name;
  link.append(image, length, name);
  item.append(link);
  return item;
});
for (const id of ['rack', 'small', 'furniture']) {  // each list has its own scale: a ring vanishes beside a rifle
  $(id).append(...items.filter((_, i) => (models[i].group ?? 'rack') === id));
}

const current = () => models.find(m => '#' + m.slug === location.hash) ?? models[0];

function frame(m) {
  // "auto" leaves room to spin the model in any direction, which makes long guns tiny on a wide stage.
  const tall = m.group || m.size_mm[2] > m.size_mm[0] * .8;
  const zoom = m.group ? 100 : tall ? 82 : Math.max(66, Math.min(112, 112 * viewer.clientHeight / viewer.clientWidth));
  viewer.cameraOrbit = `24deg ${m.tilt ?? 78}deg ${zoom}%`;
  viewer.cameraTarget = tall ? 'auto auto auto' : `auto ${m.aim_m}m auto`;
  viewer.fieldOfView = 'auto';
}

function show() {
  const m = current();
  document.title = `${m.name}: free 3D model, Open Coded Assets`;
  $('name').textContent = m.name;
  $('kind').textContent = m.kind;
  $('text').textContent = m.text;
  const specs = {
    Triangles: number(m.triangles),
    Size: m.size_mm.map(number).join(' × ') + ' mm',
    Materials: m.materials,
    Textures: `up to ${m.texture / 1024}K`,
    Skeleton: m.bones ? m.bones + ' bones' : 'none',
  };
  $('specs').replaceChildren(...Object.entries(specs).map(([term, value]) => {
    const row = document.createElement('div'), dt = document.createElement('dt'), dd = document.createElement('dd');
    dt.textContent = term;
    dd.textContent = value;
    row.append(dt, dd);
    return row;
  }));
  $('download').href = RELEASES + m.slug + '.zip';
  $('download').textContent = `Download ${m.name} (${m.zip_mb} MB)`;
  for (const link of document.querySelectorAll('.rack a')) {
    link.toggleAttribute('aria-current', link.hash === '#' + m.slug);
  }
  const src = `models/${m.slug}.glb`;
  if (viewer.src !== src) {  // the same file fires no second "load" to clear this
    status.textContent = `Loading ${m.name}, ${m.web_mb} MB…`;
    viewer.classList.add('loading');
  }
  viewer.alt = `3D model of the ${m.name}, ${m.kind}`;
  frame(m);
  viewer.src = src;
  viewer.jumpCameraToGoal();
}

$('reset').addEventListener('click', () => frame(current()));
viewer.addEventListener('load', () => {
  status.textContent = 'Drag to turn, scroll or pinch to zoom, tap a part to centre it';
  viewer.classList.remove('loading');
});
viewer.addEventListener('error', () => status.textContent = 'The 3D view could not load. Reload the page, or download the files.');

// Search palette: every word must match. The phrase inside the name ranks first, then name, kind and description hits.
const palette = $('palette'), query = $('query'), results = $('results');
const plain = s => s.toLowerCase().replace(/(\d)\s+mm\b/g, '$1mm');  // "9mm" finds "9 mm"
const split = s => plain(s).split(/[^\p{L}\p{N}.]+/u).filter(Boolean);
const starts = (text, word) => split(text).some(w => w.startsWith(word) || w.startsWith('.' + word));
const entries = models.map(m => {
  const option = document.createElement('li'), image = new Image(), name = document.createElement('strong'), kind = document.createElement('span');
  option.id = 'option-' + m.slug;
  option.role = 'option';
  image.src = `models/${m.slug}.webp`;
  image.alt = '';
  name.textContent = m.name;
  kind.textContent = m.kind;
  option.append(image, name, kind);
  option.addEventListener('pointermove', () => activate(option));
  option.addEventListener('click', () => choose(option));
  const list = $(m.group ?? 'rack').previousElementSibling.textContent;
  return { option, name: plain(m.name), kind: plain(m.kind), rest: plain(`${m.text} ${list.split(',')[0]}`) };
});
let active;

function activate(option) {
  active?.setAttribute('aria-selected', 'false');
  active = option;
  active?.setAttribute('aria-selected', 'true');
  if (active) query.setAttribute('aria-activedescendant', active.id);
  else query.removeAttribute('aria-activedescendant');
}

function choose(option) {
  palette.close();
  location.hash = option.id.replace('option-', '');
}

function search() {
  const phrase = plain(query.value).trim().replace(/(\d)\s*[x×]\s*\d+/g, '$1');  // "5.7x28" finds "5.7 mm"
  const words = split(phrase);
  const rank = e => words.reduce((sum, w) => sum + (e.name.includes(w) ? 0 : starts(e.kind, w) ? 1 : starts(e.rest, w) ? 2 : Infinity), e.name.includes(phrase) ? -1 : 0);
  const hits = entries.map(e => [rank(e), e.option]).filter(([r]) => r < Infinity).sort((a, b) => a[0] - b[0]).map(([, option]) => option);
  results.replaceChildren(...hits);
  results.scrollTop = 0;
  activate(hits[0]);
  $('found').textContent = hits.length ? `${hits.length} ${hits.length === 1 ? 'model' : 'models'}` : `No model matches “${query.value.trim()}”`;
}

function openPalette() {
  if (palette.open) return;
  query.value = '';
  palette.showModal();
  search();
}

if (/Mac|iPhone|iPad/.test(navigator.platform)) $('search').querySelector('kbd').textContent = '⌘ K';
$('search').addEventListener('click', openPalette);
addEventListener('keydown', e => {
  if ((e.ctrlKey || e.metaKey) && !e.shiftKey && !e.altKey && e.key.toLowerCase() === 'k') {
    e.preventDefault();
    openPalette();
  }
});
query.addEventListener('input', search);
query.addEventListener('keydown', e => {
  if (e.isComposing) return;
  const step = { ArrowDown: 1, ArrowUp: -1 }[e.key];
  if (step && active) {
    e.preventDefault();
    const options = [...results.children];
    activate(options.at((options.indexOf(active) + step) % options.length));
    active.scrollIntoView({ block: 'nearest' });
  } else if (e.key === 'Enter') {
    e.preventDefault();  // or the form would close the palette
    if (active) choose(active);
  }
});
palette.addEventListener('mousedown', e => { if (e.target === palette) palette.close(); });  // the backdrop; "click" would also fire after dragging out of the input

// Without an answer (offline, or GitHub's 60 requests an hour per visitor) the logo stays alone.
fetch('https://api.github.com/repos/LordAntonio99/open-coded-assets').then(r => r.json()).then(({ stargazers_count: n }) => {
  if (!Number.isInteger(n)) return;
  $('count').textContent = n.toLocaleString('en', { notation: 'compact' });
  $('repo').ariaLabel = `GitHub repository, ${number(n)} ${n === 1 ? 'star' : 'stars'}`;
  $('stars').hidden = false;
}).catch(() => {});

addEventListener('hashchange', () => {
  show();
  viewer.scrollIntoView({ block: 'nearest' });  // on phones the list sits below the view
});
show();
